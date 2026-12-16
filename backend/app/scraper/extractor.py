"""Layers L7-L8 HTML article extraction, article scoring, paywall/JS & language checks (T13)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urlsplit

import trafilatura

from app.core.errors import AppProblemException, ErrorCode
from app.nlp.segmenter import clean_news_boilerplate, segment_sentences
from app.scraper.language import is_indonesian
from app.scraper.validator import compute_url_hash, validate_and_normalize_url

MIN_WORD_COUNT = 100
MAX_WORD_COUNT = 10_000
ARTICLE_SCORE_THRESHOLD = 2

_NON_ARTICLE_PATH_RE = re.compile(
    r"/(?:video|foto|galeri|gallery|tag|tags|indeks|index|live|tv|podcast|infografis)(?:/|$)",
    re.IGNORECASE,
)
_ARTICLE_LD_TYPES: frozenset[str] = frozenset(
    {"NewsArticle", "Article", "ReportageNewsArticle", "AnalysisNewsArticle", "BlogPosting"}
)
_PAYWALL_CLASS_TOKENS: frozenset[str] = frozenset(
    {"paywall-gate", "paywall-content", "subscriber-only", "premium-wall"}
)


@dataclass(frozen=True)
class ExtractedArticle:
    """Clean extracted Indonesian news article ready for NLP/SVM analysis."""

    title: str
    content: str
    canonical_url: str
    url_hash: str
    portal: str
    published_at: datetime | None
    word_count: int
    article_score: int


class _HtmlMetadataParser(HTMLParser):
    """Lightweight stdlib HTML parser for L7-L8 metadata, JSON-LD, paywall & link density."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.canonical_href: str | None = None
        self.og_type: str | None = None
        self.og_title: str | None = None
        self.og_site_name: str | None = None
        self.published_time: str | None = None
        self.title_text: str = ""
        self.h1_text: str = ""
        self.json_ld_raw: list[str] = []
        self.has_noscript: bool = False
        self.has_spa_root: bool = False
        self.has_paywall_marker: bool = False
        self.total_body_chars: int = 0
        self.anchor_body_chars: int = 0

        self._in_title = False
        self._in_h1 = False
        self._in_ld_json = False
        self._in_body = False
        self._in_ignored_body = 0
        self._in_anchor = 0
        self._ld_buffer: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        if t == "body":
            self._in_body = True
        elif t == "title":
            self._in_title = True
        elif t == "h1" and not self.h1_text:
            self._in_h1 = True
        elif t == "noscript":
            self.has_noscript = True
            self._in_ignored_body += 1
        elif t in {"script", "style"}:
            if t == "script" and "ld+json" in attr_map.get("type", "").lower():
                self._in_ld_json = True
                self._ld_buffer = []
            if self._in_body:
                self._in_ignored_body += 1
        elif t == "a" and self._in_body:
            self._in_anchor += 1
        elif t == "link":
            rels = {r.lower() for r in attr_map.get("rel", "").split()}
            if "canonical" in rels and attr_map.get("href"):
                self.canonical_href = attr_map["href"].strip()
        elif t == "meta":
            prop = (attr_map.get("property") or attr_map.get("name") or "").lower().strip()
            content = attr_map.get("content", "").strip()
            if prop == "og:type" and content:
                self.og_type = content.lower()
            elif prop == "og:title" and content:
                self.og_title = content
            elif prop == "og:site_name" and content:
                self.og_site_name = content
            elif prop in {"article:published_time", "pubdate", "publishdate"} and content:
                self.published_time = content

        if attr_map.get("id", "").lower() in {"root", "app", "__next"}:
            self.has_spa_root = True
        if attr_map.get("data-paywall", "").lower() == "true":
            self.has_paywall_marker = True
        classes = {c.lower() for c in attr_map.get("class", "").split()}
        if classes & _PAYWALL_CLASS_TOKENS:
            self.has_paywall_marker = True

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "body":
            self._in_body = False
        elif t == "title":
            self._in_title = False
        elif t == "h1":
            self._in_h1 = False
        elif t == "script":
            if self._in_ld_json:
                self.json_ld_raw.append("".join(self._ld_buffer).strip())
                self._in_ld_json = False
                self._ld_buffer = []
            if self._in_body and self._in_ignored_body > 0:
                self._in_ignored_body -= 1
        elif t in {"style", "noscript"} and self._in_body and self._in_ignored_body > 0:
            self._in_ignored_body -= 1
        elif t == "a" and self._in_body and self._in_anchor > 0:
            self._in_anchor -= 1

    def handle_data(self, data: str) -> None:
        if self._in_ld_json:
            self._ld_buffer.append(data)
            return
        if self._in_title:
            self.title_text += data
        if self._in_h1:
            self.h1_text += data
        if self._in_body and self._in_ignored_body == 0:
            compact_len = len(data.strip())
            if compact_len > 0:
                self.total_body_chars += compact_len
                if self._in_anchor > 0:
                    self.anchor_body_chars += compact_len

    @property
    def link_density(self) -> float:
        if self.total_body_chars <= 0:
            return 0.0
        return self.anchor_body_chars / self.total_body_chars


def _iter_json_ld_objects(raw_blocks: list[str]) -> list[dict[str, Any]]:
    objects: list[dict[str, Any]] = []
    for raw in raw_blocks:
        if not raw:
            continue
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            continue
        stack: list[Any] = [parsed]
        while stack:
            item = stack.pop()
            if isinstance(item, list):
                stack.extend(item)
            elif isinstance(item, dict):
                objects.append(item)
                graph = item.get("@graph")
                if isinstance(graph, list):
                    stack.extend(graph)
    return objects


def _extract_ld_types(obj: dict[str, Any]) -> set[str]:
    raw_type = obj.get("@type")
    if isinstance(raw_type, str):
        return {raw_type}
    if isinstance(raw_type, list):
        return {str(t) for t in raw_type if isinstance(t, str)}
    return set()


def _is_ld_paywalled(ld_objects: list[dict[str, Any]]) -> bool:
    for obj in ld_objects:
        accessible = obj.get("isAccessibleForFree")
        if accessible is False or (isinstance(accessible, str) and accessible.lower() == "false"):
            return True
        has_part = obj.get("hasPart")
        if isinstance(has_part, list):
            parts = has_part
        elif isinstance(has_part, dict):
            parts = [has_part]
        else:
            parts = []
        for part in parts:
            if isinstance(part, dict):
                part_acc = part.get("isAccessibleForFree")
                if part_acc is False or (isinstance(part_acc, str) and part_acc.lower() == "false"):
                    return True
    return False


def _parse_iso_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(cleaned)
    except ValueError:
        return None


def _get_trafilatura_field(doc: Any, field: str) -> str | None:
    if doc is None:
        return None
    if isinstance(doc, dict):
        val = doc.get(field)
    else:
        val = getattr(doc, field, None)
    return str(val).strip() if val else None


def _extract_root_portal(host: str) -> str:
    clean = host.lower().removeprefix("www.")
    parts = clean.split(".")
    if len(parts) >= 3 and parts[-1] == "id" and parts[-2] in {"co", "or", "go", "ac", "web", "my"}:
        return ".".join(parts[-3:])
    if len(parts) >= 2:
        return ".".join(parts[-2:])
    return clean


def _resolve_canonical_url(
    canonical_href: str | None,
    source_url: str,
    *,
    allow_non_standard_ports: bool = False,
) -> tuple[str, str]:
    src_val = validate_and_normalize_url(
        source_url, allow_non_standard_ports=allow_non_standard_ports
    )
    src_portal = _extract_root_portal(src_val.host)

    if canonical_href:
        try:
            canon_val = validate_and_normalize_url(
                canonical_href, allow_non_standard_ports=allow_non_standard_ports
            )
            if _extract_root_portal(canon_val.host) == src_portal:
                return canon_val.normalized_url, src_portal
        except AppProblemException:
            pass

    return src_val.normalized_url, src_portal


def extract_article_from_html(
    html: str,
    source_url: str,
    *,
    allow_non_standard_ports: bool = False,
) -> ExtractedArticle:
    """Extract and validate an Indonesian news article from HTML (L7-L8, TRD §7.1)."""
    if not html or not html.strip():
        raise AppProblemException(ErrorCode.NOT_AN_ARTICLE)

    meta = _HtmlMetadataParser()
    meta.feed(html)
    ld_objects = _iter_json_ld_objects(meta.json_ld_raw)

    # L8a: Check paywall first so short paywall previews return PAYWALLED, not CONTENT_TOO_SHORT
    if _is_ld_paywalled(ld_objects):
        raise AppProblemException(ErrorCode.PAYWALLED)

    # Extract main content via trafilatura.bare_extraction (TRD §7.1)
    doc = trafilatura.bare_extraction(
        html,
        url=source_url,
        include_comments=False,
        include_tables=False,
        favor_precision=True,
    )
    raw_text = _get_trafilatura_field(doc, "text") or ""
    clean_text = clean_news_boilerplate(raw_text)
    word_count = len(clean_text.split())
    sentence_count = len(segment_sentences(clean_text))

    if meta.has_paywall_marker and word_count < 150:
        raise AppProblemException(ErrorCode.PAYWALLED)

    # L8b: JS-only SPA shell detection (<noscript> or #root/#app with < 50 words)
    if (meta.has_noscript or meta.has_spa_root) and word_count < 50:
        raise AppProblemException(ErrorCode.JS_REQUIRED)

    # L7: Article detection score (TRD §7.1)
    has_news_ld = any(bool(_extract_ld_types(obj) & _ARTICLE_LD_TYPES) for obj in ld_objects)
    has_video_ld = any("VideoObject" in _extract_ld_types(obj) for obj in ld_objects)

    ld_headline: str | None = None
    ld_date: str | None = None
    for obj in ld_objects:
        if not ld_headline and isinstance(obj.get("headline"), str):
            ld_headline = obj["headline"].strip()
        if not ld_date and isinstance(obj.get("datePublished"), str):
            ld_date = obj["datePublished"].strip()

    trafilatura_date = _get_trafilatura_field(doc, "date")
    published_raw = meta.published_time or ld_date or trafilatura_date
    has_published_time = bool(published_raw)

    path = urlsplit(source_url).path or "/"
    path_segments = [seg for seg in path.split("/") if seg]
    has_article_slug = bool(path_segments) and (
        len(path_segments) >= 2 or len(path_segments[-1]) >= 12 or "-" in path_segments[-1]
    )
    is_non_article_path = bool(_NON_ARTICLE_PATH_RE.search(path))
    is_video_og = bool(meta.og_type and meta.og_type.startswith("video"))

    score = 0
    if has_news_ld:
        score += 3
    if meta.og_type == "article":
        score += 2
    if has_published_time:
        score += 2
    if word_count >= 150:
        score += 2
    if sentence_count >= 5:
        score += 1
    if has_article_slug:
        score += 1
    if meta.link_density > 0.5:
        score -= 3
    if is_non_article_path or has_video_ld or is_video_og:
        score -= 3

    if score <= ARTICLE_SCORE_THRESHOLD:
        raise AppProblemException(ErrorCode.NOT_AN_ARTICLE)

    # L8c: Uniform content length boundary 100 - 10,000 words
    if word_count < MIN_WORD_COUNT:
        raise AppProblemException(ErrorCode.CONTENT_TOO_SHORT)
    if word_count > MAX_WORD_COUNT:
        raise AppProblemException(
            ErrorCode.VALIDATION_ERROR,
            detail="Isi artikel melebihi batas maksimum 10.000 kata.",
        )

    # L8d: Indonesian language validation via lingua-py
    if not is_indonesian(clean_text):
        raise AppProblemException(ErrorCode.NOT_INDONESIAN)

    title = (
        ld_headline
        or meta.og_title
        or meta.h1_text.strip()
        or _get_trafilatura_field(doc, "title")
        or meta.title_text.strip()
        or "Artikel Berita"
    )
    title = re.sub(r"\s+", " ", title).strip()

    canonical_url, portal = _resolve_canonical_url(
        meta.canonical_href,
        source_url,
        allow_non_standard_ports=allow_non_standard_ports,
    )

    return ExtractedArticle(
        title=title,
        content=clean_text,
        canonical_url=canonical_url,
        url_hash=compute_url_hash(canonical_url),
        portal=portal,
        published_at=_parse_iso_datetime(published_raw),
        word_count=word_count,
        article_score=score,
    )

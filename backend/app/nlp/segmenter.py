"""Indonesian news boilerplate cleaner and rule-based sentence segmenter (TRD §8.1, T11)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

SentencePosition = Literal["title", "lead", "body"]

_DOT_PLACEHOLDER = "\ue000"

# Line-level Indonesian news boilerplate patterns removed before sentence segmentation
_BOILERPLATE_LINE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"^\s*baca\s+juga\s*:.*$", re.IGNORECASE),
    re.compile(r"^\s*lihat\s+juga\s*:.*$", re.IGNORECASE),
    re.compile(
        r"^\s*simak\s+(juga\s+)?(video|breaking\s+news|berita|selengkapnya).*$",
        re.IGNORECASE,
    ),
    re.compile(r"^\s*advertisement\s*$", re.IGNORECASE),
    re.compile(r"^\s*scroll\s+to\s+continue\s+with\s+content\s*$", re.IGNORECASE),
    re.compile(r"^\s*halaman\s+\d+(\s+dari\s+\d+)?\s*$", re.IGNORECASE),
    re.compile(r"^\s*(editor|pewarta|penulis|reporter|redaktur)\s*:.*$", re.IGNORECASE),
    re.compile(r"^\s*iklan\s*$", re.IGNORECASE),
)

_INLINE_BOILERPLATE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\(\s*foto\s*:[^)]*\)", re.IGNORECASE),
    re.compile(r"\(\s*dok\.?[^)]*\)", re.IGNORECASE),
    re.compile(r"\bADVERTISEMENT\b"),
    re.compile(r"\bSCROLL TO CONTINUE WITH CONTENT\b", re.IGNORECASE),
)

# Multi-dot abbreviations protected first (e.g. a.n., u.b., s.d., S.H., M.Si.)
_MULTI_DOT_ABBR_RE = re.compile(
    r"\b(?:a\.n|u\.b|u\.p|s\.d|d\.a|d\.k\.i|s\.h|s\.e|s\.pd|s\.kom|m\.si|m\.m|m\.sc|ph\.d)\.",
    re.IGNORECASE,
)

# Indonesian titles and abbreviations whose trailing dot is NOT a sentence boundary
_SINGLE_DOT_ABBRS: tuple[str, ...] = (
    "dr",
    "prof",
    "ir",
    "h",
    "hj",
    "kh",
    "st",
    "no",
    "jl",
    "jln",
    "rp",
    "pt",
    "cv",
    "tbk",
    "dkk",
    "dll",
    "dsb",
    "dst",
    "yth",
    "tgl",
    "hal",
    "hlm",
    "bpk",
    "sdr",
    "sdri",
    "ny",
    "tn",
    "kombes",
    "akbp",
    "akp",
    "iptu",
    "ipda",
    "brigjen",
    "mayjen",
    "irjen",
    "letjen",
    "jend",
    "kol",
    "letkol",
    "kapten",
    "kab",
    "kec",
    "kel",
    "prov",
    "pemprov",
    "pemkab",
    "pemkot",
    "vol",
    "ed",
    "vs",
    "mr",
    "mrs",
    "ms",
)

_SINGLE_DOT_ABBR_RE = re.compile(
    r"\b(?:" + "|".join(_SINGLE_DOT_ABBRS) + r")\.",
    re.IGNORECASE,
)

# Decimal/thousand separators inside numbers: 1.500, 3.2%, Rp2.500
_NUMERIC_DOT_RE = re.compile(r"(?<=\d)\.(?=\d)")

# Domain names inside prose: kompas.com, detik.com, antaranews.com, kemkes.go.id
_DOMAIN_DOT_RE = re.compile(
    r"(?<=[a-zA-Z0-9])\.(?=(?:com|co\.id|id|net|org|go\.id|ac\.id|or\.id|news|tv)\b)",
    re.IGNORECASE,
)

# Single uppercase initial followed by another capitalized name token: "M. Yusuf", "A. Rahman"
_INITIAL_DOT_RE = re.compile(r"\b([A-Z])\.(?=\s+[A-Z])")

# Sentence boundary splitter after protecting non-boundary dots
_SENTENCE_SPLIT_RE = re.compile(r'(?<=[.!?])(?:["”’\'\)\]]+)?\s+(?=[A-Z0-9"“‘(\[])')
_FALLBACK_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")


@dataclass(frozen=True)
class SegmentedSentence:
    """Single segmented sentence with explicit position role for AG-3 weighting."""

    index: int
    text: str
    is_title: bool
    position: SentencePosition


def clean_news_boilerplate(text: str) -> str:
    """Remove common Indonesian news portal boilerplate lines and inline artifacts."""
    if not text:
        return ""

    cleaned_lines: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if any(pattern.match(line) for pattern in _BOILERPLATE_LINE_PATTERNS):
            continue
        for inline_pattern in _INLINE_BOILERPLATE_PATTERNS:
            line = inline_pattern.sub(" ", line)
        line = re.sub(r"\s+", " ", line).strip()
        if line:
            cleaned_lines.append(line)

    return "\n".join(cleaned_lines)


def _protect_non_boundary_dots(text: str) -> str:
    """Replace dots that do not terminate Indonesian sentences with a private placeholder."""
    protected = _MULTI_DOT_ABBR_RE.sub(
        lambda m: m.group(0).replace(".", _DOT_PLACEHOLDER), text
    )
    protected = _DOMAIN_DOT_RE.sub(_DOT_PLACEHOLDER, protected)
    protected = _NUMERIC_DOT_RE.sub(_DOT_PLACEHOLDER, protected)
    protected = _SINGLE_DOT_ABBR_RE.sub(
        lambda m: m.group(0)[:-1] + _DOT_PLACEHOLDER, protected
    )
    protected = _INITIAL_DOT_RE.sub(lambda m: f"{m.group(1)}{_DOT_PLACEHOLDER}", protected)
    return protected


def segment_sentences(text: str) -> list[str]:
    """Split Indonesian news text into sentences while protecting abbreviations & numbers."""
    cleaned = clean_news_boilerplate(text)
    if not cleaned:
        return []

    sentences: list[str] = []
    for paragraph in cleaned.splitlines():
        para = paragraph.strip()
        if not para:
            continue
        protected = _protect_non_boundary_dots(para)
        parts = _SENTENCE_SPLIT_RE.split(protected)
        # Fallback if a paragraph contains lowercase start right after terminal punctuation
        expanded: list[str] = []
        for part in parts:
            expanded.extend(_FALLBACK_SPLIT_RE.split(part))
        for raw_part in expanded:
            restored = raw_part.replace(_DOT_PLACEHOLDER, ".")
            restored = re.sub(r"\s+", " ", restored).strip()
            if restored:
                sentences.append(restored)

    return sentences


def segment_article(title: str | None, body: str) -> list[SegmentedSentence]:
    """Segment an article placing title at index 0 followed by lead (1..3) and body."""
    result: list[SegmentedSentence] = []
    clean_title = re.sub(r"\s+", " ", (title or "").strip())

    has_title = bool(clean_title)
    if has_title:
        result.append(
            SegmentedSentence(
                index=0,
                text=clean_title,
                is_title=True,
                position="title",
            )
        )

    body_sentences = segment_sentences(body)
    # Avoid duplicating title if extractor left identical title as first body line
    if has_title and body_sentences:
        first_norm = body_sentences[0].rstrip(".!?").casefold()
        title_norm = clean_title.rstrip(".!?").casefold()
        if first_norm == title_norm:
            body_sentences = body_sentences[1:]

    for offset, sent in enumerate(body_sentences):
        idx = offset + (1 if has_title else 0)
        pos: SentencePosition = "lead" if offset < 3 else "body"
        result.append(
            SegmentedSentence(
                index=idx,
                text=sent,
                is_title=False,
                position=pos,
            )
        )

    return result

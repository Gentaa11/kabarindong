"""Collect stratified Indonesian news sentences across 7 categories for Kabarindong (T03).

Sources:
1. Public Indonesian news RSS feeds (Antara, CNN Indonesia, Republika, Tempo) + trafilatura.
2. Hugging Face `iqballx/indonesian_news_datasets` (`data.csv` only, NOT embeddings).
3. Optional download of official IndoNLU SmSA TSV splits (`train/valid/test_preprocess.tsv`).

All collected sentences strictly preserve `raw_text` untouched (no stemming / no stopword removal)
so the resulting dataset is reusable for both Stage 0 (Linear SVM) and Upgrade 3 (IndoBERT).

Usage:
    uv run --with pandas --with httpx --with feedparser --with trafilatura python ml/data/collect_corpus.py
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import re
import sys
import time
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

import feedparser
import httpx
import pandas as pd
import trafilatura

csv.field_size_limit(min(sys.maxsize, 10_000_000))

DATA_DIR = Path(__file__).resolve().parent
DEFAULT_OUT = DATA_DIR / "collected_sentences.csv"

# Target proportions from PRD/Implementation Plan (sum = 1.0)
CATEGORY_WEIGHTS: dict[str, float] = {
    "politik": 0.20,
    "ekonomi": 0.15,
    "hukum": 0.15,
    "bencana_lingkungan_kesehatan": 0.15,
    "pendidikan": 0.10,
    "olahraga": 0.10,
    "teknologi_internasional": 0.15,
}

# Public Indonesian RSS feeds mapped to our 7 canonical categories
RSS_FEEDS: list[tuple[str, str, str]] = [
    # (portal, category, feed_url)
    ("antaranews.com", "politik", "https://www.antaranews.com/rss/politik.xml"),
    ("antaranews.com", "ekonomi", "https://www.antaranews.com/rss/ekonomi.xml"),
    ("antaranews.com", "hukum", "https://www.antaranews.com/rss/hukum.xml"),
    ("antaranews.com", "bencana_lingkungan_kesehatan", "https://www.antaranews.com/rss/humaniora.xml"),
    ("antaranews.com", "olahraga", "https://www.antaranews.com/rss/olahraga.xml"),
    ("antaranews.com", "teknologi_internasional", "https://www.antaranews.com/rss/tekno.xml"),
    ("antaranews.com", "teknologi_internasional", "https://www.antaranews.com/rss/dunia.xml"),
    ("cnnindonesia.com", "politik", "https://www.cnnindonesia.com/nasional/rss"),
    ("cnnindonesia.com", "ekonomi", "https://www.cnnindonesia.com/ekonomi/rss"),
    ("cnnindonesia.com", "olahraga", "https://www.cnnindonesia.com/olahraga/rss"),
    ("cnnindonesia.com", "teknologi_internasional", "https://www.cnnindonesia.com/teknologi/rss"),
    ("cnnindonesia.com", "teknologi_internasional", "https://www.cnnindonesia.com/internasional/rss"),
    ("republika.co.id", "politik", "https://www.republika.co.id/rss/news/politik"),
    ("republika.co.id", "ekonomi", "https://www.republika.co.id/rss/ekonomi"),
    ("republika.co.id", "pendidikan", "https://www.republika.co.id/rss/news/pendidikan"),
    ("republika.co.id", "olahraga", "https://www.republika.co.id/rss/sepakbola"),
]

HF_NEWS_DATA_CSV_URL = (
    "https://huggingface.co/datasets/iqballx/indonesian_news_datasets/resolve/main/data.csv"
)

SMSA_BASE_URL = (
    "https://raw.githubusercontent.com/IndoNLP/indonlu/master/dataset/smsa_doc-sentiment-prosa"
)

# Category keyword classifiers for categorizing HF news articles cleanly
CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "politik": (
        "presiden", "dpr", "mpr", "kpu", "pemilu", "pilkada", "menteri", "partai",
        "gubernur", "bupati", "wali kota", "kabinet", "parlemen", "politik", "koalisi",
    ),
    "ekonomi": (
        "ekonomi", "inflasi", "rupiah", "bank indonesia", "ihsg", "saham", "ekspor",
        "impor", "pajak", "umkm", "harga beras", "apbn", "investasi", "bumn", "bisnis", "pasar",
    ),
    "hukum": (
        "polisi", "kpk", "kejaksaan", "korupsi", "tersangka", "terdakwa", "pengadilan",
        "sidang", "vonis", "hukum", "pidana", "narkoba", "penjara", "pencurian", "kasus",
    ),
    "bencana_lingkungan_kesehatan": (
        "banjir", "gempa", "longsor", "bmkg", "bencana", "kebakaran", "hutan", "polusi",
        "lingkungan", "kesehatan", "rumah sakit", "kemenkes", "vaksin", "dbd", "penyakit",
        "iklim", "sampah", "evakuasi", "korban",
    ),
    "pendidikan": (
        "pendidikan", "sekolah", "guru", "siswa", "mahasiswa", "universitas", "kampus",
        "kemendikbud", "kurikulum", "beasiswa", "snbt", "kuliah", "rektor", "pelajar",
    ),
    "olahraga": (
        "timnas", "sepak bola", "liga", "pertandingan", "gol", "pelatih", "stadion",
        "badminton", "bulu tangkis", "olimpiade", "medali", "atlet", "turnamen", "juara", "motogp",
    ),
    "teknologi_internasional": (
        "teknologi", "aplikasi", "internet", "siber", "kecerdasan buatan", "startup",
        "digital", "satelit", "amerika", "tiongkok", "israel", "palestina", "rusia",
        "ukraina", "asean", "pbb", "internasional", "luar negeri",
    ),
}

# Indonesian abbreviations whose trailing period should NOT split a sentence
ABBREV_PATTERN = re.compile(
    r"\b(?:dr|Dr|Prof|Ir|H|Hj|No|Jl|Rp|PT|CV|Tbk|St|Kep|Kab|Kec|Kel|Prov|Yth|dkk|dsb|dll|tsb|"
    r"S\.H|S\.Kom|S\.Pd|M\.Si|M\.Kom|Ph\.D|a\.n|u\.p|s\.d)\.$"
)

BOILERPLATE_PATTERNS = (
    re.compile(r"^\s*(baca juga|simak juga|lihat juga|tonton juga|berita terkait)\s*:", re.I),
    re.compile(r"^\s*(pewarta|editor|penulis|reporter|sumber|foto|ilustrasi)\s*:", re.I),
    re.compile(r"^\s*\((foto|dok|ant|antara|reuters|ap)\b", re.I),
    re.compile(r"copyright\s*©|hak cipta|all rights reserved|scroll to continue", re.I),
    re.compile(r"^\s*ADVERTISEMENT\s*$", re.I),
)


def classify_category(url: str, title: str, content: str, fallback: str | None = None) -> str:
    """Assign one of the 7 canonical categories using URL path + keyword scoring."""
    url_l = (url or "").lower()
    if any(k in url_l for k in ("/olahraga", "/bola", "/sepakbola", "/sport")):
        return "olahraga"
    if any(k in url_l for k in ("/ekonomi", "/bisnis", "/finansial", "/keuangan")):
        return "ekonomi"
    if any(k in url_l for k in ("/hukum", "/kriminal", "/megapolitan")):
        return "hukum"
    if any(k in url_l for k in ("/pendidikan", "/edukasi", "/kampus")):
        return "pendidikan"
    if any(k in url_l for k in ("/tekno", "/teknologi", "/internasional", "/dunia", "/global")):
        return "teknologi_internasional"
    if any(k in url_l for k in ("/kesehatan", "/health", "/lingkungan", "/bencana", "/humaniora")):
        return "bencana_lingkungan_kesehatan"
    if any(k in url_l for k in ("/politik", "/pemilu", "/nasional")):
        return "politik"

    blob = f"{title} {content[:800]}".lower()
    scores = {
        cat: sum(1 for kw in keywords if kw in blob)
        for cat, keywords in CATEGORY_KEYWORDS.items()
    }
    best_cat, best_score = max(scores.items(), key=lambda kv: kv[1])
    if best_score > 0:
        return best_cat
    return fallback or "politik"


def is_boilerplate(sentence: str) -> bool:
    """Check whether a line is news boilerplate rather than a valid news sentence."""
    s = sentence.strip()
    if len(s) < 25 or len(s.split()) < 5:
        return True
    if len(s) > 600:
        return True
    return any(p.search(s) for p in BOILERPLATE_PATTERNS)


def split_indonesian_sentences(text: str) -> list[str]:
    """Split Indonesian news text into clean raw sentences without modifying wording."""
    if not text:
        return []
    # Normalize whitespace inside paragraphs while preserving original words/casing
    paragraphs = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"[\r\n]+", text) if p.strip()]
    sentences: list[str] = []

    for para in paragraphs:
        # Remove leading dateline like "JAKARTA, KOMPAS.com - " or "Jakarta (ANTARA) - "
        para = re.sub(
            r"^[A-Z][A-Za-z\s,./()]{2,45}\s[-–—]\s+",
            "",
            para,
        ).strip()
        if not para:
            continue

        # Split on sentence-ending punctuation followed by space + uppercase/quote
        tokens = re.split(r"(?<=[.!?])\s+(?=[\"'“‘(\[]?[A-Z0-9])", para)
        merged: list[str] = []
        for tok in tokens:
            tok = tok.strip()
            if not tok:
                continue
            if merged and ABBREV_PATTERN.search(merged[-1]):
                merged[-1] = f"{merged[-1]} {tok}"
            else:
                merged.append(tok)

        for sent in merged:
            if not is_boilerplate(sent):
                sentences.append(sent)

    return sentences


def make_article_id(url: str, title: str) -> str:
    """Create a deterministic short article_id from URL or title."""
    key = (url or title).strip().lower().encode("utf-8")
    return "art_" + hashlib.sha1(key).hexdigest()[:12]


def extract_portal(url: str, default_portal: str = "unknown") -> str:
    """Extract normalized portal domain from URL."""
    if not url:
        return default_portal
    host = (urlparse(url).hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    return host or default_portal


def article_to_rows(
    url: str,
    portal: str,
    category: str,
    title: str,
    content: str,
    max_sentences_per_article: int = 18,
) -> list[dict[str, str | int]]:
    """Convert one raw article into sentence-level rows preserving `raw_text`."""
    title_clean = re.sub(r"\s+", " ", (title or "")).strip()
    if len(title_clean) < 12:
        return []

    body_sentences = split_indonesian_sentences(content)
    if len(body_sentences) < 4:
        return []

    article_id = make_article_id(url, title_clean)
    rows: list[dict[str, str | int]] = []

    # Sentence index 0 is always the headline (`title`)
    rows.append(
        {
            "sentence_id": f"{article_id}_s000",
            "article_id": article_id,
            "url": url,
            "portal": portal,
            "category": category,
            "position": "title",
            "sentence_index": 0,
            "title_context": title_clean,
            "raw_text": title_clean,
        }
    )

    for idx, sent in enumerate(body_sentences[: max_sentences_per_article - 1], start=1):
        position = "lead" if idx <= 3 else "body"
        rows.append(
            {
                "sentence_id": f"{article_id}_s{idx:03d}",
                "article_id": article_id,
                "url": url,
                "portal": portal,
                "category": category,
                "position": position,
                "sentence_index": idx,
                "title_context": title_clean,
                "raw_text": sent,
            }
        )

    return rows


def collect_from_rss(
    client: httpx.Client,
    max_articles_per_feed: int = 20,
) -> list[dict[str, str | int]]:
    """Collect recent Indonesian news articles via official RSS feeds + trafilatura."""
    rows: list[dict[str, str | int]] = []
    seen_urls: set[str] = set()
    fetched_articles = 0

    for portal, default_cat, feed_url in RSS_FEEDS:
        try:
            resp = client.get(feed_url, timeout=6.0)
            if resp.status_code != 200:
                print(f"[RSS] Skip {feed_url}: HTTP {resp.status_code}", flush=True)
                continue
            parsed = feedparser.parse(resp.text)
        except Exception as exc:
            print(f"[RSS] Error reading {feed_url}: {exc}", flush=True)
            continue

        count_this_feed = 0
        consecutive_failures = 0
        for entry in parsed.entries:
            if count_this_feed >= max_articles_per_feed or consecutive_failures >= 3:
                break
            link = (entry.get("link") or "").strip()
            title = (entry.get("title") or "").strip()
            if not link or link in seen_urls:
                continue
            seen_urls.add(link)

            try:
                art_resp = client.get(link, timeout=5.0)
                if art_resp.status_code != 200 or "html" not in art_resp.headers.get("content-type", "").lower():
                    consecutive_failures += 1
                    continue
                extracted = trafilatura.extract(
                    art_resp.text,
                    include_comments=False,
                    include_tables=False,
                    favor_precision=True,
                )
            except Exception:
                consecutive_failures += 1
                continue

            if not extracted or len(extracted.split()) < 80:
                consecutive_failures += 1
                continue

            consecutive_failures = 0
            cat = classify_category(link, title, extracted, fallback=default_cat)
            art_rows = article_to_rows(
                url=link,
                portal=extract_portal(link, portal),
                category=cat,
                title=title,
                content=extracted,
            )
            if art_rows:
                rows.extend(art_rows)
                count_this_feed += 1
                fetched_articles += 1
            time.sleep(0.05)

        print(f"[RSS] {portal} ({default_cat}): collected {count_this_feed} articles", flush=True)

    print(f"[RSS] Total collected: {fetched_articles} articles, {len(rows)} sentences", flush=True)
    return rows


def collect_from_hf_news(
    client: httpx.Client,
    target_total_sentences: int,
    existing_counts: Counter[str],
    max_stream_articles: int = 2500,
) -> list[dict[str, str | int]]:
    """Stream `iqballx/indonesian_news_datasets/data.csv` row-by-row and stop early once targets are met."""
    needed_per_cat = {
        cat: max(0, int(target_total_sentences * weight) - existing_counts[cat])
        for cat, weight in CATEGORY_WEIGHTS.items()
    }
    if sum(needed_per_cat.values()) <= 0:
        return []

    print("[HF] Streaming iqballx/indonesian_news_datasets/data.csv (stops early when targets met)...", flush=True)
    rows: list[dict[str, str | int]] = []
    added_per_cat: Counter[str] = Counter()
    used_articles = 0
    scanned_articles = 0

    try:
        with client.stream("GET", HF_NEWS_DATA_CSV_URL, timeout=httpx.Timeout(30.0, read=60.0)) as resp:
            resp.raise_for_status()
            # Stream decoded lines directly into csv.DictReader without downloading the full multi-GB file
            line_iter = resp.iter_lines()
            reader = csv.DictReader(line_iter)
            for rec in reader:
                scanned_articles += 1
                if scanned_articles > max_stream_articles:
                    break
                if all(added_per_cat[c] >= needed_per_cat[c] for c in CATEGORY_WEIGHTS):
                    break

                url = (rec.get("url") or "").strip()
                title = (rec.get("title") or "").strip()
                content = (rec.get("content") or "").strip()
                if not content or len(content.split()) < 80:
                    continue

                cat = classify_category(url, title, content)
                if added_per_cat[cat] >= needed_per_cat[cat]:
                    continue

                art_rows = article_to_rows(
                    url=url,
                    portal=extract_portal(url, "hf_indonesian_news"),
                    category=cat,
                    title=title,
                    content=content,
                )
                if art_rows:
                    rows.extend(art_rows)
                    added_per_cat[cat] += len(art_rows)
                    used_articles += 1
                    if used_articles % 50 == 0:
                        print(
                            f"[HF] Progress: scanned={scanned_articles}, used={used_articles}, sentences={len(rows)}",
                            flush=True,
                        )
    except Exception as exc:
        print(f"[HF] Stream ended early ({exc}); keeping {len(rows)} collected HF sentences.", flush=True)

    print(f"[HF] Added {used_articles} articles, {len(rows)} sentences (scanned {scanned_articles})", flush=True)
    return rows


def download_smsa_splits(client: httpx.Client) -> None:
    """Download official IndoNLU SmSA train/valid/test TSV files to ml/data/smsa/."""
    smsa_dir = DATA_DIR / "smsa"
    smsa_dir.mkdir(parents=True, exist_ok=True)
    for fname in ("train_preprocess.tsv", "valid_preprocess.tsv", "test_preprocess.tsv"):
        dest = smsa_dir / fname
        if dest.exists() and dest.stat().st_size > 0:
            print(f"[SmSA] Already exists: {dest.name}")
            continue
        url = f"{SMSA_BASE_URL}/{fname}"
        resp = client.get(url, timeout=30.0)
        resp.raise_for_status()
        dest.write_text(resp.text, encoding="utf-8")
        print(f"[SmSA] Downloaded {dest.name} ({len(resp.text.splitlines())} lines)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect stratified Indonesian news sentences.")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Output CSV path.")
    parser.add_argument(
        "--target-sentences",
        type=int,
        default=6500,
        help="Target raw sentences before MinHash dedup (default 6500 to yield >= 4000 unique).",
    )
    parser.add_argument(
        "--rss-per-feed",
        type=int,
        default=18,
        help="Maximum articles to fetch per RSS feed.",
    )
    parser.add_argument(
        "--skip-rss",
        action="store_true",
        help="Skip live RSS scraping and sample only from HF data.csv.",
    )
    parser.add_argument(
        "--download-smsa",
        action="store_true",
        help="Also download official IndoNLU SmSA TSV files into ml/data/smsa/.",
    )
    args = parser.parse_args()

    headers = {
        "User-Agent": "KabarindongAcademicBot/1.0 (+https://github.com/Gentaa11/kabarindong)",
        "Accept-Language": "id-ID,id;q=0.9,en;q=0.5",
    }

    all_rows: list[dict[str, str | int]] = []
    with httpx.Client(headers=headers, follow_redirects=True) as client:
        if args.download_smsa:
            download_smsa_splits(client)

        if not args.skip_rss:
            rss_rows = collect_from_rss(client, max_articles_per_feed=args.rss_per_feed)
            all_rows.extend(rss_rows)

        existing_counts = Counter(str(r["category"]) for r in all_rows)
        hf_rows = collect_from_hf_news(
            client,
            target_total_sentences=args.target_sentences,
            existing_counts=existing_counts,
        )
        all_rows.extend(hf_rows)

    df = pd.DataFrame(all_rows)
    if df.empty:
        raise SystemExit("No sentences collected. Check network connectivity.")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out, index=False, encoding="utf-8")

    print("\n=== Collection Summary ===")
    print(f"Saved to       : {args.out}")
    print(f"Total sentences: {len(df)}")
    print(f"Unique articles: {df['article_id'].nunique()}")
    print("Category distribution:")
    for cat, cnt in df["category"].value_counts().items():
        pct = 100.0 * cnt / len(df)
        print(f"  - {cat:30s}: {cnt:5d} ({pct:5.1f}%)")


if __name__ == "__main__":
    main()

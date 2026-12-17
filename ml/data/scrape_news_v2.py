"""Scrape fresh hard-news articles from 5 approved official Indonesian news portals via RSS.

Approved portals:
1. ANTARA News (antaranews.com)
2. CNN Indonesia (cnnindonesia.com)
3. Republika (republika.co.id)
4. CNBC Indonesia (cnbcindonesia.com)
5. Tempo (tempo.co)

All scraped articles pass through the exact same hard-news filter and text cleaner
as `clean_indonesian_news.py`, and are saved to `ml/data/v2/scraped_articles_v2.csv`.
"""

from __future__ import annotations

import argparse
import csv
import re
import time
import xml.etree.ElementTree as ET
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import httpx
import trafilatura

from clean_indonesian_news import (
    classify_category,
    clean_article_text,
    clean_title,
    extract_portal,
    is_valid_hard_news,
)

DATA_DIR = Path(__file__).resolve().parent
OUT_DIR = DATA_DIR / "v2"
OUT_PATH = OUT_DIR / "scraped_articles_v2.csv"

RSS_FEEDS: list[tuple[str, str, str]] = [
    # ANTARA News
    ("antaranews", "politik", "https://www.antaranews.com/rss/politik.xml"),
    ("antaranews", "ekonomi", "https://www.antaranews.com/rss/ekonomi.xml"),
    ("antaranews", "hukum", "https://www.antaranews.com/rss/hukum.xml"),
    ("antaranews", "bencana_lingkungan_kesehatan", "https://www.antaranews.com/rss/humaniora.xml"),
    ("antaranews", "olahraga", "https://www.antaranews.com/rss/olahraga.xml"),
    ("antaranews", "teknologi_internasional", "https://www.antaranews.com/rss/tekno.xml"),
    ("antaranews", "teknologi_internasional", "https://www.antaranews.com/rss/dunia.xml"),
    # CNN Indonesia
    ("cnnindonesia", "politik", "https://www.cnnindonesia.com/nasional/rss"),
    ("cnnindonesia", "ekonomi", "https://www.cnnindonesia.com/ekonomi/rss"),
    ("cnnindonesia", "olahraga", "https://www.cnnindonesia.com/olahraga/rss"),
    ("cnnindonesia", "teknologi_internasional", "https://www.cnnindonesia.com/teknologi/rss"),
    ("cnnindonesia", "teknologi_internasional", "https://www.cnnindonesia.com/internasional/rss"),
    # Republika
    ("republika", "politik", "https://www.republika.co.id/rss/news/politik"),
    ("republika", "ekonomi", "https://www.republika.co.id/rss/ekonomi"),
    ("republika", "pendidikan", "https://www.republika.co.id/rss/news/pendidikan"),
    ("republika", "olahraga", "https://www.republika.co.id/rss/sepakbola"),
    ("republika", "hukum", "https://www.republika.co.id/rss/news/hukum"),
    ("republika", "teknologi_internasional", "https://www.republika.co.id/rss/internasional"),
    # CNBC Indonesia
    ("cnbcindonesia", "ekonomi", "https://www.cnbcindonesia.com/news/rss"),
    ("cnbcindonesia", "ekonomi", "https://www.cnbcindonesia.com/market/rss"),
    ("cnbcindonesia", "teknologi_internasional", "https://www.cnbcindonesia.com/tech/rss"),
    # Tempo
    ("tempo", "politik", "https://rss.tempo.co/nasional"),
    ("tempo", "ekonomi", "https://rss.tempo.co/bisnis"),
    ("tempo", "teknologi_internasional", "https://rss.tempo.co/tekno"),
    ("tempo", "teknologi_internasional", "https://rss.tempo.co/dunia"),
    ("tempo", "olahraga", "https://rss.tempo.co/bola"),
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "id-ID,id;q=0.9,en-US;q=0.8",
}


def parse_rss_items(xml_text: str) -> list[tuple[str, str, str]]:
    """Return list of (title, link, pub_date) from RSS 2.0 or Atom XML."""
    items: list[tuple[str, str, str]] = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return items

    for item in root.iter():
        tag = item.tag.split("}")[-1].lower()
        if tag not in ("item", "entry"):
            continue
        title = ""
        link = ""
        pub = ""
        for child in item:
            ctag = child.tag.split("}")[-1].lower()
            text = (child.text or "").strip()
            if ctag == "title" and not title:
                title = text
            elif ctag == "link" and not link:
                link = text or child.attrib.get("href", "").strip()
            elif ctag in ("pubdate", "published", "updated") and not pub:
                pub = text
        if link and title:
            items.append((title, link, pub))
    return items


def fetch_and_clean_article(
    source: str,
    default_cat: str,
    title_raw: str,
    url: str,
    pub_date: str,
) -> tuple[dict[str, str] | None, str]:
    title = clean_title(title_raw)
    if len(title) < 20:
        return None, "short_title"

    try:
        with httpx.Client(headers=HEADERS, follow_redirects=True, timeout=10.0) as client:
            resp = client.get(url)
            if resp.status_code != 200:
                return None, f"http_{resp.status_code}"
            html_text = resp.text
    except Exception:
        return None, "fetch_error"

    extracted = trafilatura.extract(
        html_text,
        url=url,
        include_comments=False,
        include_tables=False,
        favor_precision=True,
    )
    if not extracted:
        return None, "extract_empty"

    ok, reason = is_valid_hard_news(source, url, title, extracted)
    if not ok:
        return None, reason

    cleaned = clean_article_text(extracted)
    if len(cleaned) < 300:
        return None, "short_after_clean"
    if re.search(r"<[a-zA-Z/][^>]*>", cleaned):
        return None, "residual_html"

    portal = extract_portal(url, source)
    cat = classify_category(url, title, cleaned) or default_cat
    return (
        {
            "id": f"rss_{abs(hash(url)) % 10_000_000}",
            "source": source,
            "portal": portal,
            "category": cat,
            "date": pub_date[:16] if pub_date else "2026",
            "url": url,
            "title": title,
            "content": cleaned,
        },
        "ok",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Scrape fresh Indonesian hard-news via RSS.")
    parser.add_argument("--max-per-feed", type=int, default=20)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    candidates: list[tuple[str, str, str, str, str]] = []
    seen_urls: set[str] = set()
    feed_status: dict[str, str] = {}

    with httpx.Client(headers=HEADERS, follow_redirects=True, timeout=10.0) as client:
        for source, default_cat, feed_url in RSS_FEEDS:
            try:
                resp = client.get(feed_url)
                if resp.status_code != 200:
                    feed_status[feed_url] = f"HTTP {resp.status_code}"
                    continue
                items = parse_rss_items(resp.text)
                added = 0
                for title, link, pub in items:
                    norm = link.split("?")[0].rstrip("/").lower()
                    if norm in seen_urls:
                        continue
                    seen_urls.add(norm)
                    candidates.append((source, default_cat, title, link, pub))
                    added += 1
                    if added >= args.max_per_feed:
                        break
                feed_status[feed_url] = f"OK ({added} items)"
            except Exception as exc:
                feed_status[feed_url] = f"ERR ({type(exc).__name__})"

    print("=== RSS Feed Discovery ===", flush=True)
    for u, st in feed_status.items():
        print(f"  {st:18s} | {u}", flush=True)
    print(f"Total unique candidate URLs: {len(candidates)}", flush=True)

    kept_rows: list[dict[str, str]] = []
    reasons: Counter[str] = Counter()
    by_source: Counter[str] = Counter()
    by_cat: Counter[str] = Counter()
    seen_titles: set[str] = set()

    t0 = time.time()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(fetch_and_clean_article, *item) for item in candidates]
        for fut in as_completed(futs):
            row, reason = fut.result()
            if row is None:
                reasons[reason] += 1
                continue
            nt = re.sub(r"[^a-z0-9]+", " ", row["title"].lower()).strip()
            if nt in seen_titles:
                reasons["dup_title"] += 1
                continue
            seen_titles.add(nt)
            kept_rows.append(row)
            by_source[row["source"]] += 1
            by_cat[row["category"]] += 1

    fields = ["id", "source", "portal", "category", "date", "url", "title", "content"]
    with OUT_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(kept_rows)

    print(f"\nDone in {time.time() - t0:.1f}s")
    print(f"Kept clean scraped articles: {len(kept_rows)}")
    print("Drop reasons:", dict(reasons.most_common()))
    print("By source   :", dict(by_source.most_common()))
    print("By category :", dict(by_cat.most_common()))
    print(f"Saved to    : {OUT_PATH}")


if __name__ == "__main__":
    main()

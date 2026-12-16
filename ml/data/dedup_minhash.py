"""Deduplicate collected Indonesian news articles & sentences with MinHash LSH (T03).

Uses `datasketch` MinHash LSH (Jaccard threshold = 0.8) at two levels:
1. Article-level deduplication to drop syndicated/reposted news articles across portals.
2. Sentence-level exact + MinHash LSH deduplication to prevent train/test leakage.

Preserves `raw_text` completely untouched and writes `ml/data/raw_candidates.csv`.

Usage:
    uv run --with pandas --with datasketch python ml/data/dedup_minhash.py
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd
from datasketch import MinHash, MinHashLSH

DATA_DIR = Path(__file__).resolve().parent
DEFAULT_IN = DATA_DIR / "collected_sentences.csv"
DEFAULT_OUT = DATA_DIR / "raw_candidates.csv"


def normalize_for_shingling(text: str) -> str:
    """Normalize text ONLY in memory for MinHash comparison (never mutates raw_text)."""
    s = (text or "").lower()
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def build_minhash(text: str, num_perm: int = 128, shingle_size: int = 5) -> MinHash:
    """Build character/word n-gram MinHash signature for Jaccard similarity."""
    m = MinHash(num_perm=num_perm)
    norm = normalize_for_shingling(text)
    words = norm.split()
    if len(words) >= shingle_size:
        shingles = (" ".join(words[i : i + shingle_size]) for i in range(len(words) - shingle_size + 1))
    else:
        # Fallback to character 4-grams for short sentences
        k = 4
        shingles = (norm[i : i + k] for i in range(max(1, len(norm) - k + 1)))
    for sh in shingles:
        m.update(sh.encode("utf-8"))
    return m


def deduplicate_articles(df: pd.DataFrame, threshold: float = 0.8, num_perm: int = 128) -> pd.DataFrame:
    """Remove near-duplicate articles (e.g., syndicated Antara copies across portals)."""
    lsh = MinHashLSH(threshold=threshold, num_perm=num_perm)
    kept_article_ids: set[str] = set()

    grouped = df.groupby("article_id", sort=False)["raw_text"].apply(lambda s: " ".join(s.astype(str)))
    for article_id, full_text in grouped.items():
        mh = build_minhash(full_text, num_perm=num_perm, shingle_size=5)
        if lsh.query(mh):
            continue
        lsh.insert(str(article_id), mh)
        kept_article_ids.add(str(article_id))

    before = df["article_id"].nunique()
    out = df[df["article_id"].isin(kept_article_ids)].copy()
    print(f"[Article Dedup] {before} -> {out['article_id'].nunique()} unique articles (threshold={threshold})")
    return out


def deduplicate_sentences(df: pd.DataFrame, threshold: float = 0.8, num_perm: int = 128) -> pd.DataFrame:
    """Remove exact and near-duplicate sentences while preserving original `raw_text`."""
    lsh = MinHashLSH(threshold=threshold, num_perm=num_perm)
    seen_exact: set[str] = set()
    kept_indices: list[int] = []

    for idx, raw_text in df["raw_text"].items():
        norm = normalize_for_shingling(str(raw_text))
        if not norm or norm in seen_exact:
            continue
        mh = build_minhash(norm, num_perm=num_perm, shingle_size=3)
        if lsh.query(mh):
            continue
        seen_exact.add(norm)
        lsh.insert(f"s_{idx}", mh)
        kept_indices.append(idx)

    out = df.loc[kept_indices].reset_index(drop=True)
    print(f"[Sentence Dedup] {len(df)} -> {len(out)} unique sentences (threshold={threshold})")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="MinHash LSH deduplication for news corpus.")
    parser.add_argument("--input", type=Path, default=DEFAULT_IN, help="Input collected CSV.")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Output deduplicated CSV.")
    parser.add_argument("--threshold", type=float, default=0.8, help="MinHash LSH Jaccard threshold.")
    parser.add_argument("--num-perm", type=int, default=128, help="Number of MinHash permutations.")
    args = parser.parse_args()

    df = pd.read_csv(args.input)
    required_cols = [
        "sentence_id",
        "article_id",
        "url",
        "portal",
        "category",
        "position",
        "sentence_index",
        "title_context",
        "raw_text",
    ]
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns in {args.input}: {missing}")

    df = df.dropna(subset=["article_id", "raw_text"]).copy()
    df = deduplicate_articles(df, threshold=args.threshold, num_perm=args.num_perm)
    df = deduplicate_sentences(df, threshold=args.threshold, num_perm=args.num_perm)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    df[required_cols].to_csv(args.out, index=False, encoding="utf-8")

    n_sentences = len(df)
    n_articles = int(df["article_id"].nunique())
    n_categories = int(df["category"].nunique())

    print("\n=== Dedup Summary ===")
    print(f"Saved to       : {args.out}")
    print(f"Unique rows    : {n_sentences}")
    print(f"Unique articles: {n_articles}")
    print(f"Categories     : {n_categories}/7")
    for cat, cnt in df["category"].value_counts().items():
        print(f"  - {cat:30s}: {cnt:5d} ({100.0 * cnt / n_sentences:5.1f}%)")

    if n_sentences < 4000 or n_articles < 300 or n_categories < 7:
        print(
            "\nWARNING: DoD target is >= 4,000 unique sentences, >= 300 unique articles, and 7 categories."
        )


if __name__ == "__main__":
    main()

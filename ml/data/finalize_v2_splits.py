"""Finalize Kabarindong v2 labeled datasets into leak-free `ml/data/final/` splits (Checkpoint 2).

Applies all 66 adjudication corrections from `ml/data/v2/merged/review_outputs/`,
drops `BUANG` rows, preserves untouched `raw_text` and `full_content` (ready for SVM & IndoBERT),
performs stratified group split (85% train / 15% val strictly by `article_id`), and verifies
strict zero `article_id` overlap across all 4 splits.

Outputs under `ml/data/final/` (git-ignored):
- `train.csv`
- `val.csv`
- `test_news.csv`
- `articles_eval.csv` (includes full `full_content` for real AG-3 article aggregation)
- `dataset_report.json`
"""

from __future__ import annotations

import csv
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

csv.field_size_limit(min(sys.maxsize, 10_000_000))

DATA_DIR = Path(__file__).resolve().parent
MERGED_DIR = DATA_DIR / "v2" / "merged"
REV_ROOT = MERGED_DIR / "review_outputs"
FINAL_DIR = DATA_DIR / "final"

LABEL_MAP = {
    "POSITIF": "positive",
    "NETRAL": "neutral",
    "NEGATIF": "negative",
}


def load_review_overrides(sub: str, id_col: str) -> dict[str, tuple[str, str]]:
    """Return map id -> (human_final_label, human_notes)."""
    overrides: dict[str, tuple[str, str]] = {}
    folder = REV_ROOT / sub
    if not folder.exists():
        return overrides
    for fp in sorted(folder.glob("*.csv")):
        with fp.open("r", encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                rid = (r.get(id_col) or "").strip()
                lbl = (r.get("human_final_label") or "").strip().upper()
                notes = (r.get("human_notes") or "").strip()
                if rid and lbl:
                    overrides[rid] = (lbl, notes)
    return overrides


def load_and_apply_sentence_split(
    filename: str,
    rev_sub: str,
) -> tuple[list[dict[str, str]], dict[str, int]]:
    overrides = load_review_overrides(rev_sub, "sentence_id")
    with (MERGED_DIR / filename).open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    clean: list[dict[str, str]] = []
    stats = {"input": len(rows), "overridden": 0, "changed": 0, "dropped_buang": 0}

    for r in rows:
        sid = r["sentence_id"].strip()
        orig_lbl = r["gold_label"].strip().upper()
        final_lbl = orig_lbl
        notes = r.get("notes", "")
        if sid in overrides:
            stats["overridden"] += 1
            new_lbl, new_notes = overrides[sid]
            if new_lbl != orig_lbl:
                stats["changed"] += 1
            final_lbl = new_lbl
            if new_notes:
                notes = new_notes

        if final_lbl == "BUANG" or final_lbl not in LABEL_MAP:
            stats["dropped_buang"] += 1
            continue

        clean.append(
            {
                "sentence_id": sid,
                "article_id": r["article_id"].strip(),
                "url": r.get("url", "").strip(),
                "portal": r.get("portal", "").strip(),
                "category": r.get("category", "").strip(),
                "position": r.get("position", "").strip(),
                "sentence_index": str(r.get("sentence_index", "")),
                "title_context": r.get("title_context", ""),
                "raw_text": r["raw_text"],
                "label": LABEL_MAP[final_lbl],
                "gold_label_id": final_lbl,
                "notes": notes,
            }
        )
    return clean, stats


def load_and_apply_articles(filename: str, rev_sub: str) -> tuple[list[dict[str, str]], dict[str, int]]:
    overrides = load_review_overrides(rev_sub, "article_id")
    with (MERGED_DIR / filename).open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    clean: list[dict[str, str]] = []
    stats = {"input": len(rows), "overridden": 0, "changed": 0, "dropped_buang": 0}

    for r in rows:
        aid = r["article_id"].strip()
        orig_lbl = r["gold_article_label"].strip().upper()
        final_lbl = orig_lbl
        notes = r.get("notes", "")
        if aid in overrides:
            stats["overridden"] += 1
            new_lbl, new_notes = overrides[aid]
            if new_lbl != orig_lbl:
                stats["changed"] += 1
            final_lbl = new_lbl
            if new_notes:
                notes = new_notes

        if final_lbl == "BUANG" or final_lbl not in LABEL_MAP:
            stats["dropped_buang"] += 1
            continue

        clean.append(
            {
                "article_id": aid,
                "url": r.get("url", "").strip(),
                "portal": r.get("portal", "").strip(),
                "category": r.get("category", "").strip(),
                "title": r.get("title", ""),
                "lead_preview": r.get("lead_preview", ""),
                "full_content": r.get("full_content", ""),
                "sentence_count": str(r.get("sentence_count", "")),
                "label": LABEL_MAP[final_lbl],
                "gold_article_label_id": final_lbl,
                "notes": notes,
            }
        )
    return clean, stats


def stratified_group_split_by_article(
    rows: list[dict[str, str]],
    val_ratio: float = 0.15,
    seed: int = 42,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Split rows into train/val strictly by article_id while keeping class & category ratios balanced."""
    by_article: dict[str, list[dict[str, str]]] = defaultdict(list)
    for r in rows:
        by_article[r["article_id"]].append(r)

    # Group articles by their dominant label + category to stratify cleanly
    strata: dict[tuple[str, str], list[str]] = defaultdict(list)
    for aid, grp in by_article.items():
        dom_lbl = Counter(r["label"] for r in grp).most_common(1)[0][0]
        cat = grp[0]["category"]
        strata[(dom_lbl, cat)].append(aid)

    rng = random.Random(seed)
    val_aids: set[str] = set()
    train_aids: set[str] = set()

    for key in sorted(strata.keys()):
        aids = list(strata[key])
        rng.shuffle(aids)
        n_val = max(1, round(len(aids) * val_ratio)) if len(aids) >= 5 else 0
        for i, aid in enumerate(aids):
            if i < n_val:
                val_aids.add(aid)
            else:
                train_aids.add(aid)

    train_rows = [r for r in rows if r["article_id"] in train_aids]
    val_rows = [r for r in rows if r["article_id"] in val_aids]
    assert train_aids.isdisjoint(val_aids), "Leakage between train and val!"
    return train_rows, val_rows


def write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    FINAL_DIR.mkdir(parents=True, exist_ok=True)

    tv_rows, tv_stats = load_and_apply_sentence_split("train_val_2500_labeled.csv", "train_val")
    test_rows, test_stats = load_and_apply_sentence_split("test_600_labeled.csv", "test")
    art_rows, art_stats = load_and_apply_articles("artikel_250_full_labeled.csv", "artikel_full")

    train_rows, val_rows = stratified_group_split_by_article(tv_rows, val_ratio=0.15, seed=42)

    # STRICT ZERO-LEAKAGE CHECK ACROSS ALL 4 SPLITS
    ids_train = {r["article_id"] for r in train_rows}
    ids_val = {r["article_id"] for r in val_rows}
    ids_test = {r["article_id"] for r in test_rows}
    ids_art = {r["article_id"] for r in art_rows}
    assert ids_train.isdisjoint(ids_val), "Leakage: train vs val"
    assert ids_train.isdisjoint(ids_test), "Leakage: train vs test"
    assert ids_val.isdisjoint(ids_test), "Leakage: val vs test"
    assert ids_art.isdisjoint(ids_train | ids_val | ids_test), "Leakage: articles_eval vs sentence splits"

    sent_fields = [
        "sentence_id",
        "article_id",
        "url",
        "portal",
        "category",
        "position",
        "sentence_index",
        "title_context",
        "raw_text",
        "label",
        "gold_label_id",
        "notes",
    ]
    art_fields = [
        "article_id",
        "url",
        "portal",
        "category",
        "title",
        "lead_preview",
        "full_content",
        "sentence_count",
        "label",
        "gold_article_label_id",
        "notes",
    ]

    write_csv(FINAL_DIR / "train.csv", train_rows, sent_fields)
    write_csv(FINAL_DIR / "val.csv", val_rows, sent_fields)
    write_csv(FINAL_DIR / "test_news.csv", test_rows, sent_fields)
    write_csv(FINAL_DIR / "articles_eval.csv", art_rows, art_fields)

    report = {
        "zero_leakage_verified": True,
        "unique_articles": {
            "train": len(ids_train),
            "val": len(ids_val),
            "test_news": len(ids_test),
            "articles_eval": len(ids_art),
            "total_unique": len(ids_train | ids_val | ids_test | ids_art),
        },
        "adjudication_stats": {
            "train_val": tv_stats,
            "test_news": test_stats,
            "articles_eval": art_stats,
        },
        "counts": {
            "train": len(train_rows),
            "val": len(val_rows),
            "test_news": len(test_rows),
            "articles_eval": len(art_rows),
        },
        "label_distribution": {
            "train": dict(Counter(r["label"] for r in train_rows)),
            "val": dict(Counter(r["label"] for r in val_rows)),
            "test_news": dict(Counter(r["label"] for r in test_rows)),
            "articles_eval": dict(Counter(r["label"] for r in art_rows)),
        },
        "category_distribution": {
            "train": dict(Counter(r["category"] for r in train_rows)),
            "val": dict(Counter(r["category"] for r in val_rows)),
            "test_news": dict(Counter(r["category"] for r in test_rows)),
            "articles_eval": dict(Counter(r["category"] for r in art_rows)),
        },
    }
    (FINAL_DIR / "dataset_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

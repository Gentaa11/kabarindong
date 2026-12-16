"""Compute Cohen's/Fleiss' Kappa and export leak-free raw-text splits for Kabarindong (T11).

Supports both exported Google Sheets CSV files and direct `.xlsx` workbooks using only
Python stdlib (plus no external Excel dependency required).

Auto-detects annotator columns (`label_*`, e.g. `label_Rahar..label_Rina` for 6 annotators
or `label_A1..label_A7`) and keeps `raw_text` completely untouched for future Upgrade 3 (IndoBERT).

Usage:
    # Calibration check (Day 3 — target Kappa >= 0.61)
    python ml/data/compute_kappa_and_split.py --mode calibration \
        --calibration ml/data/kalibrasi_100.csv

    # Finalize clean splits (Day 5)
    python ml/data/compute_kappa_and_split.py --mode finalize \
        --train-val ml/data/train_val_2500.csv \
        --test ml/data/test_600.csv \
        --articles ml/data/artikel_160.csv \
        --out-dir ml/data/final
"""

from __future__ import annotations

import argparse
import csv
import itertools
import json
import random
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path

VALID_SENTIMENT_LABELS: tuple[str, ...] = ("POSITIF", "NETRAL", "NEGATIF")
ALL_ANNOTATION_LABELS: frozenset[str] = frozenset({"POSITIF", "NETRAL", "NEGATIF", "BUANG"})

_LABEL_TO_CANONICAL: dict[str, str] = {
    "POSITIF": "positive",
    "POSITIVE": "positive",
    "NETRAL": "neutral",
    "NEUTRAL": "neutral",
    "NEGATIF": "negative",
    "NEGATIVE": "negative",
}


@dataclass(frozen=True)
class PairwiseKappaResult:
    """Pairwise Cohen's Kappa between two annotators."""

    annotator_a: str
    annotator_b: str
    n_items: int
    agreement: float
    kappa: float


@dataclass(frozen=True)
class CalibrationSummary:
    """Summary metrics for multi-annotator calibration sheet."""

    annotator_columns: list[str]
    total_rows: int
    complete_rows: int
    mean_pairwise_kappa: float
    fleiss_kappa: float
    passed_threshold: bool
    threshold: float
    pairwise_results: list[PairwiseKappaResult]
    disagreement_ids: list[str]


@dataclass(frozen=True)
class PairwiseSheetSummary:
    """Summary metrics for double-annotated blind sheets (test_600 / artikel_160)."""

    total_rows: int
    both_labeled_rows: int
    agreement: float
    cohen_kappa: float
    passed_threshold: bool
    conflict_rows: list[dict[str, str]]
    unresolved_conflicts: list[dict[str, str]]


def normalize_label(raw: str | None) -> str:
    """Normalize annotation label string (uppercase, stripped)."""
    if raw is None:
        return ""
    return raw.strip().upper()


def cohen_kappa(labels_a: Sequence[str], labels_b: Sequence[str]) -> float:
    """Compute Cohen's Kappa between two equal-length sequences of discrete labels."""
    if len(labels_a) != len(labels_b):
        raise ValueError("labels_a and labels_b must have identical length")
    n = len(labels_a)
    if n == 0:
        return 0.0

    po = sum(1 for a, b in zip(labels_a, labels_b, strict=True) if a == b) / n
    counts_a = Counter(labels_a)
    counts_b = Counter(labels_b)
    categories = set(counts_a) | set(counts_b)
    pe = sum((counts_a[c] / n) * (counts_b[c] / n) for c in categories)

    if abs(1.0 - pe) <= 1e-12:
        return 1.0 if abs(1.0 - po) <= 1e-12 else 0.0
    return round((po - pe) / (1.0 - pe), 6)


def fleiss_kappa(
    ratings_per_item: Sequence[Sequence[str]],
    categories: Sequence[str] = VALID_SENTIMENT_LABELS,
) -> float:
    """Compute Fleiss' Kappa for multiple annotators rating the same items."""
    if not ratings_per_item:
        return 0.0

    n_items = len(ratings_per_item)
    n_raters = len(ratings_per_item[0])
    if n_raters < 2:
        return 0.0

    cat_list = list(categories)
    counts_matrix: list[list[int]] = []
    for item_ratings in ratings_per_item:
        if len(item_ratings) != n_raters:
            raise ValueError("Every item in Fleiss' Kappa must have the same number of raters")
        c = Counter(item_ratings)
        counts_matrix.append([c.get(cat, 0) for cat in cat_list])

    total_assignments = n_items * n_raters
    p_j = [
        sum(row[j] for row in counts_matrix) / total_assignments for j in range(len(cat_list))
    ]
    p_e = sum(p * p for p in p_j)

    p_i_sum = 0.0
    denom = n_raters * (n_raters - 1)
    for row in counts_matrix:
        p_i_sum += (sum(n_ij * n_ij for n_ij in row) - n_raters) / denom
    p_bar = p_i_sum / n_items

    if abs(1.0 - p_e) <= 1e-12:
        return 1.0 if abs(1.0 - p_bar) <= 1e-12 else 0.0
    return round((p_bar - p_e) / (1.0 - p_e), 6)


def _col_letters_to_idx(cell_ref: str) -> int:
    letters = "".join(ch for ch in cell_ref if ch.isalpha()).upper()
    idx = 0
    for ch in letters:
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx - 1


def read_xlsx_sheet(xlsx_path: Path, sheet_name: str) -> list[dict[str, str]]:
    """Read a named worksheet from an `.xlsx` file using stdlib zipfile + XML."""
    ns_main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    ns_rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

    with zipfile.ZipFile(xlsx_path, "r") as zf:
        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            sst = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in sst.findall(f"{{{ns_main}}}si"):
                text_parts = [t.text or "" for t in si.iter(f"{{{ns_main}}}t")]
                shared_strings.append("".join(text_parts))

        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rel_map = {rel.attrib["Id"]: rel.attrib["Target"] for rel in rels}

        target_path: str | None = None
        for sheet in wb.findall(f".//{{{ns_main}}}sheet"):
            if sheet.attrib.get("name") == sheet_name:
                rid = sheet.attrib[f"{{{ns_rel}}}id"]
                rel_target = rel_map[rid].lstrip("/")
                target_path = rel_target if rel_target.startswith("xl/") else f"xl/{rel_target}"
                break

        if not target_path:
            raise ValueError(f"Sheet '{sheet_name}' not found in {xlsx_path}")

        sheet_xml = ET.fromstring(zf.read(target_path))
        raw_rows: list[list[str]] = []
        for row_el in sheet_xml.findall(f".//{{{ns_main}}}sheetData/{{{ns_main}}}row"):
            cells: dict[int, str] = {}
            max_col = -1
            for c_el in row_el.findall(f"{{{ns_main}}}c"):
                col_idx = _col_letters_to_idx(c_el.attrib.get("r", "A1"))
                max_col = max(max_col, col_idx)
                cell_type = c_el.attrib.get("t", "")
                val = ""
                if cell_type == "inlineStr":
                    val = "".join(t.text or "" for t in c_el.iter(f"{{{ns_main}}}t"))
                else:
                    v_el = c_el.find(f"{{{ns_main}}}v")
                    if v_el is not None and v_el.text is not None:
                        if cell_type == "s":
                            val = shared_strings[int(v_el.text)]
                        else:
                            val = v_el.text
                cells[col_idx] = val
            if max_col >= 0:
                raw_rows.append([cells.get(i, "") for i in range(max_col + 1)])

    if not raw_rows:
        return []
    headers = [h.strip() for h in raw_rows[0]]
    records: list[dict[str, str]] = []
    for values in raw_rows[1:]:
        padded = values + [""] * max(0, len(headers) - len(values))
        if not any(v.strip() for v in padded):
            continue
        records.append({headers[i]: padded[i] for i in range(len(headers)) if headers[i]})
    return records


def load_table(path: Path, *, sheet_name: str | None = None) -> list[dict[str, str]]:
    """Load rows from either a CSV file or an `.xlsx` sheet."""
    if path.suffix.lower() == ".xlsx":
        if not sheet_name:
            raise ValueError("sheet_name is required when reading an .xlsx file")
        return read_xlsx_sheet(path, sheet_name)
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        return [dict(row) for row in csv.DictReader(fh)]


def write_csv(path: Path, rows: Sequence[dict[str, str]], fieldnames: Sequence[str]) -> None:
    """Write rows to UTF-8 CSV file creating parent directories automatically."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(fieldnames), extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def detect_calibration_label_columns(rows: Sequence[dict[str, str]]) -> list[str]:
    """Auto-detect annotator columns (`label_*`, e.g. `label_Rahar..label_Rina`)."""
    if not rows:
        return []
    return [
        col
        for col in rows[0]
        if col.startswith("label_") and col not in {"label_1", "label_2"}
    ]


def evaluate_calibration(
    rows: Sequence[dict[str, str]],
    *,
    threshold: float = 0.61,
) -> CalibrationSummary:
    """Compute pairwise Cohen's Kappa and Fleiss' Kappa across all calibration annotators."""
    label_cols = detect_calibration_label_columns(rows)
    if len(label_cols) < 2:
        raise ValueError(f"Expected >= 2 calibration label_* columns, found: {label_cols}")

    pairwise_results: list[PairwiseKappaResult] = []
    for col_a, col_b in itertools.combinations(label_cols, 2):
        seq_a: list[str] = []
        seq_b: list[str] = []
        for row in rows:
            la = normalize_label(row.get(col_a))
            lb = normalize_label(row.get(col_b))
            if la in VALID_SENTIMENT_LABELS and lb in VALID_SENTIMENT_LABELS:
                seq_a.append(la)
                seq_b.append(lb)
        agree = (
            sum(1 for a, b in zip(seq_a, seq_b, strict=True) if a == b) / len(seq_a)
            if seq_a
            else 0.0
        )
        pairwise_results.append(
            PairwiseKappaResult(
                annotator_a=col_a,
                annotator_b=col_b,
                n_items=len(seq_a),
                agreement=round(agree, 4),
                kappa=cohen_kappa(seq_a, seq_b) if seq_a else 0.0,
            )
        )

    complete_ratings: list[list[str]] = []
    disagreement_ids: list[str] = []
    for row in rows:
        labels = [normalize_label(row.get(c)) for c in label_cols]
        valid = [lbl for lbl in labels if lbl in VALID_SENTIMENT_LABELS]
        if len(valid) == len(label_cols):
            complete_ratings.append(valid)
            if len(set(valid)) > 1:
                disagreement_ids.append(str(row.get("sentence_id", "")))

    scored_pairs = [r.kappa for r in pairwise_results if r.n_items > 0]
    mean_pairwise = round(sum(scored_pairs) / len(scored_pairs), 6) if scored_pairs else 0.0
    fk = fleiss_kappa(complete_ratings, VALID_SENTIMENT_LABELS) if complete_ratings else 0.0

    return CalibrationSummary(
        annotator_columns=label_cols,
        total_rows=len(rows),
        complete_rows=len(complete_ratings),
        mean_pairwise_kappa=mean_pairwise,
        fleiss_kappa=fk,
        passed_threshold=(mean_pairwise >= threshold and fk >= threshold),
        threshold=threshold,
        pairwise_results=pairwise_results,
        disagreement_ids=disagreement_ids,
    )


def evaluate_pairwise_sheet(
    rows: Sequence[dict[str, str]],
    *,
    label1_col: str = "label_1",
    label2_col: str = "label_2",
    gold_col: str = "gold_label",
    threshold: float = 0.61,
) -> PairwiseSheetSummary:
    """Compute Cohen's Kappa between `label_1` & `label_2` and surface adjudication conflicts."""
    seq1: list[str] = []
    seq2: list[str] = []
    conflicts: list[dict[str, str]] = []
    unresolved: list[dict[str, str]] = []

    for row in rows:
        l1 = normalize_label(row.get(label1_col))
        l2 = normalize_label(row.get(label2_col))
        gold = normalize_label(row.get(gold_col))

        if l1 in VALID_SENTIMENT_LABELS and l2 in VALID_SENTIMENT_LABELS:
            seq1.append(l1)
            seq2.append(l2)

        if l1 and l2 and l1 != l2:
            conflicts.append(dict(row))
            if gold not in ALL_ANNOTATION_LABELS:
                unresolved.append(dict(row))

    agree = (
        sum(1 for a, b in zip(seq1, seq2, strict=True) if a == b) / len(seq1) if seq1 else 0.0
    )
    kappa = cohen_kappa(seq1, seq2) if seq1 else 0.0

    return PairwiseSheetSummary(
        total_rows=len(rows),
        both_labeled_rows=len(seq1),
        agreement=round(agree, 4),
        cohen_kappa=kappa,
        passed_threshold=kappa >= threshold,
        conflict_rows=conflicts,
        unresolved_conflicts=unresolved,
    )


def resolve_gold_label(
    row: dict[str, str],
    *,
    gold_col: str = "gold_label",
    label1_col: str = "label_1",
    label2_col: str = "label_2",
) -> str:
    """Return explicit gold label, or consensus when label_1 == label_2."""
    gold = normalize_label(row.get(gold_col))
    if gold in ALL_ANNOTATION_LABELS:
        return gold
    l1 = normalize_label(row.get(label1_col))
    l2 = normalize_label(row.get(label2_col))
    if l1 and l1 == l2 and l1 in ALL_ANNOTATION_LABELS:
        return l1
    return ""


def group_split_by_article_id(
    rows: Sequence[dict[str, str]],
    *,
    val_ratio: float = 0.15,
    seed: int = 42,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Split rows strictly by `article_id` so zero articles leak between train and validation."""
    if not rows:
        return [], []

    by_article: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        aid = str(row["article_id"])
        by_article[aid].append(dict(row))

    article_ids = sorted(by_article.keys())
    rng = random.Random(seed)
    rng.shuffle(article_ids)

    target_val_rows = max(1, int(round(len(rows) * val_ratio))) if len(article_ids) > 1 else 0
    val_rows: list[dict[str, str]] = []
    train_rows: list[dict[str, str]] = []
    val_aids: set[str] = set()
    train_aids: set[str] = set()

    for aid in article_ids:
        grp = by_article[aid]
        remaining_for_train = len(train_aids) + (len(article_ids) - len(val_aids))
        if len(val_rows) < target_val_rows and remaining_for_train > 1:
            val_rows.extend(grp)
            val_aids.add(aid)
        else:
            train_rows.extend(grp)
            train_aids.add(aid)

    assert train_aids.isdisjoint(val_aids), "Article leakage detected between train and val!"
    return train_rows, val_rows


def _prepare_clean_sentence_rows(
    rows: Sequence[dict[str, str]],
    *,
    use_pair_consensus: bool = False,
) -> list[dict[str, str]]:
    """Filter BUANG/empty labels and preserve untouched raw_text + canonical label."""
    cleaned: list[dict[str, str]] = []
    for row in rows:
        raw_label = (
            resolve_gold_label(row)
            if use_pair_consensus
            else normalize_label(row.get("gold_label"))
        )
        if raw_label not in VALID_SENTIMENT_LABELS:
            continue
        cleaned.append(
            {
                "sentence_id": str(row.get("sentence_id", "")),
                "article_id": str(row.get("article_id", "")),
                "url": str(row.get("url", "")),
                "portal": str(row.get("portal", "")),
                "category": str(row.get("category", "")),
                "position": str(row.get("position", "")),
                "sentence_index": str(row.get("sentence_index", "")),
                "title_context": str(row.get("title_context", "")),
                "raw_text": str(row.get("raw_text", "")),
                "label": _LABEL_TO_CANONICAL[raw_label],
                "gold_label_id": raw_label,
            }
        )
    return cleaned


def _prepare_clean_article_rows(rows: Sequence[dict[str, str]]) -> list[dict[str, str]]:
    cleaned: list[dict[str, str]] = []
    for row in rows:
        raw_label = resolve_gold_label(row, gold_col="gold_article_label")
        if raw_label not in VALID_SENTIMENT_LABELS:
            continue
        cleaned.append(
            {
                "article_id": str(row.get("article_id", "")),
                "url": str(row.get("url", "")),
                "portal": str(row.get("portal", "")),
                "category": str(row.get("category", "")),
                "title": str(row.get("title", "")),
                "lead_preview": str(row.get("lead_preview", "")),
                "sentence_count": str(row.get("sentence_count", "")),
                "label": _LABEL_TO_CANONICAL[raw_label],
                "gold_article_label_id": raw_label,
            }
        )
    return cleaned


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute Cohen's/Fleiss' Kappa and export leak-free raw-text dataset splits."
    )
    parser.add_argument("--mode", choices=["calibration", "finalize"], required=True)
    parser.add_argument("--calibration", type=Path, default=Path("ml/data/kalibrasi_100.csv"))
    parser.add_argument("--train-val", type=Path, default=Path("ml/data/train_val_2500.csv"))
    parser.add_argument("--test", type=Path, default=Path("ml/data/test_600.csv"))
    parser.add_argument("--articles", type=Path, default=Path("ml/data/artikel_160.csv"))
    parser.add_argument("--out-dir", type=Path, default=Path("ml/data/final"))
    parser.add_argument("--val-ratio", type=float, default=0.15)
    parser.add_argument("--threshold", type=float, default=0.61)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    if args.mode == "calibration":
        rows = load_table(args.calibration, sheet_name="2_Kalibrasi_100")
        summary = evaluate_calibration(rows, threshold=args.threshold)
        print(json.dumps(asdict(summary), indent=2, ensure_ascii=False))
        return

    train_val_raw = load_table(args.train_val, sheet_name="3_Train_Val_2500")
    test_raw = load_table(args.test, sheet_name="4_Test_600")
    art_raw = load_table(args.articles, sheet_name="5_Artikel_160")

    test_kappa = evaluate_pairwise_sheet(test_raw, threshold=args.threshold)
    art_kappa = evaluate_pairwise_sheet(
        art_raw, gold_col="gold_article_label", threshold=args.threshold
    )

    if test_kappa.unresolved_conflicts:
        write_csv(
            args.out_dir / "conflicts_test_to_adjudicate.csv",
            test_kappa.unresolved_conflicts,
            list(test_raw[0].keys()),
        )
    if art_kappa.unresolved_conflicts:
        write_csv(
            args.out_dir / "conflicts_articles_to_adjudicate.csv",
            art_kappa.unresolved_conflicts,
            list(art_raw[0].keys()),
        )

    clean_tv = _prepare_clean_sentence_rows(train_val_raw, use_pair_consensus=False)
    clean_test = _prepare_clean_sentence_rows(test_raw, use_pair_consensus=True)
    clean_articles = _prepare_clean_article_rows(art_raw)

    train_rows, val_rows = group_split_by_article_id(
        clean_tv, val_ratio=args.val_ratio, seed=args.seed
    )

    # Strict cross-split zero-leakage verification
    ids_train = {r["article_id"] for r in train_rows}
    ids_val = {r["article_id"] for r in val_rows}
    ids_test = {r["article_id"] for r in clean_test}
    ids_art = {r["article_id"] for r in clean_articles}
    assert ids_train.isdisjoint(ids_val), "article_id leakage: train vs val"
    assert ids_train.isdisjoint(ids_test), "article_id leakage: train vs test"
    assert ids_val.isdisjoint(ids_test), "article_id leakage: val vs test"
    assert ids_art.isdisjoint(ids_train | ids_val | ids_test), "article_id leakage: articles_eval"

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
    ]
    art_fields = [
        "article_id",
        "url",
        "portal",
        "category",
        "title",
        "lead_preview",
        "sentence_count",
        "label",
        "gold_article_label_id",
    ]

    write_csv(args.out_dir / "train.csv", train_rows, sent_fields)
    write_csv(args.out_dir / "val.csv", val_rows, sent_fields)
    write_csv(args.out_dir / "test_news.csv", clean_test, sent_fields)
    write_csv(args.out_dir / "articles_eval.csv", clean_articles, art_fields)

    report = {
        "test_cohen_kappa": test_kappa.cohen_kappa,
        "test_passed_threshold": test_kappa.passed_threshold,
        "test_unresolved_conflicts": len(test_kappa.unresolved_conflicts),
        "articles_cohen_kappa": art_kappa.cohen_kappa,
        "articles_unresolved_conflicts": len(art_kappa.unresolved_conflicts),
        "counts": {
            "train": len(train_rows),
            "val": len(val_rows),
            "test_news": len(clean_test),
            "articles_eval": len(clean_articles),
        },
        "label_distribution": {
            "train": dict(Counter(r["label"] for r in train_rows)),
            "val": dict(Counter(r["label"] for r in val_rows)),
            "test_news": dict(Counter(r["label"] for r in clean_test)),
            "articles_eval": dict(Counter(r["label"] for r in clean_articles)),
        },
    }
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "dataset_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

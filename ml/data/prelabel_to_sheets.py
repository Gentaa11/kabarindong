"""Split raw_candidates.csv strictly by article_id and pre-label train/val for Google Sheets (T04).

Produces 4 ready-to-import CSV files for Google Sheets (`Dataset Anotasi Kabarindong`):
1. `kalibrasi_100.csv`  : 100 sentences for 7-person calibration (+ label_A1..label_A7).
2. `train_val_2500.csv` : 2,500 sentences with `prelabel_auto` (InSet lexicon / optional HF model)
                          + `assigned_to` split evenly across 7 team members.
3. `test_600.csv`       : 600 blind test sentences (STRICTLY WITHOUT `prelabel_auto`!)
                          + paired distinct `anotator_1` and `anotator_2`.
4. `artikel_160.csv`    : 160 whole articles for article-level aggregation (AG-3) evaluation.

Usage:
    uv run --with pandas --with httpx python ml/data/prelabel_to_sheets.py
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import httpx
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent
DEFAULT_IN = DATA_DIR / "raw_candidates.csv"
INSET_POS_URL = "https://raw.githubusercontent.com/fajri91/InSet/master/positive.tsv"
INSET_NEG_URL = "https://raw.githubusercontent.com/fajri91/InSet/master/negative.tsv"

DEFAULT_MEMBERS = [
    "Anggota_1",
    "Anggota_2",
    "Anggota_3",
    "Anggota_4",
    "Anggota_5",
    "Anggota_6",
    "Anggota_7",
]

# Event-polarity domain boosters aligned with Panduan Anotasi R1-R19
NEWS_POS_BOOST: dict[str, float] = {
    "berhasil": 3.0,
    "juara": 3.5,
    "menang": 3.0,
    "prestasi": 3.0,
    "medali": 3.0,
    "diresmikan": 2.5,
    "bantuan": 2.5,
    "disalurkan": 2.5,
    "pulih": 2.5,
    "normal": 2.0,
    "rampung": 2.5,
    "tumbuh": 2.5,
    "ditangkap": 2.5,
    "divonis": 2.0,
    "apresiasi": 2.5,
    "beasiswa": 2.5,
    "stabil": 2.0,
    "aman": 2.0,
}

NEWS_NEG_BOOST: dict[str, float] = {
    "tewas": -4.0,
    "meninggal": -3.5,
    "korban": -2.5,
    "banjir": -3.5,
    "gempa": -3.0,
    "longsor": -3.5,
    "kebakaran": -3.5,
    "korupsi": -4.0,
    "suap": -4.0,
    "tersangka": -3.5,
    "anjlok": -3.5,
    "rugi": -3.0,
    "kerugian": -3.0,
    "mengeluh": -3.0,
    "keluhan": -3.0,
    "dikritik": -3.0,
    "kritik": -2.5,
    "protes": -3.0,
    "demonstrasi": -2.5,
    "menolak": -2.5,
    "gagal": -3.5,
    "kalah": -3.0,
    "kecelakaan": -3.5,
    "phk": -3.5,
    "pencurian": -3.5,
    "narkoba": -3.5,
    "waspada": -2.0,
    "ancaman": -3.0,
    "duka": -3.0,
    "melemah": -2.5,
    "rusak": -3.0,
    "bocor": -2.5,
}

NEGATIONS = {"tidak", "tak", "bukan", "belum", "tanpa", "jangan"}


def load_inset_lexicon() -> dict[str, float]:
    """Download/cache official InSet lexicon and merge news event-polarity weights."""
    lex_dir = DATA_DIR / "lexicon"
    lex_dir.mkdir(parents=True, exist_ok=True)
    lexicon: dict[str, float] = {}

    for fname, url in (("positive.tsv", INSET_POS_URL), ("negative.tsv", INSET_NEG_URL)):
        path = lex_dir / fname
        if not path.exists():
            try:
                resp = httpx.get(url, timeout=20.0, follow_redirects=True)
                resp.raise_for_status()
                path.write_text(resp.text, encoding="utf-8")
            except Exception as exc:
                print(f"[InSet] Could not download {fname} ({exc}); using built-in news lexicon.")
                continue

        try:
            df_lex = pd.read_csv(path, sep="\t")
            word_col = df_lex.columns[0]
            weight_col = df_lex.columns[1]
            for word, weight in zip(df_lex[word_col], df_lex[weight_col], strict=False):
                w = str(word).strip().lower()
                if w:
                    lexicon[w] = lexicon.get(w, 0.0) + float(weight)
        except Exception as exc:
            print(f"[InSet] Failed parsing {fname}: {exc}")

    for word, weight in NEWS_POS_BOOST.items():
        lexicon[word] = max(lexicon.get(word, 0.0), weight)
    for word, weight in NEWS_NEG_BOOST.items():
        lexicon[word] = min(lexicon.get(word, 0.0), weight)

    print(f"[Prelabel] Loaded lexicon size: {len(lexicon)} entries")
    return lexicon


def prelabel_sentence_lexicon(text: str, lexicon: dict[str, float]) -> tuple[str, float]:
    """Produce a transparent initial label suggestion (POSITIF/NEGATIF/NETRAL) using InSet + negation."""
    tokens = re.findall(r"[a-zA-Z]+", (text or "").lower())
    if not tokens:
        return "NETRAL", 0.0

    # Special R7 check: "tidak ada korban jiwa" -> POSITIF
    joined = " ".join(tokens)
    if "tidak ada korban jiwa" in joined or "nihil korban" in joined:
        return "POSITIF", 3.0

    score = 0.0
    negate_window = 0
    for i, tok in enumerate(tokens):
        if tok in NEGATIONS:
            negate_window = 2
            continue

        val = lexicon.get(tok, 0.0)
        # Check bigram in lexicon
        if i + 1 < len(tokens):
            bg = f"{tok} {tokens[i + 1]}"
            if bg in lexicon:
                val += lexicon[bg]

        if val != 0.0 and negate_window > 0:
            val = -0.6 * val
            negate_window = 0
        elif negate_window > 0:
            negate_window -= 1

        score += val

    if score >= 2.0:
        return "POSITIF", round(score, 2)
    if score <= -2.0:
        return "NEGATIF", round(score, 2)
    return "NETRAL", round(score, 2)


def allocate_articles_to_splits(
    df: pd.DataFrame,
    n_cal: int = 100,
    n_test: int = 600,
    n_train: int = 2500,
    n_articles_eval: int = 160,
    seed: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Allocate whole articles into 4 strictly disjoint splits (zero article_id overlap)."""
    art_meta = (
        df.groupby("article_id", as_index=False)
        .agg(
            category=("category", "first"),
            url=("url", "first"),
            portal=("portal", "first"),
            title=("title_context", "first"),
            sentence_count=("sentence_id", "count"),
        )
        .sample(frac=1.0, random_state=seed)
        .reset_index(drop=True)
    )

    # Interleave articles across categories so every split stays category-balanced
    by_cat: dict[str, list[str]] = {}
    for row in art_meta.itertuples(index=False):
        by_cat.setdefault(str(row.category), []).append(str(row.article_id))

    interleaved_ids: list[str] = []
    cats = sorted(by_cat.keys())
    while any(by_cat[c] for c in cats):
        for c in cats:
            if by_cat[c]:
                interleaved_ids.append(by_cat[c].pop(0))

    grouped_rows = {aid: grp for aid, grp in df.groupby("article_id", sort=False)}

    def take_until_sentences(target: int, cursor: int) -> tuple[list[str], pd.DataFrame, int]:
        chosen_ids: list[str] = []
        frames: list[pd.DataFrame] = []
        total = 0
        while cursor < len(interleaved_ids) and total < target:
            aid = interleaved_ids[cursor]
            cursor += 1
            grp = grouped_rows[aid]
            chosen_ids.append(aid)
            frames.append(grp)
            total += len(grp)
        combined = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=df.columns)
        if len(combined) > target:
            # Trim excess sentences from the final selected article so exact count is met
            # without moving that article into any other split.
            combined = combined.iloc[:target].copy()
        return chosen_ids, combined, cursor

    cursor = 0
    cal_ids, df_cal, cursor = take_until_sentences(n_cal, cursor)
    test_ids, df_test, cursor = take_until_sentences(n_test, cursor)
    train_ids, df_train, cursor = take_until_sentences(n_train, cursor)

    # Remaining articles for whole-article evaluation (target 160)
    remaining_ids = interleaved_ids[cursor:]
    if len(remaining_ids) >= n_articles_eval:
        eval_art_ids = remaining_ids[:n_articles_eval]
    else:
        # Fallback: take all remaining strictly disjoint articles
        eval_art_ids = remaining_ids
        print(
            f"[WARN] Only {len(eval_art_ids)} disjoint articles remain for artikel_160 "
            f"(target {n_articles_eval}). Increase collected corpus if you want exact 160."
        )

    # Strictly verify zero article_id overlap across all 4 splits
    s_cal, s_test, s_train, s_eval = set(cal_ids), set(test_ids), set(train_ids), set(eval_art_ids)
    assert s_cal.isdisjoint(s_test), "Leakage between kalibrasi and test!"
    assert s_cal.isdisjoint(s_train), "Leakage between kalibrasi and train!"
    assert s_test.isdisjoint(s_train), "Leakage between test and train!"
    assert s_eval.isdisjoint(s_cal | s_test | s_train), "Leakage between artikel_eval and sentence splits!"

    # Build article-level evaluation table
    eval_rows: list[dict[str, str | int]] = []
    for aid in eval_art_ids:
        grp = grouped_rows[aid].sort_values("sentence_index")
        first = grp.iloc[0]
        lead_sents = grp[grp["position"] == "lead"]["raw_text"].tolist()[:3]
        lead_preview = " ".join(str(x) for x in lead_sents)[:500]
        eval_rows.append(
            {
                "article_id": aid,
                "url": first["url"],
                "portal": first["portal"],
                "category": first["category"],
                "title": first["title_context"],
                "lead_preview": lead_preview,
                "sentence_count": int(len(grp)),
            }
        )
    df_art_eval = pd.DataFrame(eval_rows)

    return df_cal, df_train, df_test, df_art_eval


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare 4 Google Sheets CSVs for Kabarindong.")
    parser.add_argument("--input", type=Path, default=DEFAULT_IN, help="Path to raw_candidates.csv")
    parser.add_argument("--out-dir", type=Path, default=DATA_DIR, help="Directory to save 4 CSVs")
    parser.add_argument("--members", nargs=7, default=DEFAULT_MEMBERS, help="7 annotator names")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    df = pd.read_csv(args.input)
    members = list(args.members)

    df_cal, df_train, df_test, df_art_eval = allocate_articles_to_splits(df, seed=args.seed)

    # 1. Tab 2: kalibrasi_100.csv (7 independent label columns, NO prelabel)
    for i in range(1, 8):
        df_cal[f"label_A{i}"] = ""
    df_cal["notes"] = ""
    cal_path = args.out_dir / "kalibrasi_100.csv"
    df_cal.to_csv(cal_path, index=False, encoding="utf-8")

    # 2. Tab 3: train_val_2500.csv (WITH prelabel_auto + assigned_to evenly split across 7 members)
    lexicon = load_inset_lexicon()
    prelabels = [prelabel_sentence_lexicon(t, lexicon) for t in df_train["raw_text"].astype(str)]
    df_train["prelabel_auto"] = [p[0] for p in prelabels]
    df_train["prelabel_score"] = [p[1] for p in prelabels]
    df_train["assigned_to"] = [members[i % len(members)] for i in range(len(df_train))]
    df_train["gold_label"] = ""
    df_train["confidence"] = ""
    df_train["notes"] = ""
    train_path = args.out_dir / "train_val_2500.csv"
    df_train.to_csv(train_path, index=False, encoding="utf-8")

    # 3. Tab 4: test_600.csv (BLIND: STRICTLY NO prelabel_auto! Paired distinct annotators)
    assert "prelabel_auto" not in df_test.columns, "test_600 MUST NOT contain prelabel_auto!"
    pairs = [(members[i], members[(i + 1) % len(members)]) for i in range(len(members))]
    df_test["anotator_1"] = [pairs[i % len(pairs)][0] for i in range(len(df_test))]
    df_test["anotator_2"] = [pairs[i % len(pairs)][1] for i in range(len(df_test))]
    df_test["label_1"] = ""
    df_test["label_2"] = ""
    df_test["gold_label"] = ""
    df_test["notes"] = ""
    test_path = args.out_dir / "test_600.csv"
    df_test.to_csv(test_path, index=False, encoding="utf-8")

    # 4. Tab 5 / Part 2: artikel_160.csv (whole-article evaluation)
    if not df_art_eval.empty:
        df_art_eval["anotator_1"] = [pairs[i % len(pairs)][0] for i in range(len(df_art_eval))]
        df_art_eval["anotator_2"] = [pairs[i % len(pairs)][1] for i in range(len(df_art_eval))]
        df_art_eval["gold_article_label"] = ""
        df_art_eval["notes"] = ""
    art_path = args.out_dir / "artikel_160.csv"
    df_art_eval.to_csv(art_path, index=False, encoding="utf-8")

    print("\n=== Google Sheets Export Summary ===")
    print(f"1. {cal_path.name:20s}: {len(df_cal):4d} rows ({df_cal['article_id'].nunique()} articles)")
    print(f"2. {train_path.name:20s}: {len(df_train):4d} rows ({df_train['article_id'].nunique()} articles)")
    print("   prelabel_auto dist   :", df_train["prelabel_auto"].value_counts().to_dict())
    print(f"3. {test_path.name:20s}: {len(df_test):4d} rows ({df_test['article_id'].nunique()} articles) [BLIND - no prelabel]")
    print(f"4. {art_path.name:20s}: {len(df_art_eval):4d} articles")


if __name__ == "__main__":
    main()

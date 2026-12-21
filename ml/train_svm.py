"""Reproducible training script for Kabarindong production Linear SVM artifact (v2.0).

Trains the winning Linear SVM configuration selected via the unified Colab experiment
(`ml/notebooks/01_kabarindong_nlp_full_pipeline.ipynb`, saved in `ml/benchmarks/best_config.json`)
on `ml/data/final/` (`train.csv` + `val.csv` after locking hyperparameters on `val.csv`),
verifies evaluation metrics on untouched holdout `test_news.csv` (597 sentences) and
`articles_eval.csv` (246 full articles using fair TRD default AG-3 parameters without tuning
leakage), exports `backend/artifacts/svm/model.joblib` (<= 25 MB, TRD §8.4 schema), and writes
`backend/artifacts/svm/metadata.json` with verified SHA-256 checksum.

Usage:
    uv run --project backend python ml/train_svm.py
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import joblib
import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

csv.field_size_limit(min(sys.maxsize, 10_000_000))

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "backend"))

from app.analysis.aggregator import AggregationParams, aggregate_article  # noqa: E402
from app.ml.svm_predictor import SvmSentimentPredictor  # noqa: E402
from app.nlp.preprocess import preprocess_for_svm  # noqa: E402
from app.nlp.segmenter import clean_news_boilerplate, segment_article  # noqa: E402

FINAL_DIR = REPO_ROOT / "ml" / "data" / "final"
ARTIFACT_DIR = REPO_ROOT / "backend" / "artifacts" / "svm"
MODEL_PATH = ARTIFACT_DIR / "model.joblib"
META_PATH = ARTIFACT_DIR / "metadata.json"

MODEL_VERSION = "svm-linear-tfidf-v2.0"
CLASSES = ["negative", "neutral", "positive"]
CLASS_TO_IDX = {c: i for i, c in enumerate(CLASSES)}

# Winning hyperparameters locked on val.csv (74.83% Macro-F1) from unified Colab experiment
BEST_C = 0.1
CLASS_WEIGHT: str | None = None
USE_STEMMING = False
NEGATION_TAGGING = False
WORD_NGRAM_RANGE = (1, 1)
CHAR_NGRAM_RANGE = (3, 5)
CALIBRATION_METHOD = "sigmoid"
# Fair TRD §8.3 default AG-3 parameters (outperformed 5-fold CV tuning: 63.26% vs 62.52% Macro-F1)
AGGREGATION_PARAMS = {
    "w_title": 2.0,
    "w_lead": 1.5,
    "w_body": 1.0,
    "tau": 0.20,
    "iota": 0.15,
    "low_conf_margin": 0.05,
    "low_conf_max_prob": 0.60,
    "mixed_threshold": 0.30,
}


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(65_536):
            h.update(chunk)
    return h.hexdigest()


def compute_ece_and_brier(
    y_true: list[str], probs: np.ndarray, n_bins: int = 10
) -> tuple[float, float]:
    y_idx = np.array([CLASS_TO_IDX[y] for y in y_true])
    y_oh = np.eye(3)[y_idx]
    brier = float(np.mean(np.sum((probs - y_oh) ** 2, axis=1)))
    confs = np.max(probs, axis=1)
    preds = np.argmax(probs, axis=1)
    accs = (preds == y_idx).astype(float)
    ece = 0.0
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    for b in range(n_bins):
        if b > 0:
            mask = (confs > bins[b]) & (confs <= bins[b + 1])
        else:
            mask = (confs >= bins[b]) & (confs <= bins[b + 1])
        if np.any(mask):
            gap = abs(float(np.mean(accs[mask])) - float(np.mean(confs[mask])))
            ece += (np.sum(mask) / len(y_idx)) * gap
    return round(float(ece), 4), round(brier, 4)


def bootstrap_macro_f1_ci(
    y_true: list[str], y_pred: list[str], n_boot: int = 1000, seed: int = 42
) -> list[float]:
    rng = np.random.default_rng(seed)
    yt = np.array(y_true)
    yp = np.array(y_pred)
    n = len(yt)
    scores = [
        f1_score(yt[idx], yp[idx], labels=CLASSES, average="macro", zero_division=0)
        for idx in (rng.integers(0, n, size=n) for _ in range(n_boot))
    ]
    lo, hi = np.percentile(scores, [2.5, 97.5])
    return [round(float(lo), 4), round(float(hi), 4)]


def extract_mean_word_coef(pipeline: Pipeline) -> tuple[np.ndarray, list[str]]:
    """Average LinearSVC word feature weights across all CV folds (TRD §8.3 K5)."""
    features_union: FeatureUnion = pipeline.named_steps["features"]
    word_vec: TfidfVectorizer = dict(features_union.transformer_list)["word_tfidf"]
    word_names = [str(t) for t in word_vec.get_feature_names_out()]
    n_word = len(word_names)

    cal_clf: CalibratedClassifierCV = pipeline.named_steps["clf"]
    fold_coefs: list[np.ndarray] = []
    for cal_est in cal_clf.calibrated_classifiers_:
        base = getattr(cal_est, "estimator", None) or getattr(cal_est, "base_estimator", None)
        coef = np.asarray(base.coef_, dtype=np.float32)  # shape (3, total_features)
        # Reorder rows to canonical CLASSES = ["negative", "neutral", "positive"]
        cls_list = list(base.classes_)
        order = [cls_list.index(c) for c in CLASSES]
        fold_coefs.append(coef[order, :n_word])

    mean_word_coef = np.mean(fold_coefs, axis=0).astype(np.float32)
    return mean_word_coef, word_names


def main() -> None:
    train_rows = load_csv(FINAL_DIR / "train.csv")
    val_rows = load_csv(FINAL_DIR / "val.csv")
    test_rows = load_csv(FINAL_DIR / "test_news.csv")
    art_rows = load_csv(FINAL_DIR / "articles_eval.csv")

    # Combine train + val (2,499 clean news sentences) after locking all hyperparameters on val
    fit_rows = train_rows + val_rows
    x_fit = [
        preprocess_for_svm(
            r["raw_text"], use_stemming=USE_STEMMING, negation_tagging=NEGATION_TAGGING
        )
        for r in fit_rows
    ]
    y_fit = [r["label"] for r in fit_rows]

    x_test = [
        preprocess_for_svm(
            r["raw_text"], use_stemming=USE_STEMMING, negation_tagging=NEGATION_TAGGING
        )
        for r in test_rows
    ]
    y_test = [r["label"] for r in test_rows]

    features = FeatureUnion(
        [
            (
                "word_tfidf",
                TfidfVectorizer(
                    ngram_range=WORD_NGRAM_RANGE,
                    sublinear_tf=True,
                    min_df=2,
                    dtype=np.float32,
                ),
            ),
            (
                "char_tfidf",
                TfidfVectorizer(
                    analyzer="char_wb",
                    ngram_range=CHAR_NGRAM_RANGE,
                    sublinear_tf=True,
                    min_df=3,
                    max_features=40_000,
                    dtype=np.float32,
                ),
            ),
        ]
    )
    clf = CalibratedClassifierCV(
        LinearSVC(C=BEST_C, class_weight=CLASS_WEIGHT, random_state=42),
        cv=5,
        method=CALIBRATION_METHOD,
    )
    pipeline = Pipeline([("features", features), ("clf", clf)])
    pipeline.fit(x_fit, y_fit)

    # Evaluate on untouched test_news.csv (597 sentences)
    test_probs = np.asarray(pipeline.predict_proba(x_test), dtype=np.float64)
    cls_order = list(pipeline.named_steps["clf"].classes_)
    col_order = [cls_order.index(c) for c in CLASSES]
    test_probs_ordered = test_probs[:, col_order]
    test_preds = [CLASSES[int(i)] for i in np.argmax(test_probs_ordered, axis=1)]

    test_f1 = round(float(f1_score(y_test, test_preds, labels=CLASSES, average="macro")), 4)
    test_acc = round(float(accuracy_score(y_test, test_preds)), 4)
    test_ci = bootstrap_macro_f1_ci(y_test, test_preds)
    test_ece, test_brier = compute_ece_and_brier(y_test, test_probs_ordered)

    mean_word_coef, word_names = extract_mean_word_coef(pipeline)

    # Save initial bundle without calibrator first so SvmSentimentPredictor can run on articles
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    bundle = {
        "schema_format": "kabarindong-svm-bundle-v1",
        "model_version": MODEL_VERSION,
        "classes": CLASSES,
        "pipeline": pipeline,
        "word_vectorizer_name": "word_tfidf",
        "word_coef_matrix": mean_word_coef,
        "word_feature_names": word_names,
        "preprocessing": {
            "use_stemming": USE_STEMMING,
            "negation_tagging": NEGATION_TAGGING,
        },
        "aggregation_params": AGGREGATION_PARAMS,
        "article_confidence_calibrator": None,
    }
    joblib.dump(bundle, MODEL_PATH, compress=3)

    # Evaluate all 246 full articles fairly with TRD default AG-3 params (zero tuning leakage)
    pred_tmp = SvmSentimentPredictor(MODEL_PATH)
    y_art = [r["label"] for r in art_rows]
    art_sent_preds = []
    for r in art_rows:
        segs = segment_article(r["title"], clean_news_boilerplate(r["full_content"]))
        raw_sents = [s.text for s in segs] if segs else [r["title"]]
        has_title = bool(segs and segs[0].is_title) if segs else True
        sp, _ = pred_tmp.predict_sentences(raw_sents, has_title=has_title)
        art_sent_preds.append(sp)

    ag_params = AggregationParams.from_dict(AGGREGATION_PARAMS)
    art_summaries = [aggregate_article(sp, params=ag_params) for sp in art_sent_preds]

    art_preds_all = [s.label for s in art_summaries]
    art_f1_all = round(float(f1_score(y_art, art_preds_all, labels=CLASSES, average="macro")), 4)
    art_acc_all = round(float(accuracy_score(y_art, art_preds_all)), 4)
    art_ci = bootstrap_macro_f1_ci(y_art, art_preds_all)

    # Fit article-level isotonic confidence calibrator (adjusts confidence score only, never labels)
    iso = IsotonicRegression(y_min=0.50, y_max=0.99, out_of_bounds="clip")
    iso.fit(
        [abs(s.net_tone) for s in art_summaries],
        [1.0 if s.label == y else 0.0 for s, y in zip(art_summaries, y_art, strict=True)],
    )
    bundle["aggregation_params"] = AGGREGATION_PARAMS
    bundle["article_confidence_calibrator"] = iso
    joblib.dump(bundle, MODEL_PATH, compress=3)

    sha = compute_sha256(MODEL_PATH)
    size_mb = round(MODEL_PATH.stat().st_size / (1024 * 1024), 3)
    assert size_mb <= 25.0, f"Artifact exceeds 25 MB limit: {size_mb} MB"

    metadata = {
        "model_version": MODEL_VERSION,
        "schema_format": "kabarindong-svm-bundle-v1",
        "sha256": sha,
        "artifact_size_mb": size_mb,
        "trained_at": datetime.now(UTC).isoformat(),
        "dataset_version": "kabarindong-news-v2-final",
        "train_samples": len(fit_rows),
        "test_samples": len(test_rows),
        "articles_eval_samples": len(art_rows),
        "metrics_news_test": {
            "f1_macro": test_f1,
            "accuracy": test_acc,
            "ci_95": test_ci,
            "ece": test_ece,
            "brier": test_brier,
        },
        "metrics_articles_eval": {
            "f1_macro_all_246_fair": art_f1_all,
            "accuracy_all_246_fair": art_acc_all,
            "ci_95_all_246": art_ci,
            "aggregation_tuning": "trd_default_selected_over_5fold_cv",
        },
        "hyperparameters": {
            "algorithm": "CalibratedClassifierCV(LinearSVC)",
            "train_domain": "news_only",
            "C": BEST_C,
            "class_weight": CLASS_WEIGHT,
            "calibration_method": CALIBRATION_METHOD,
            "calibration_cv": 5,
            "word_ngram_range": list(WORD_NGRAM_RANGE),
            "char_wb_ngram_range": list(CHAR_NGRAM_RANGE),
            "use_stemming": USE_STEMMING,
            "negation_tagging": NEGATION_TAGGING,
            "aggregation_params": AGGREGATION_PARAMS,
        },
    }
    META_PATH.write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(metadata, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

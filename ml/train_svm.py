"""Reproducible training script for Kabarindong production Linear SVM artifact (T19).

Trains the winning Linear SVM configuration selected via E1-E5 on `ml/data/final/`
(`train.csv` + `val.csv` after hyperparameter lock on `val.csv`), verifies evaluation metrics
on untouched holdout `test_news.csv` (597 sentences) and `articles_eval.csv` (246 full articles),
exports `backend/artifacts/svm/model.joblib` (<= 25 MB, TRD §8.4 schema), and writes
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

MODEL_VERSION = "svm-linear-tfidf-v1.0"
CLASSES = ["negative", "neutral", "positive"]
CLASS_TO_IDX = {c: i for i, c in enumerate(CLASSES)}

# Winning hyperparameters locked from E1-E5 validation experiments
BEST_C = 0.1
USE_STEMMING = False
NEGATION_TAGGING = True
CALIBRATION_METHOD = "sigmoid"
AGGREGATION_PARAMS = {
    "w_title": 3.0,
    "w_lead": 1.5,
    "w_body": 1.0,
    "tau": 0.25,
    "iota": 0.10,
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


def compute_ece_and_brier(y_true: list[str], probs: np.ndarray, n_bins: int = 10) -> tuple[float, float]:
    y_idx = np.array([CLASS_TO_IDX[y] for y in y_true])
    y_oh = np.eye(3)[y_idx]
    brier = float(np.mean(np.sum((probs - y_oh) ** 2, axis=1)))
    confs = np.max(probs, axis=1)
    preds = np.argmax(probs, axis=1)
    accs = (preds == y_idx).astype(float)
    ece = 0.0
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    for b in range(n_bins):
        mask = (confs > bins[b]) & (confs <= bins[b + 1]) if b > 0 else (confs >= bins[b]) & (confs <= bins[b + 1])
        if np.any(mask):
            ece += (np.sum(mask) / len(y_idx)) * abs(float(np.mean(accs[mask])) - float(np.mean(confs[mask])))
    return round(float(ece), 4), round(brier, 4)


def bootstrap_macro_f1_ci(y_true: list[str], y_pred: list[str], n_boot: int = 1000, seed: int = 42) -> list[float]:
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
        preprocess_for_svm(r["raw_text"], use_stemming=USE_STEMMING, negation_tagging=NEGATION_TAGGING)
        for r in fit_rows
    ]
    y_fit = [r["label"] for r in fit_rows]

    x_test = [
        preprocess_for_svm(r["raw_text"], use_stemming=USE_STEMMING, negation_tagging=NEGATION_TAGGING)
        for r in test_rows
    ]
    y_test = [r["label"] for r in test_rows]

    features = FeatureUnion(
        [
            (
                "word_tfidf",
                TfidfVectorizer(
                    ngram_range=(1, 2),
                    sublinear_tf=True,
                    min_df=2,
                    dtype=np.float32,
                ),
            ),
            (
                "char_tfidf",
                TfidfVectorizer(
                    analyzer="char_wb",
                    ngram_range=(3, 5),
                    sublinear_tf=True,
                    min_df=3,
                    max_features=40_000,
                    dtype=np.float32,
                ),
            ),
        ]
    )
    clf = CalibratedClassifierCV(
        LinearSVC(C=BEST_C, class_weight="balanced", random_state=42),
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

    # Save initial bundle without calibrator first so we can run SvmSentimentPredictor on dev articles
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

    # Tune AG-3 aggregation params on stratified 123 dev articles (NEVER touching 123 holdout)
    pred_tmp = SvmSentimentPredictor(MODEL_PATH)
    y_art = [r["label"] for r in art_rows]
    art_sent_preds = []
    for r in art_rows:
        segs = segment_article(r["title"], clean_news_boilerplate(r["full_content"]))
        raw_sents = [s.text for s in segs] if segs else [r["title"]]
        has_title = bool(segs and segs[0].is_title) if segs else True
        sp, _ = pred_tmp.predict_sentences(raw_sents, has_title=has_title)
        art_sent_preds.append(sp)

    by_lbl: dict[str, list[int]] = {c: [] for c in CLASSES}
    for i, y in enumerate(y_art):
        by_lbl[y].append(i)
    dev_idx, hold_idx = [], []
    for c in CLASSES:
        half = len(by_lbl[c]) // 2
        dev_idx.extend(by_lbl[c][:half])
        hold_idx.extend(by_lbl[c][half:])

    best_ag_params = AggregationParams.from_dict(AGGREGATION_PARAMS)
    best_dev_f1 = -1.0
    for w_t in (1.5, 2.0, 2.5, 3.0):
        for w_l in (1.2, 1.5, 2.0):
            for tau in (0.10, 0.15, 0.20, 0.25):
                for iota in (0.10, 0.15, 0.20):
                    cand = AggregationParams(w_title=w_t, w_lead=w_l, w_body=1.0, tau=tau, iota=iota)
                    preds_dev = [aggregate_article(art_sent_preds[i], params=cand).label for i in dev_idx]
                    f1_dev = float(
                        f1_score([y_art[i] for i in dev_idx], preds_dev, labels=CLASSES, average="macro")
                    )
                    if f1_dev > best_dev_f1:
                        best_dev_f1 = f1_dev
                        best_ag_params = cand

    tuned_ag_dict = {
        "w_title": best_ag_params.w_title,
        "w_lead": best_ag_params.w_lead,
        "w_body": best_ag_params.w_body,
        "tau": best_ag_params.tau,
        "iota": best_ag_params.iota,
        "low_conf_margin": best_ag_params.low_conf_margin,
        "low_conf_max_prob": best_ag_params.low_conf_max_prob,
        "mixed_threshold": best_ag_params.mixed_threshold,
    }
    art_summaries = [aggregate_article(sp, params=best_ag_params) for sp in art_sent_preds]

    iso = IsotonicRegression(y_min=0.50, y_max=0.99, out_of_bounds="clip")
    iso.fit(
        [abs(art_summaries[i].net_tone) for i in dev_idx],
        [1.0 if art_summaries[i].label == y_art[i] else 0.0 for i in dev_idx],
    )
    bundle["aggregation_params"] = tuned_ag_dict
    bundle["article_confidence_calibrator"] = iso
    joblib.dump(bundle, MODEL_PATH, compress=3)

    art_preds_all = [s.label for s in art_summaries]
    art_f1_all = round(float(f1_score(y_art, art_preds_all, labels=CLASSES, average="macro")), 4)
    art_acc_all = round(float(accuracy_score(y_art, art_preds_all)), 4)
    art_f1_hold = round(
        float(
            f1_score(
                [y_art[i] for i in hold_idx],
                [art_preds_all[i] for i in hold_idx],
                labels=CLASSES,
                average="macro",
            )
        ),
        4,
    )
    art_ci = bootstrap_macro_f1_ci(y_art, art_preds_all)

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
            "f1_macro_all_246": art_f1_all,
            "accuracy_all_246": art_acc_all,
            "f1_macro_holdout_123": art_f1_hold,
            "ci_95_all_246": art_ci,
        },
        "hyperparameters": {
            "algorithm": "CalibratedClassifierCV(LinearSVC)",
            "train_domain": "news_only",
            "C": BEST_C,
            "class_weight": "balanced",
            "calibration_method": CALIBRATION_METHOD,
            "calibration_cv": 5,
            "word_ngram_range": [1, 2],
            "char_wb_ngram_range": [3, 5],
            "use_stemming": USE_STEMMING,
            "negation_tagging": NEGATION_TAGGING,
            "aggregation_params": tuned_ag_dict,
        },
    }
    META_PATH.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(metadata, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

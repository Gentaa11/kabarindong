"""Production Linear SVM predictor with K5 explainability & K6 margins (TRD §8.2-8.4, T19)."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path
from typing import Any, cast

import joblib
import numpy as np

from app.analysis.aggregator import AggregationParams, ArticleCalibratorProtocol
from app.ml.predictor import (
    ArticleExplainability,
    SentencePrediction,
    SentimentLabel,
    SentimentPredictor,
    TermContribution,
)
from app.nlp.preprocess import preprocess_for_svm

EXPECTED_SCHEMA_FORMAT = "kabarindong-svm-bundle-v1"
EXPECTED_CLASSES: tuple[SentimentLabel, SentimentLabel, SentimentLabel] = (
    "negative",
    "neutral",
    "positive",
)


class _IsotonicArticleCalibratorAdapter:
    """Adapter wrapping a fitted 1D IsotonicRegression on |S| for ArticleCalibratorProtocol."""

    def __init__(self, iso_model: Any) -> None:
        self._iso = iso_model

    def predict(self, x: list[list[float]]) -> Sequence[float]:
        arr = np.array([row[0] for row in x], dtype=np.float64)
        out = self._iso.predict(arr)
        return [float(v) for v in out]


class SvmSentimentPredictor(SentimentPredictor):
    """Linear SVM + TF-IDF predictor loaded from SHA-256 verified `model.joblib`."""

    def __init__(self, model_path: Path, metadata: dict[str, Any] | None = None) -> None:
        bundle: dict[str, Any] = joblib.load(model_path)
        schema_format = str(bundle.get("schema_format", ""))
        if schema_format != EXPECTED_SCHEMA_FORMAT:
            raise ValueError(
                f"Unsupported SVM bundle schema_format={schema_format!r}; "
                f"expected {EXPECTED_SCHEMA_FORMAT!r}."
            )

        classes = tuple(str(c) for c in bundle.get("classes", ()))
        if classes != EXPECTED_CLASSES:
            raise ValueError(
                f"Invalid SVM bundle classes={classes!r}; expected {EXPECTED_CLASSES!r}."
            )

        self._model_version: str = str(
            bundle.get("model_version")
            or (metadata or {}).get("model_version")
            or "svm-linear-tfidf-v1.0"
        )
        self._pipeline: Any = bundle["pipeline"]
        self._features_step: Any = self._pipeline.named_steps["features"]
        self._classifier: Any = self._pipeline.named_steps["clf"]
        self._word_vectorizer_name: str = str(bundle.get("word_vectorizer_name", "word_tfidf"))
        self._word_vectorizer: Any = dict(self._features_step.transformer_list)[
            self._word_vectorizer_name
        ]
        self._word_coef_matrix: np.ndarray = np.asarray(
            bundle["word_coef_matrix"], dtype=np.float32
        )
        self._word_feature_names: list[str] = [str(t) for t in bundle["word_feature_names"]]

        pre_cfg = bundle.get("preprocessing") or {}
        self._use_stemming: bool = bool(pre_cfg.get("use_stemming", True))
        self._negation_tagging: bool = bool(pre_cfg.get("negation_tagging", False))

        raw_ag = bundle.get("aggregation_params") or {}
        self._aggregation_params: AggregationParams = AggregationParams.from_dict(raw_ag)

        raw_cal = bundle.get("article_confidence_calibrator")
        if raw_cal is None:
            self._article_calibrator: ArticleCalibratorProtocol | None = None
        elif hasattr(raw_cal, "predict"):
            self._article_calibrator = _IsotonicArticleCalibratorAdapter(raw_cal)
        else:
            self._article_calibrator = None

        self._class_index: dict[SentimentLabel, int] = {
            cast(SentimentLabel, str(cls)): idx
            for idx, cls in enumerate(self._classifier.classes_)
        }

    @property
    def model_version(self) -> str:
        return self._model_version

    @property
    def model_backend(self) -> str:
        return "svm"

    @property
    def aggregation_params(self) -> AggregationParams:
        return self._aggregation_params

    @property
    def article_confidence_calibrator(self) -> ArticleCalibratorProtocol | None:
        return self._article_calibrator

    def _compute_mean_decision_margins(self, x_features: Any) -> np.ndarray:
        """Compute mean LinearSVC decision_function across all CV folds (TRD §8.3 K6)."""
        fold_estimators = getattr(self._classifier, "calibrated_classifiers_", None)
        if fold_estimators:
            fold_scores: list[np.ndarray] = []
            for cal_est in fold_estimators:
                base = getattr(cal_est, "estimator", None) or getattr(
                    cal_est, "base_estimator", None
                )
                if base is not None and hasattr(base, "decision_function"):
                    dec = np.asarray(base.decision_function(x_features), dtype=np.float64)
                    if dec.ndim == 1:
                        dec = dec.reshape(-1, 1)
                    fold_scores.append(dec)
            if fold_scores:
                return np.asarray(np.mean(fold_scores, axis=0), dtype=np.float64)
        # Fallback if classifier exposes decision_function directly
        if hasattr(self._classifier, "decision_function"):
            return np.asarray(self._classifier.decision_function(x_features), dtype=np.float64)
        return np.zeros((x_features.shape[0], 3), dtype=np.float64)

    def predict_sentences(
        self,
        sentences: list[str],
        *,
        has_title: bool = True,
    ) -> tuple[list[SentencePrediction], ArticleExplainability]:
        if not sentences:
            empty_exp = ArticleExplainability(
                method="linear_svm_coef",
                top_positive_features=[],
                top_negative_features=[],
            )
            return [], empty_exp

        preprocessed = [
            preprocess_for_svm(
                s or "",
                use_stemming=self._use_stemming,
                negation_tagging=self._negation_tagging,
            )
            for s in sentences
        ]

        x_all = self._features_step.transform(preprocessed)
        x_word = self._word_vectorizer.transform(preprocessed)
        probs_matrix = np.asarray(self._classifier.predict_proba(x_all), dtype=np.float64)
        margins_matrix = self._compute_mean_decision_margins(x_all)

        idx_neg = self._class_index["negative"]
        idx_neu = self._class_index["neutral"]
        idx_pos = self._class_index["positive"]

        # Class order in word_coef_matrix is always ["negative", "neutral", "positive"]
        coef_neg = self._word_coef_matrix[0]
        coef_neu = self._word_coef_matrix[1]
        coef_pos = self._word_coef_matrix[2]
        coef_by_label: dict[SentimentLabel, np.ndarray] = {
            "negative": coef_neg,
            "neutral": coef_neu,
            "positive": coef_pos,
        }

        predictions: list[SentencePrediction] = []
        agg_pos: dict[str, float] = defaultdict(float)
        agg_neg: dict[str, float] = defaultdict(float)

        for i, pre_text in enumerate(preprocessed):
            is_title = bool(has_title and i == 0)

            # Guard completely empty / whitespace-only sentences
            if not pre_text.strip():
                predictions.append(
                    SentencePrediction(
                        index=i,
                        is_title=is_title,
                        label="neutral",
                        probabilities={"negative": 0.0, "neutral": 1.0, "positive": 0.0},
                        confidence=1.0,
                        score=0.0,
                        margins={"negative": -1.0, "neutral": 1.0, "positive": -1.0},
                        top_terms=[],
                    )
                )
                continue

            p_neg = round(float(probs_matrix[i, idx_neg]), 6)
            p_pos = round(float(probs_matrix[i, idx_pos]), 6)
            p_neu = round(max(0.0, min(1.0, 1.0 - p_neg - p_pos)), 6)
            probabilities: dict[SentimentLabel, float] = {
                "negative": p_neg,
                "neutral": p_neu,
                "positive": p_pos,
            }
            label: SentimentLabel = max(probabilities, key=lambda c: probabilities[c])
            confidence = round(probabilities[label], 6)
            score = round(max(-1.0, min(1.0, p_pos - p_neg)), 6)

            margins: dict[SentimentLabel, float] = {
                "negative": round(float(margins_matrix[i, idx_neg]), 4),
                "neutral": round(float(margins_matrix[i, idx_neu]), 4),
                "positive": round(float(margins_matrix[i, idx_pos]), 4),
            }

            # K5 sparse feature contribution: x_word[i, j] * W_word[c, j]
            row = x_word.getrow(i)
            col_indices = row.indices
            col_values = row.data

            sent_contribs: list[tuple[str, float]] = []
            cls_coef = coef_by_label[label]
            for col_j, x_val in zip(col_indices, col_values, strict=True):
                if col_j >= len(self._word_feature_names):
                    continue
                term = self._word_feature_names[col_j]
                val_f = float(x_val)

                c_pred = val_f * float(cls_coef[col_j])
                if c_pred > 0.0:
                    sent_contribs.append((term, c_pred))

                c_pos = val_f * float(coef_pos[col_j])
                if c_pos > 0.0:
                    agg_pos[term] += c_pos

                c_neg = val_f * float(coef_neg[col_j])
                if c_neg > 0.0:
                    agg_neg[term] += c_neg

            sent_contribs.sort(key=lambda kv: (-kv[1], kv[0]))
            top_terms = [
                TermContribution(term=t, contribution=round(v, 4))
                for t, v in sent_contribs[:3]
            ]

            predictions.append(
                SentencePrediction(
                    index=i,
                    is_title=is_title,
                    label=label,
                    probabilities=probabilities,
                    confidence=confidence,
                    score=score,
                    margins=margins,
                    top_terms=top_terms,
                )
            )

        top_pos = [
            TermContribution(term=t, contribution=round(v, 4))
            for t, v in sorted(agg_pos.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
        ]
        top_neg = [
            TermContribution(term=t, contribution=round(v, 4))
            for t, v in sorted(agg_neg.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
        ]
        explainability = ArticleExplainability(
            method="linear_svm_coef",
            top_positive_features=top_pos,
            top_negative_features=top_neg,
        )
        return predictions, explainability

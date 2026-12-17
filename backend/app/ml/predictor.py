"""Abstract ML predictor contract for Kabarindong (TRD §8.2)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Literal

SentimentLabel = Literal["positive", "neutral", "negative"]


@dataclass(frozen=True)
class TermContribution:
    """Single word/phrase contribution toward a sentiment class (K5)."""

    term: str
    contribution: float


@dataclass(frozen=True)
class SentencePrediction:
    """Standardized per-sentence sentiment output returned by any predictor backend."""

    index: int
    is_title: bool
    label: SentimentLabel
    probabilities: dict[SentimentLabel, float]
    confidence: float
    score: float
    margins: dict[SentimentLabel, float]
    top_terms: list[TermContribution]


@dataclass(frozen=True)
class ArticleExplainability:
    """Article-level aggregated feature contributions for explainability chart (K5)."""

    method: str
    top_positive_features: list[TermContribution]
    top_negative_features: list[TermContribution]


class SentimentPredictor(ABC):
    """Pluggable interface implemented by Dummy, Linear SVM, and future IndoBERT predictors."""

    @property
    @abstractmethod
    def model_version(self) -> str:
        """Semantic identifier of the loaded model artifact."""

    @property
    @abstractmethod
    def model_backend(self) -> str:
        """Backend family identifier: 'dummy', 'svm', or 'indobert'."""

    @property
    def aggregation_params(self) -> Any | None:
        """Optional model-specific AG-3 aggregation parameters loaded from artifact bundle."""
        return None

    @property
    def article_confidence_calibrator(self) -> Any | None:
        """Optional article-level isotonic confidence calibrator loaded from artifact bundle."""
        return None

    @abstractmethod
    def predict_sentences(
        self,
        sentences: list[str],
        *,
        has_title: bool = True,
    ) -> tuple[list[SentencePrediction], ArticleExplainability]:
        """Predict sentiment polarity, probabilities, margins, and feature attributions."""

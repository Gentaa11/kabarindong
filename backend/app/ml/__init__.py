"""ML sentiment prediction interfaces, dummy predictor, and hybrid loader."""

from app.ml.dummy_predictor import DummySentimentPredictor
from app.ml.loader import (
    compute_sha256,
    load_predictor,
    resolve_model_dir,
    verify_model_artifact,
    verify_sha256,
)
from app.ml.predictor import (
    ArticleExplainability,
    SentencePrediction,
    SentimentLabel,
    SentimentPredictor,
    TermContribution,
)

__all__ = [
    "ArticleExplainability",
    "DummySentimentPredictor",
    "SentencePrediction",
    "SentimentLabel",
    "SentimentPredictor",
    "TermContribution",
    "compute_sha256",
    "load_predictor",
    "resolve_model_dir",
    "verify_model_artifact",
    "verify_sha256",
]

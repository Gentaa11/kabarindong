"""Unit tests for SentimentPredictor contract, DummySentimentPredictor, and loader (T05)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.ml.dummy_predictor import DummySentimentPredictor
from app.ml.loader import (
    compute_sha256,
    load_predictor,
    verify_model_artifact,
    verify_sha256,
)
from app.ml.predictor import SentimentPredictor


def test_dummy_predictor_implements_interface() -> None:
    predictor = DummySentimentPredictor()
    assert isinstance(predictor, SentimentPredictor)
    assert predictor.model_backend == "dummy"
    assert predictor.model_version.startswith("dummy-")


def test_dummy_predictor_positive_negative_neutral_and_probabilities() -> None:
    predictor = DummySentimentPredictor()
    sentences = [
        "Timnas berhasil meraih juara dan bantuan disalurkan dengan aman.",
        "Banjir dan korupsi membuat omzet pedagang anjlok serta warga mengeluh.",
        "Rapat paripurna digelar pada Selasa pukul sepuluh pagi di gedung dewan.",
    ]
    preds, exp = predictor.predict_sentences(sentences, has_title=True)

    assert len(preds) == 3
    assert preds[0].is_title is True
    assert preds[1].is_title is False
    assert preds[2].is_title is False

    assert preds[0].label == "positive"
    assert preds[1].label == "negative"
    assert preds[2].label == "neutral"

    for pred in preds:
        assert set(pred.probabilities.keys()) == {"negative", "neutral", "positive"}
        assert sum(pred.probabilities.values()) == pytest.approx(1.0, abs=1e-5)
        assert all(0.0 <= p <= 1.0 for p in pred.probabilities.values())
        assert pred.confidence == pytest.approx(max(pred.probabilities.values()), abs=1e-6)
        assert -1.0 <= pred.score <= 1.0
        assert pred.score == pytest.approx(
            pred.probabilities["positive"] - pred.probabilities["negative"], abs=1e-5
        )
        assert set(pred.margins.keys()) == {"negative", "neutral", "positive"}

    assert exp.method == "dummy_keyword"
    assert len(exp.top_positive_features) > 0
    assert len(exp.top_negative_features) > 0


def test_dummy_predictor_negation_flips_polarity() -> None:
    predictor = DummySentimentPredictor()
    preds, _ = predictor.predict_sentences(
        ["Proyek perbaikan jalan tidak berhasil diselesaikan dan belum aman."],
        has_title=False,
    )
    assert len(preds) == 1
    assert preds[0].is_title is False
    assert preds[0].label == "negative"
    assert preds[0].score < 0.0


def test_dummy_predictor_empty_and_whitespace_inputs() -> None:
    predictor = DummySentimentPredictor()

    empty_preds, empty_exp = predictor.predict_sentences([])
    assert empty_preds == []
    assert empty_exp.top_positive_features == []
    assert empty_exp.top_negative_features == []

    ws_preds, _ = predictor.predict_sentences(["   ", ""])
    assert len(ws_preds) == 2
    for pred in ws_preds:
        assert pred.label == "neutral"
        assert sum(pred.probabilities.values()) == pytest.approx(1.0, abs=1e-5)
        assert -1.0 <= pred.score <= 1.0


def test_loader_dummy_and_invalid_backend(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MODEL_BACKEND", "dummy")
    predictor = load_predictor()
    assert isinstance(predictor, DummySentimentPredictor)

    with pytest.raises(ValueError, match="Unsupported MODEL_BACKEND"):
        load_predictor(model_backend="unknown_backend")

    with pytest.raises(NotImplementedError):
        load_predictor(model_backend="indobert")


def test_sha256_verification_and_artifact_check(tmp_path: Path) -> None:
    model_file = tmp_path / "model.joblib"
    model_file.write_bytes(b"kabarindong-dummy-model-bytes")
    digest = compute_sha256(model_file)

    assert verify_sha256(model_file, digest) == digest

    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        verify_sha256(model_file, "0" * 64)

    meta_file = tmp_path / "metadata.json"
    meta_file.write_text(
        json.dumps({"model_version": "svm-test-v1", "sha256": digest}),
        encoding="utf-8",
    )
    resolved_model, metadata = verify_model_artifact(tmp_path)
    assert resolved_model == model_file
    assert metadata["model_version"] == "svm-test-v1"

    # Corrupt artifact -> fail fast
    model_file.write_bytes(b"corrupted-bytes")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        verify_model_artifact(tmp_path)

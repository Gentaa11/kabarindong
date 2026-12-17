"""Unit tests for SvmSentimentPredictor, SHA-256 artifact integrity, K5/K6 & latency (T19)."""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from app.analysis.pipeline import analyze_article
from app.ml.loader import DEFAULT_LOCAL_MODEL_DIR, load_predictor, verify_model_artifact
from app.ml.predictor import SentimentPredictor
from app.ml.svm_predictor import SvmSentimentPredictor


def test_svm_artifact_exists_under_25mb_and_matches_sha256() -> None:
    model_path, metadata = verify_model_artifact(DEFAULT_LOCAL_MODEL_DIR)
    size_mb = model_path.stat().st_size / (1024 * 1024)
    assert size_mb <= 25.0, f"model.joblib too large: {size_mb:.2f} MB > 25 MB"
    assert str(metadata["model_version"]).startswith("svm-")
    assert "metrics_news_test" in metadata
    assert metadata["metrics_news_test"]["f1_macro"] >= 0.65


def test_svm_loader_fails_fast_on_corrupted_artifact(tmp_path: Path) -> None:
    src_model = DEFAULT_LOCAL_MODEL_DIR / "model.joblib"
    src_meta = DEFAULT_LOCAL_MODEL_DIR / "metadata.json"

    dst_model = tmp_path / "model.joblib"
    dst_meta = tmp_path / "metadata.json"
    dst_model.write_bytes(src_model.read_bytes() + b"corrupted-byte")
    dst_meta.write_text(src_meta.read_text(encoding="utf-8"), encoding="utf-8")

    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        load_predictor(
            model_backend="svm",
            model_source="local",
            model_local_dir=str(tmp_path),
        )


def test_svm_predictor_three_classes_k5_k6_and_probabilities() -> None:
    predictor = load_predictor(model_backend="svm", model_source="local")
    assert isinstance(predictor, SvmSentimentPredictor)
    assert isinstance(predictor, SentimentPredictor)
    assert predictor.model_backend == "svm"
    assert predictor.model_version.startswith("svm-")

    sentences = [
        "Ekonomi Indonesia tumbuh positif dan rupiah berhasil menguat signifikan pekan ini.",
        "Banjir bandang merendam ratusan rumah warga dan menewaskan tiga orang.",
        (
            "Sidang lanjutan perkara tersebut dijadwalkan digelar pada Senin pukul 10.00 WIB "
            "di PN Jakarta Pusat."
        ),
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
        assert set(pred.margins.keys()) == {"negative", "neutral", "positive"}

    assert exp.method == "linear_svm_coef"
    assert len(exp.top_positive_features) > 0
    assert len(exp.top_negative_features) > 0


def test_svm_predictor_handles_empty_and_whitespace_sentences() -> None:
    predictor = load_predictor(model_backend="svm", model_source="local")

    empty_preds, empty_exp = predictor.predict_sentences([])
    assert empty_preds == []
    assert empty_exp.method == "linear_svm_coef"
    assert empty_exp.top_positive_features == []
    assert empty_exp.top_negative_features == []

    ws_preds, _ = predictor.predict_sentences(["   ", ""])
    assert len(ws_preds) == 2
    for pred in ws_preds:
        assert pred.label == "neutral"
        assert sum(pred.probabilities.values()) == pytest.approx(1.0, abs=1e-5)


def test_svm_predictor_full_article_pipeline_and_latency_under_100ms() -> None:
    predictor = load_predictor(model_backend="svm", model_source="local")
    title = "Ekspor Nonmigas Indonesia Tumbuh Pesat dan Lampaui Target Tahunan"
    body = " ".join(
        [
            (
                "Kementerian Perdagangan melaporkan ekspor nonmigas nasional tumbuh 12 persen "
                "pada kuartal ketiga tahun ini."
            ),
            (
                "Peningkatan ekspor didorong oleh kinerja positif sektor manufaktur "
                "dan produk olahan pertanian."
            ),
            (
                "Pemerintah juga menyalurkan bantuan pembiayaan bagi pelaku UMKM "
                "yang berorientasi ekspor."
            ),
            "Rapat koordinasi evaluasi perdagangan digelar pada Selasa pagi di Jakarta.",
            (
                "Sejumlah asosiasi eksportir menyambut baik kebijakan penyederhanaan izin "
                "yang baru diresmikan."
            ),
            (
                "Nilai tukar rupiah turut menguat seiring masuknya aliran investasi asing "
                "ke pasar domestik."
            ),
        ]
        * 3
    )

    # Warm up LRU stemmer cache once, then measure realistic inference latency on 19 sentences
    analyze_article(title=title, content=body, predictor=predictor, input_type="text")

    t0 = time.perf_counter()
    response = analyze_article(title=title, content=body, predictor=predictor, input_type="text")
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    assert response.model_version == predictor.model_version
    assert response.sentiment.label == "positive"
    assert response.explainability.method == "linear_svm_coef"
    assert len(response.sentences) >= 15
    assert elapsed_ms < 100.0, f"Inference latency {elapsed_ms:.1f} ms exceeded 100 ms budget"


def test_metadata_json_schema_is_valid() -> None:
    meta = json.loads((DEFAULT_LOCAL_MODEL_DIR / "metadata.json").read_text(encoding="utf-8"))
    for key in (
        "model_version",
        "sha256",
        "trained_at",
        "dataset_version",
        "metrics_news_test",
        "hyperparameters",
    ):
        assert key in meta, f"Missing required metadata key: {key}"

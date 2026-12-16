"""Unit tests for T12: Net Tone AG-3 aggregator, K7 lexical engine, and analysis pipeline."""

from __future__ import annotations

from app.analysis.aggregator import AggregationParams, aggregate_article
from app.analysis.lexical import compute_lexical_analysis
from app.analysis.pipeline import analyze_article, truncate_snippet
from app.ml.dummy_predictor import DummySentimentPredictor
from app.ml.predictor import SentencePrediction, SentimentLabel


def _make_pred(
    index: int,
    *,
    is_title: bool = False,
    p_pos: float,
    p_neu: float,
    p_neg: float,
    margins: dict[SentimentLabel, float] | None = None,
) -> SentencePrediction:
    probs: dict[SentimentLabel, float] = {
        "positive": p_pos,
        "neutral": p_neu,
        "negative": p_neg,
    }
    label: SentimentLabel = max(probs, key=lambda c: probs[c])
    return SentencePrediction(
        index=index,
        is_title=is_title,
        label=label,
        probabilities=probs,
        confidence=probs[label],
        score=round(p_pos - p_neg, 6),
        margins=margins or {"positive": p_pos, "neutral": p_neu, "negative": p_neg},
        top_terms=[],
    )


def test_aggregator_handles_all_neutral_zero_division_guard() -> None:
    preds = [
        _make_pred(0, is_title=True, p_pos=0.0, p_neu=1.0, p_neg=0.0),
        _make_pred(1, p_pos=0.0, p_neu=1.0, p_neg=0.0),
        _make_pred(2, p_pos=0.0, p_neu=1.0, p_neg=0.0),
    ]
    summary = aggregate_article(preds)
    assert summary.label == "neutral"
    assert summary.net_tone == 0.0
    assert summary.intensity == 0.0
    assert summary.mixed is False
    assert summary.confidence == 0.99
    assert summary.probabilities.neutral == 1.0


def test_aggregator_empty_predictions_returns_low_confidence_neutral() -> None:
    summary = aggregate_article([])
    assert summary.label == "neutral"
    assert summary.low_confidence is True
    assert summary.confidence == 0.5


def test_aggregator_detects_mixed_and_low_confidence_and_position_weights() -> None:
    # Balanced positive + negative -> mixed=True (both >= 30% of V)
    mixed_preds = [
        _make_pred(0, is_title=True, p_pos=0.80, p_neu=0.10, p_neg=0.10),
        _make_pred(1, p_pos=0.10, p_neu=0.10, p_neg=0.80),
        _make_pred(2, p_pos=0.10, p_neu=0.10, p_neg=0.80),
    ]
    mixed_summary = aggregate_article(mixed_preds)
    assert mixed_summary.mixed is True
    assert -1.0 <= mixed_summary.net_tone <= 1.0
    assert 0.0 <= mixed_summary.intensity <= 1.0
    prob_sum = (
        mixed_summary.probabilities.positive
        + mixed_summary.probabilities.neutral
        + mixed_summary.probabilities.negative
    )
    assert abs(prob_sum - 1.0) <= 1e-5

    # Low max probability triggers low_confidence=True
    uncertain_preds = [
        _make_pred(0, is_title=True, p_pos=0.45, p_neu=0.40, p_neg=0.15),
        _make_pred(1, p_pos=0.45, p_neu=0.40, p_neg=0.15),
    ]
    uncertain_summary = aggregate_article(uncertain_preds)
    assert uncertain_summary.low_confidence is True

    # Title weight (2.0) dominates over 1 body sentence of opposite polarity
    title_wins = aggregate_article(
        [
            _make_pred(0, is_title=True, p_pos=0.90, p_neu=0.05, p_neg=0.05),
            _make_pred(1, p_pos=0.05, p_neu=0.05, p_neg=0.90),
        ],
        params=AggregationParams(w_title=2.0, w_lead=1.0, w_body=1.0),
    )
    assert title_wins.label == "positive"
    assert title_wins.net_tone > 0.20


def test_aggregator_supports_custom_article_calibrator_and_from_dict() -> None:
    class _FakeCalibrator:
        def predict(self, x: list[list[float]]) -> list[float]:
            assert len(x) == 1 and len(x[0]) == 2
            return [0.8765]

    params = AggregationParams.from_dict({"tau": 0.25, "iota": 0.10})
    assert params.tau == 0.25
    assert params.iota == 0.10

    preds = [
        _make_pred(0, is_title=True, p_pos=0.85, p_neu=0.10, p_neg=0.05),
        _make_pred(1, p_pos=0.80, p_neu=0.10, p_neg=0.10),
    ]
    summary = aggregate_article(preds, params=params, article_calibrator=_FakeCalibrator())
    assert summary.label == "positive"
    assert summary.confidence == 0.8765


def test_lexical_enforces_min_three_sentences_threshold_and_surface_grouping() -> None:
    labeled: list[tuple[str, SentimentLabel]] = [
        ("Bantuan pangan berhasil disalurkan cepat.", "positive"),
        ("Stok beras di gudang aman.", "positive"),
        # Only 2 positive (< 3) -> sufficient_sentences.positive MUST be False
        ("Pedagang mengeluh harga beras naik drastis di pasar.", "negative"),
        ("Keluhan warga soal harga beras naik terus bermunculan.", "negative"),
        ("Pedagang mengeluh pasokan beras terhambat hujan deras.", "negative"),
        ("Dinas mencatat jadwal rapat koordinasi.", "neutral"),
    ]
    lex = compute_lexical_analysis(labeled)
    assert lex.min_sentences_threshold == 3
    assert lex.sufficient_sentences.positive is False
    assert lex.sufficient_sentences.negative is True
    assert lex.top_words.positive == []
    assert lex.ngrams.bigram.positive == []
    assert lex.ngrams.trigram.positive == []
    assert lex.wordcloud.positive == []

    # Stem group `keluh`: mengeluh (2) + keluhan (1) -> surface 'mengeluh' count=3
    neg_word_map = {item.word: item.count for item in lex.top_words.negative}
    assert neg_word_map.get("mengeluh") == 3
    assert len(lex.top_words.negative) <= 15
    assert len(lex.ngrams.bigram.negative) > 0
    assert len(lex.ngrams.trigram.negative) > 0
    assert len(lex.wordcloud.negative) == len(lex.top_words.negative)


def test_truncate_snippet_respects_240_char_word_boundary() -> None:
    short = "Kalimat pendek biasa."
    assert truncate_snippet(short) == short

    long_text = " ".join(["pemerintah"] * 40)  # > 400 chars
    truncated = truncate_snippet(long_text)
    assert len(truncated) <= 243
    assert truncated.endswith("...")
    assert not truncated[:-3].endswith(" ")


def test_analyze_article_pipeline_end_to_end_produces_valid_k1_to_k8() -> None:
    predictor = DummySentimentPredictor()
    title = "Harga Beras Naik di Pasar Tradisional, Operasi Pasar Mulai Redam Gejolak"
    body = (
        "Pedagang mengeluh karena harga beras kembali naik sejak awal pekan. "
        "Lonjakan biaya logistik membuat omzet usaha menurun dan warga mengeluh. "
        "Distribusi pasokan sempat rusak akibat banjir di jalur utama pengiriman.\n"
        "Baca juga: Daftar Lokasi Operasi Pasar Murah Pekan Ini\n"
        "Pemerintah menggelar operasi pasar dan bantuan pangan berhasil membantu warga. "
        "Stok beras dipastikan aman sehingga pasokan ke pasar berangsur stabil. "
        "Program stabilisasi tersebut berhasil memulihkan transaksi dan meraih apresiasi. "
        "Dinas perdagangan mencatat pemantauan harga dilakukan rutin setiap pagi."
    )

    response = analyze_article(
        title=title,
        content=body,
        predictor=predictor,
        input_type="url",
        url="https://news.detik.com/berita/d-123/contoh",
        portal="detik.com",
    )

    assert response.id.startswith("anl_")
    assert response.schema_version == "1.0"
    assert response.model_version == "dummy-keyword-v0.1"
    assert response.article.stats.sentence_count == len(response.sentences)
    assert response.article.stats.reading_time_minutes >= 1
    assert 0.0 <= response.article.stats.sentiment_density <= 1.0
    assert len(response.sentiment_flow) == len(response.sentences)
    assert response.sentences[0].is_title is True
    assert all(len(s.text_snippet) <= 243 for s in response.sentences)
    assert all("Baca juga" not in s.text_snippet for s in response.sentences)
    assert len(response.representative_sentences.positive) <= 3
    assert len(response.representative_sentences.negative) <= 3
    assert response.lexical.sufficient_sentences.positive is True
    assert response.lexical.sufficient_sentences.negative is True

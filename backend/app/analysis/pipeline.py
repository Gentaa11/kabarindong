"""HTTP-independent article sentiment analysis pipeline orchestrating K1-K8 (TRD §8, T12)."""

from __future__ import annotations

import math
import re
import time
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Literal

from app.analysis.aggregator import (
    AggregationParams,
    ArticleCalibratorProtocol,
    aggregate_article,
)
from app.analysis.lexical import MIN_SENTENCES_THRESHOLD, compute_lexical_analysis
from app.ml.predictor import SentencePrediction, SentimentPredictor
from app.nlp.segmenter import clean_news_boilerplate, segment_article
from app.schemas.analysis import (
    AnalysisResponse,
    ArticleMetadata,
    ArticleStats,
    ClassCounts,
    ClassPercentages,
    DistributionSummary,
    ExplainabilitySummary,
    RepresentativeSentence,
    RepresentativeSentences,
    SentenceResult,
    SentimentFlowPoint,
    TermContributionSchema,
)

MAX_SNIPPET_CHARS = 240
WORDS_PER_MINUTE = 200
SCHEMA_VERSION = "1.0"


def generate_analysis_id() -> str:
    """Generate a prefixed unique analysis identifier (`anl_...`)."""
    return f"anl_{uuid.uuid4().hex[:16].upper()}"


def truncate_snippet(text: str, max_chars: int = MAX_SNIPPET_CHARS) -> str:
    """Truncate a sentence at word boundary to <= 240 chars (+ '...' -> max 243 chars)."""
    clean = re.sub(r"\s+", " ", (text or "").strip())
    if len(clean) <= max_chars:
        return clean

    cut = clean[:max_chars]
    last_space = cut.rfind(" ")
    if last_space >= max_chars // 2:
        cut = cut[:last_space]
    cut = cut.rstrip(" ,;:-")
    return f"{cut}..."


def compute_distribution(predictions: Sequence[SentencePrediction]) -> DistributionSummary:
    """Compute K2 sentence counts and percentages per polarity class."""
    pos_count = sum(1 for p in predictions if p.label == "positive")
    neu_count = sum(1 for p in predictions if p.label == "neutral")
    neg_count = sum(1 for p in predictions if p.label == "negative")
    total = len(predictions)

    if total == 0:
        return DistributionSummary(
            counts=ClassCounts(positive=0, neutral=0, negative=0),
            percentages=ClassPercentages(positive=0.0, neutral=0.0, negative=0.0),
        )

    pos_pct = round((pos_count / total) * 100.0, 1)
    neg_pct = round((neg_count / total) * 100.0, 1)
    neu_pct = round(max(0.0, min(100.0, 100.0 - pos_pct - neg_pct)), 1)

    return DistributionSummary(
        counts=ClassCounts(positive=pos_count, neutral=neu_count, negative=neg_count),
        percentages=ClassPercentages(positive=pos_pct, neutral=neu_pct, negative=neg_pct),
    )


def select_representative_sentences(
    raw_sentences: Sequence[str],
    predictions: Sequence[SentencePrediction],
    *,
    max_per_class: int = 3,
) -> RepresentativeSentences:
    """Pick up to 3 highest-margin representative sentences for positive and negative classes."""
    pos_candidates = [
        (pred, raw_sentences[i])
        for i, pred in enumerate(predictions)
        if pred.label == "positive"
    ]
    neg_candidates = [
        (pred, raw_sentences[i])
        for i, pred in enumerate(predictions)
        if pred.label == "negative"
    ]

    pos_candidates.sort(
        key=lambda item: (
            item[0].margins.get("positive", 0.0),
            item[0].confidence,
            -item[0].index,
        ),
        reverse=True,
    )
    neg_candidates.sort(
        key=lambda item: (
            item[0].margins.get("negative", 0.0),
            item[0].confidence,
            -item[0].index,
        ),
        reverse=True,
    )

    pos_reps = [
        RepresentativeSentence(
            index=pred.index,
            text_snippet=truncate_snippet(raw_text),
            margin=round(float(pred.margins.get("positive", 0.0)), 4),
        )
        for pred, raw_text in pos_candidates[:max_per_class]
    ]
    neg_reps = [
        RepresentativeSentence(
            index=pred.index,
            text_snippet=truncate_snippet(raw_text),
            margin=round(float(pred.margins.get("negative", 0.0)), 4),
        )
        for pred, raw_text in neg_candidates[:max_per_class]
    ]
    return RepresentativeSentences(positive=pos_reps, negative=neg_reps)


def analyze_article(
    *,
    title: str,
    content: str,
    predictor: SentimentPredictor,
    input_type: Literal["url", "text"],
    url: str | None = None,
    portal: str | None = None,
    published_at: datetime | None = None,
    analysis_id: str | None = None,
    cached: bool = False,
    params: AggregationParams | None = None,
    article_calibrator: ArticleCalibratorProtocol | None = None,
    min_lexical_sentences: int = MIN_SENTENCES_THRESHOLD,
) -> AnalysisResponse:
    """Run full K1-K8 analysis pipeline decoupled from FastAPI HTTP routing."""
    t0 = time.perf_counter()

    clean_title = re.sub(r"\s+", " ", (title or "").strip())
    clean_body = clean_news_boilerplate(content)

    segmented = segment_article(clean_title, clean_body)
    raw_texts = [seg.text for seg in segmented]
    has_title = bool(segmented and segmented[0].is_title)

    predictions, explainability = predictor.predict_sentences(raw_texts, has_title=has_title)

    # K1: Article sentiment summary (Net Tone AG-3)
    effective_params = params if params is not None else predictor.aggregation_params
    effective_calibrator = (
        article_calibrator
        if article_calibrator is not None
        else predictor.article_confidence_calibrator
    )
    sentiment = aggregate_article(
        predictions,
        params=effective_params,
        article_calibrator=effective_calibrator,
    )

    # K2: Sentence distribution
    distribution = compute_distribution(predictions)

    # K3: Sentiment flow across sentence sequence
    sentiment_flow = [
        SentimentFlowPoint(
            index=pred.index,
            is_title=pred.is_title,
            label=pred.label,
            score=pred.score,
        )
        for pred in predictions
    ]

    # K5: Explainability
    explainability_schema = ExplainabilitySummary(
        method=explainability.method,
        top_positive_features=[
            TermContributionSchema(term=f.term, contribution=f.contribution)
            for f in explainability.top_positive_features
        ],
        top_negative_features=[
            TermContributionSchema(term=f.term, contribution=f.contribution)
            for f in explainability.top_negative_features
        ],
    )

    # K6: Top representative sentences
    representative = select_representative_sentences(raw_texts, predictions)

    # K4: Private per-sentence snippets (<= 240 chars + '...')
    sentence_results = [
        SentenceResult(
            index=pred.index,
            is_title=pred.is_title,
            text_snippet=truncate_snippet(raw_texts[i]),
            label=pred.label,
            confidence=pred.confidence,
            score=pred.score,
            top_terms=[
                TermContributionSchema(term=t.term, contribution=t.contribution)
                for t in pred.top_terms
            ],
        )
        for i, pred in enumerate(predictions)
    ]

    # K7: Lexical analysis per class (>= 3 sentences threshold)
    lexical = compute_lexical_analysis(
        [(raw_texts[i], pred.label) for i, pred in enumerate(predictions)],
        min_sentences=min_lexical_sentences,
    )

    # K8: Readability & sentiment density statistics
    word_count = len(f"{clean_title} {clean_body}".split())
    sentence_count = len(predictions)
    reading_time_minutes = max(1, math.ceil(word_count / WORDS_PER_MINUTE))
    sentiment_density = (
        round((distribution.counts.positive + distribution.counts.negative) / sentence_count, 4)
        if sentence_count > 0
        else 0.0
    )

    elapsed_ms = max(0, int((time.perf_counter() - t0) * 1000))

    return AnalysisResponse(
        id=analysis_id or generate_analysis_id(),
        schema_version=SCHEMA_VERSION,
        model_version=predictor.model_version,
        cached=cached,
        article=ArticleMetadata(
            url=url,
            portal=portal,
            title=clean_title,
            published_at=published_at,
            input_type=input_type,
            stats=ArticleStats(
                word_count=word_count,
                sentence_count=sentence_count,
                reading_time_minutes=reading_time_minutes,
                sentiment_density=sentiment_density,
            ),
        ),
        sentiment=sentiment,
        distribution=distribution,
        sentiment_flow=sentiment_flow,
        explainability=explainability_schema,
        representative_sentences=representative,
        sentences=sentence_results,
        lexical=lexical,
        processing_time_ms=elapsed_ms,
        created_at=datetime.now(UTC),
    )

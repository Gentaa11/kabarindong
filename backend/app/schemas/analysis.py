"""Pydantic v2 request and response schemas for `/v1/analyses*` K1-K8 (TRD §5.3, T06)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import SentimentLabel


class UrlAnalysisRequest(BaseModel):
    """Request payload for `POST /v1/analyses`."""

    url: str = Field(..., min_length=4, max_length=2048)


class TextAnalysisRequest(BaseModel):
    """Request payload for `POST /v1/analyses/text` (exact 100-10,000 word check in service)."""

    title: str = Field(..., min_length=5, max_length=500)
    content: str = Field(..., min_length=100, max_length=120_000)
    portal: str | None = Field(default=None, max_length=120)
    source_url: str | None = Field(default=None, max_length=2048)


class ArticleStats(BaseModel):
    """Article readability and sentiment density metrics (K8)."""

    word_count: int = Field(..., ge=0)
    sentence_count: int = Field(..., ge=0)
    reading_time_minutes: int = Field(..., ge=1)
    sentiment_density: float = Field(..., ge=0.0, le=1.0)


class ArticleMetadata(BaseModel):
    """Source article metadata embedded in AnalysisResponse."""

    url: str | None = None
    portal: str | None = None
    title: str
    published_at: datetime | None = None
    input_type: Literal["url", "text"]
    stats: ArticleStats


class SentimentProbabilities(BaseModel):
    """Calibrated 3-class sentiment probabilities."""

    positive: float = Field(..., ge=0.0, le=1.0)
    neutral: float = Field(..., ge=0.0, le=1.0)
    negative: float = Field(..., ge=0.0, le=1.0)


class SentimentSummary(BaseModel):
    """Article-level sentiment summary computed by Net Tone AG-3 (K1)."""

    label: SentimentLabel
    confidence: float = Field(..., ge=0.0, le=1.0)
    net_tone: float = Field(..., ge=-1.0, le=1.0)
    intensity: float = Field(..., ge=0.0, le=1.0)
    mixed: bool
    low_confidence: bool
    probabilities: SentimentProbabilities


class ClassCounts(BaseModel):
    """Sentence counts per sentiment class."""

    positive: int = Field(..., ge=0)
    neutral: int = Field(..., ge=0)
    negative: int = Field(..., ge=0)


class ClassPercentages(BaseModel):
    """Sentence percentages per sentiment class."""

    positive: float = Field(..., ge=0.0, le=100.0)
    neutral: float = Field(..., ge=0.0, le=100.0)
    negative: float = Field(..., ge=0.0, le=100.0)


class DistributionSummary(BaseModel):
    """Sentence distribution breakdown for donut chart (K2)."""

    counts: ClassCounts
    percentages: ClassPercentages


class SentimentFlowPoint(BaseModel):
    """Single point on the article sentiment progression line chart (K3)."""

    index: int = Field(..., ge=0)
    is_title: bool
    label: SentimentLabel
    score: float = Field(..., ge=-1.0, le=1.0)


class TermContributionSchema(BaseModel):
    """Feature term and linear SVM contribution score (K5)."""

    term: str
    contribution: float


class ExplainabilitySummary(BaseModel):
    """Article-level top positive and negative trigger features (K5)."""

    method: str
    top_positive_features: list[TermContributionSchema]
    top_negative_features: list[TermContributionSchema]


class RepresentativeSentence(BaseModel):
    """High-margin representative sentence quote (K6)."""

    index: int = Field(..., ge=0)
    text_snippet: str = Field(..., max_length=243)
    margin: float


class RepresentativeSentences(BaseModel):
    """Representative positive and negative sentence lists (K6)."""

    positive: list[RepresentativeSentence]
    negative: list[RepresentativeSentence]


class SentenceResult(BaseModel):
    """Per-sentence prediction and private snippet <= 240 chars + ellipsis (K4)."""

    index: int = Field(..., ge=0)
    is_title: bool
    text_snippet: str = Field(..., max_length=243)
    label: SentimentLabel
    confidence: float = Field(..., ge=0.0, le=1.0)
    score: float = Field(..., ge=-1.0, le=1.0)
    top_terms: list[TermContributionSchema]


class WordCountItem(BaseModel):
    """Unigram frequency item for K7."""

    word: str
    count: int = Field(..., ge=1)


class PhraseCountItem(BaseModel):
    """Bigram or trigram frequency item for K7."""

    phrase: str
    count: int = Field(..., ge=1)


class WordcloudItem(BaseModel):
    """Wordcloud datum (`text`, `value`) for K7."""

    text: str
    value: int = Field(..., ge=1)


class PolarityWordCounts(BaseModel):
    """Top unigram lists separated by sentiment polarity."""

    positive: list[WordCountItem]
    negative: list[WordCountItem]


class PolarityPhraseCounts(BaseModel):
    """Top n-gram phrase lists separated by sentiment polarity."""

    positive: list[PhraseCountItem]
    negative: list[PhraseCountItem]


class NgramGroups(BaseModel):
    """Bigram and trigram frequency groups."""

    bigram: PolarityPhraseCounts
    trigram: PolarityPhraseCounts


class PolarityWordclouds(BaseModel):
    """Wordcloud data separated by sentiment polarity."""

    positive: list[WordcloudItem]
    negative: list[WordcloudItem]


class SufficientSentences(BaseModel):
    """Flags indicating whether each polarity class meets the >= 3 sentence threshold."""

    positive: bool
    negative: bool


class LexicalAnalysis(BaseModel):
    """Per-class lexical analysis: Top 15 words, bigrams, trigrams, and wordcloud (K7)."""

    min_sentences_threshold: int = 3
    sufficient_sentences: SufficientSentences
    top_words: PolarityWordCounts
    ngrams: NgramGroups
    wordcloud: PolarityWordclouds


class AnalysisResponse(BaseModel):
    """Complete K1-K8 response contract for `/v1/analyses`, `/v1/analyses/text`, and `/{id}`."""

    id: str
    schema_version: str = "1.0"
    model_version: str
    cached: bool = False
    article: ArticleMetadata
    sentiment: SentimentSummary
    distribution: DistributionSummary
    sentiment_flow: list[SentimentFlowPoint]
    explainability: ExplainabilitySummary
    representative_sentences: RepresentativeSentences
    sentences: list[SentenceResult]
    lexical: LexicalAnalysis
    processing_time_ms: int = Field(..., ge=0)
    created_at: datetime


class AnalysisHistoryItem(BaseModel):
    """Compact item returned in `GET /v1/analyses` paginated history."""

    id: str
    input_type: Literal["url", "text"]
    portal: str | None = None
    title: str
    label: SentimentLabel
    confidence: float = Field(..., ge=0.0, le=1.0)
    mixed: bool
    low_confidence: bool
    created_at: datetime


class PaginatedHistoryResponse(BaseModel):
    """Paginated response wrapper for `GET /v1/analyses`."""

    items: list[AnalysisHistoryItem]
    page: int = Field(..., ge=1)
    page_size: int = Field(..., ge=1)
    total_items: int = Field(..., ge=0)
    total_pages: int = Field(..., ge=0)

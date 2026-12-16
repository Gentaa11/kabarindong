"""Per-class K7 lexical analysis using Counter + heapq.nlargest (O(V log k)) (TRD §8.3C, T12)."""

from __future__ import annotations

import heapq
from collections import Counter, defaultdict
from collections.abc import Sequence

from app.nlp.preprocess import preprocess_for_viz
from app.schemas.analysis import (
    LexicalAnalysis,
    NgramGroups,
    PhraseCountItem,
    PolarityPhraseCounts,
    PolarityWordclouds,
    PolarityWordCounts,
    SufficientSentences,
    WordcloudItem,
    WordCountItem,
)
from app.schemas.common import SentimentLabel

MIN_SENTENCES_THRESHOLD = 3
TOP_K = 15


def _top_k_items(counter: Counter[str], k: int) -> list[tuple[str, int]]:
    """Extract top-k items in O(V log k) via min-heap, then deterministically sort the k results."""
    if not counter or k <= 0:
        return []
    largest = heapq.nlargest(k, counter.items(), key=lambda kv: kv[1])
    largest.sort(key=lambda kv: (-kv[1], kv[0]))
    return largest


def _extract_class_lexical(
    sentences: Sequence[str],
    *,
    top_k: int,
) -> tuple[list[WordCountItem], list[PhraseCountItem], list[PhraseCountItem], list[WordcloudItem]]:
    """Compute stem-grouped unigrams (displaying most frequent surface form), bigrams & trigrams."""
    stem_totals: Counter[str] = Counter()
    stem_surfaces: dict[str, Counter[str]] = defaultdict(Counter)
    bigram_counter: Counter[str] = Counter()
    trigram_counter: Counter[str] = Counter()

    for sent in sentences:
        viz_tokens = preprocess_for_viz(sent)
        if not viz_tokens:
            continue

        surfaces: list[str] = []
        for tok in viz_tokens:
            stem_totals[tok.stem] += 1
            stem_surfaces[tok.stem][tok.surface] += 1
            surfaces.append(tok.surface)

        # Build bigrams & trigrams strictly within each sentence boundary
        n_tok = len(surfaces)
        for i in range(n_tok - 1):
            bigram_counter[f"{surfaces[i]} {surfaces[i + 1]}"] += 1
        for i in range(n_tok - 2):
            trigram_counter[f"{surfaces[i]} {surfaces[i + 1]} {surfaces[i + 2]}"] += 1

    # Collapse stem groups onto the most frequent surface form observed in this article
    unigram_surface_counts: Counter[str] = Counter()
    for stem, total in stem_totals.items():
        surface_counts = stem_surfaces[stem]
        best_surface = min(surface_counts.items(), key=lambda kv: (-kv[1], kv[0]))[0]
        unigram_surface_counts[best_surface] += total

    top_uni = _top_k_items(unigram_surface_counts, top_k)
    top_bi = _top_k_items(bigram_counter, top_k)
    top_tri = _top_k_items(trigram_counter, top_k)

    top_words = [WordCountItem(word=w, count=c) for w, c in top_uni]
    bigrams = [PhraseCountItem(phrase=p, count=c) for p, c in top_bi]
    trigrams = [PhraseCountItem(phrase=p, count=c) for p, c in top_tri]
    wordcloud = [WordcloudItem(text=w, value=c) for w, c in top_uni]
    return top_words, bigrams, trigrams, wordcloud


def compute_lexical_analysis(
    labeled_sentences: Sequence[tuple[str, SentimentLabel]],
    *,
    min_sentences: int = MIN_SENTENCES_THRESHOLD,
    top_k: int = TOP_K,
) -> LexicalAnalysis:
    """Compute K7 lexical metrics per polarity class enforcing the >= 3 sentence threshold."""
    pos_sentences = [text for text, label in labeled_sentences if label == "positive"]
    neg_sentences = [text for text, label in labeled_sentences if label == "negative"]

    pos_ok = len(pos_sentences) >= min_sentences
    neg_ok = len(neg_sentences) >= min_sentences

    if pos_ok:
        pos_words, pos_bi, pos_tri, pos_wc = _extract_class_lexical(pos_sentences, top_k=top_k)
    else:
        pos_words, pos_bi, pos_tri, pos_wc = [], [], [], []

    if neg_ok:
        neg_words, neg_bi, neg_tri, neg_wc = _extract_class_lexical(neg_sentences, top_k=top_k)
    else:
        neg_words, neg_bi, neg_tri, neg_wc = [], [], [], []

    return LexicalAnalysis(
        min_sentences_threshold=min_sentences,
        sufficient_sentences=SufficientSentences(positive=pos_ok, negative=neg_ok),
        top_words=PolarityWordCounts(positive=pos_words, negative=neg_words),
        ngrams=NgramGroups(
            bigram=PolarityPhraseCounts(positive=pos_bi, negative=neg_bi),
            trigram=PolarityPhraseCounts(positive=pos_tri, negative=neg_tri),
        ),
        wordcloud=PolarityWordclouds(positive=pos_wc, negative=neg_wc),
    )

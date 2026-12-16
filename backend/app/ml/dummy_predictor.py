"""Deterministic keyword-based dummy predictor for parallel Stage 0 development (T05)."""

from __future__ import annotations

import math
import re
from collections import defaultdict

from app.ml.predictor import (
    ArticleExplainability,
    SentencePrediction,
    SentimentLabel,
    SentimentPredictor,
    TermContribution,
)

POSITIVE_KEYWORDS: dict[str, float] = {
    "berhasil": 0.45,
    "aman": 0.35,
    "turun": 0.30,
    "juara": 0.50,
    "bantuan": 0.40,
    "menang": 0.45,
    "prestasi": 0.42,
    "pulih": 0.38,
    "diresmikan": 0.32,
    "disalurkan": 0.35,
    "tumbuh": 0.36,
    "stabil": 0.30,
    "rampung": 0.36,
    "ditangkap": 0.34,
    "apresiasi": 0.35,
    "medali": 0.40,
}

NEGATIVE_KEYWORDS: dict[str, float] = {
    "naik": 0.35,
    "banjir": 0.48,
    "korupsi": 0.52,
    "keluh": 0.40,
    "mengeluh": 0.42,
    "anjlok": 0.48,
    "tewas": 0.55,
    "meninggal": 0.50,
    "suap": 0.50,
    "tersangka": 0.44,
    "gagal": 0.45,
    "kalah": 0.40,
    "gempa": 0.45,
    "longsor": 0.45,
    "kebakaran": 0.46,
    "kecelakaan": 0.46,
    "kritik": 0.36,
    "dikritik": 0.38,
    "rugi": 0.40,
    "phk": 0.46,
    "rusak": 0.38,
}

NEGATIONS: frozenset[str] = frozenset({"tidak", "tak", "bukan", "belum", "tanpa"})
TOKEN_RE = re.compile(r"[a-zA-Z0-9]+")


def _softmax3(neg: float, neu: float, pos: float) -> dict[SentimentLabel, float]:
    """Compute exact 3-class softmax probabilities guaranteed to sum to 1.0."""
    m = max(neg, neu, pos)
    e_neg = math.exp(neg - m)
    e_neu = math.exp(neu - m)
    e_pos = math.exp(pos - m)
    total = e_neg + e_neu + e_pos
    p_neg = round(e_neg / total, 6)
    p_pos = round(e_pos / total, 6)
    p_neu = round(max(0.0, 1.0 - p_neg - p_pos), 6)
    return {"negative": p_neg, "neutral": p_neu, "positive": p_pos}


class DummySentimentPredictor(SentimentPredictor):
    """Lightweight deterministic predictor usable before real SVM artifact is trained on Day 8."""

    @property
    def model_version(self) -> str:
        return "dummy-keyword-v0.1"

    @property
    def model_backend(self) -> str:
        return "dummy"

    def predict_sentences(
        self,
        sentences: list[str],
        *,
        has_title: bool = True,
    ) -> tuple[list[SentencePrediction], ArticleExplainability]:
        if not sentences:
            empty_exp = ArticleExplainability(
                method="dummy_keyword",
                top_positive_features=[],
                top_negative_features=[],
            )
            return [], empty_exp

        predictions: list[SentencePrediction] = []
        agg_pos: dict[str, float] = defaultdict(float)
        agg_neg: dict[str, float] = defaultdict(float)

        for idx, raw_sentence in enumerate(sentences):
            tokens = TOKEN_RE.findall((raw_sentence or "").lower())
            pos_strength = 0.0
            neg_strength = 0.0
            sent_pos_terms: dict[str, float] = defaultdict(float)
            sent_neg_terms: dict[str, float] = defaultdict(float)

            negate_window = 0
            for tok in tokens:
                if tok in NEGATIONS:
                    negate_window = 2
                    continue

                if tok in POSITIVE_KEYWORDS:
                    w = POSITIVE_KEYWORDS[tok]
                    if negate_window > 0:
                        term = f"tidak {tok}"
                        neg_strength += w * 0.9
                        sent_neg_terms[term] += w * 0.9
                        agg_neg[term] += w * 0.9
                        negate_window = 0
                    else:
                        pos_strength += w
                        sent_pos_terms[tok] += w
                        agg_pos[tok] += w
                elif tok in NEGATIVE_KEYWORDS:
                    w = NEGATIVE_KEYWORDS[tok]
                    if negate_window > 0:
                        term = f"tidak {tok}"
                        pos_strength += w * 0.75
                        sent_pos_terms[term] += w * 0.75
                        agg_pos[term] += w * 0.75
                        negate_window = 0
                    else:
                        neg_strength += w
                        sent_neg_terms[tok] += w
                        agg_neg[tok] += w
                elif negate_window > 0:
                    negate_window -= 1

            # Build deterministic class margins (analogous to LinearSVC decision_function)
            if pos_strength == 0.0 and neg_strength == 0.0:
                m_neg, m_neu, m_pos = -1.10, 1.35, -1.10
            else:
                m_pos = round(1.8 * pos_strength - 0.9 * neg_strength, 4)
                m_neg = round(1.8 * neg_strength - 0.9 * pos_strength, 4)
                m_neu = round(0.45 - 0.55 * abs(pos_strength - neg_strength), 4)

            margins: dict[SentimentLabel, float] = {
                "negative": m_neg,
                "neutral": m_neu,
                "positive": m_pos,
            }
            probs = _softmax3(m_neg, m_neu, m_pos)
            label: SentimentLabel = max(probs, key=lambda c: probs[c])
            confidence = round(probs[label], 6)
            score = round(max(-1.0, min(1.0, probs["positive"] - probs["negative"])), 6)

            if label == "positive":
                term_source = sent_pos_terms
            elif label == "negative":
                term_source = sent_neg_terms
            else:
                term_source = {**sent_pos_terms, **sent_neg_terms}

            top_terms = [
                TermContribution(term=t, contribution=round(val, 4))
                for t, val in sorted(term_source.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
            ]

            predictions.append(
                SentencePrediction(
                    index=idx,
                    is_title=bool(has_title and idx == 0),
                    label=label,
                    probabilities=probs,
                    confidence=confidence,
                    score=score,
                    margins=margins,
                    top_terms=top_terms,
                )
            )

        top_pos_features = [
            TermContribution(term=t, contribution=round(val, 4))
            for t, val in sorted(agg_pos.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
        ]
        top_neg_features = [
            TermContribution(term=t, contribution=round(val, 4))
            for t, val in sorted(agg_neg.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
        ]

        explainability = ArticleExplainability(
            method="dummy_keyword",
            top_positive_features=top_pos_features,
            top_negative_features=top_neg_features,
        )
        return predictions, explainability

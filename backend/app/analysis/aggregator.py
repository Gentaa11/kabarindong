"""Article-level sentiment aggregation using Net Tone AG-3 (TRD §8.3, T12)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol

from app.ml.predictor import SentencePrediction
from app.schemas.analysis import SentimentProbabilities, SentimentSummary
from app.schemas.common import SentimentLabel


class ArticleCalibratorProtocol(Protocol):
    """Optional isotonic/platt article-level calibrator stored inside model.joblib."""

    def predict(self, x: list[list[float]]) -> Sequence[float]: ...


@dataclass(frozen=True)
class AggregationParams:
    """Tunable AG-3 Net Tone aggregation parameters (defaults from TRD §8.3 & §8.4)."""

    w_title: float = 2.0
    w_lead: float = 1.5
    w_body: float = 1.0
    tau: float = 0.20
    iota: float = 0.15
    low_conf_margin: float = 0.05
    low_conf_max_prob: float = 0.60
    mixed_threshold: float = 0.30
    epsilon: float = 1e-9

    @classmethod
    def from_dict(cls, data: Mapping[str, float]) -> AggregationParams:
        """Instantiate AggregationParams from metadata/model.joblib dict."""
        defaults = cls()
        return cls(
            w_title=float(data.get("w_title", defaults.w_title)),
            w_lead=float(data.get("w_lead", defaults.w_lead)),
            w_body=float(data.get("w_body", defaults.w_body)),
            tau=float(data.get("tau", defaults.tau)),
            iota=float(data.get("iota", defaults.iota)),
            low_conf_margin=float(data.get("low_conf_margin", defaults.low_conf_margin)),
            low_conf_max_prob=float(data.get("low_conf_max_prob", defaults.low_conf_max_prob)),
            mixed_threshold=float(data.get("mixed_threshold", defaults.mixed_threshold)),
            epsilon=float(data.get("epsilon", defaults.epsilon)),
        )


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _position_weight(
    pred: SentencePrediction, non_title_offset: int, p: AggregationParams
) -> float:
    if pred.is_title:
        return p.w_title
    if non_title_offset < 3:
        return p.w_lead
    return p.w_body


def _normalize_probabilities(
    raw_pos: float, raw_neu: float, raw_neg: float
) -> SentimentProbabilities:
    total = raw_pos + raw_neu + raw_neg
    if total <= 0.0:
        return SentimentProbabilities(positive=0.0, neutral=1.0, negative=0.0)
    p_pos = round(_clamp(raw_pos / total, 0.0, 1.0), 6)
    p_neg = round(_clamp(raw_neg / total, 0.0, 1.0), 6)
    p_neu = round(_clamp(1.0 - p_pos - p_neg, 0.0, 1.0), 6)
    return SentimentProbabilities(positive=p_pos, neutral=p_neu, negative=p_neg)


def aggregate_article(
    predictions: Sequence[SentencePrediction],
    *,
    params: AggregationParams | None = None,
    article_calibrator: ArticleCalibratorProtocol | None = None,
) -> SentimentSummary:
    """Aggregate sentence predictions into article SentimentSummary using Net Tone AG-3."""
    p = params or AggregationParams()

    if not predictions:
        return SentimentSummary(
            label="neutral",
            confidence=0.5,
            net_tone=0.0,
            intensity=0.0,
            mixed=False,
            low_confidence=True,
            probabilities=SentimentProbabilities(positive=0.0, neutral=1.0, negative=0.0),
        )

    w_total = 0.0
    v_total = 0.0
    v_pos_total = 0.0
    v_neg_total = 0.0
    weighted_score_sum = 0.0

    prob_pos_sum = 0.0
    prob_neu_sum = 0.0
    prob_neg_sum = 0.0
    max_prob_sum = 0.0

    non_title_seen = 0
    for pred in predictions:
        w_i = _position_weight(pred, non_title_seen, p)
        if not pred.is_title:
            non_title_seen += 1

        p_pos = float(pred.probabilities.get("positive", 0.0))
        p_neu = float(pred.probabilities.get("neutral", 0.0))
        p_neg = float(pred.probabilities.get("negative", 0.0))

        s_i = _clamp(p_pos - p_neg, -1.0, 1.0)
        o_i = _clamp(1.0 - p_neu, 0.0, 1.0)
        v_i = w_i * o_i

        w_total += w_i
        v_total += v_i
        weighted_score_sum += v_i * s_i

        if pred.label == "positive":
            v_pos_total += v_i
        elif pred.label == "negative":
            v_neg_total += v_i

        prob_pos_sum += w_i * p_pos
        prob_neu_sum += w_i * p_neu
        prob_neg_sum += w_i * p_neg
        max_prob_sum += max(p_pos, p_neu, p_neg)

    avg_probs = _normalize_probabilities(
        prob_pos_sum / w_total if w_total > p.epsilon else 0.0,
        prob_neu_sum / w_total if w_total > p.epsilon else 1.0,
        prob_neg_sum / w_total if w_total > p.epsilon else 0.0,
    )

    # Guard against division by zero when all sentences are purely neutral (TRD §8.3)
    if w_total <= p.epsilon or v_total <= p.epsilon:
        net_tone = 0.0
        intensity = 0.0
        label: SentimentLabel = "neutral"
        mixed = False
    else:
        net_tone = round(_clamp(weighted_score_sum / v_total, -1.0, 1.0), 6)
        intensity = round(_clamp(v_total / w_total, 0.0, 1.0), 6)

        if intensity < p.iota:
            label = "neutral"
        elif net_tone >= p.tau:
            label = "positive"
        elif net_tone <= -p.tau:
            label = "negative"
        else:
            label = "neutral"

        mixed = (
            (v_pos_total / v_total) >= p.mixed_threshold
            and (v_neg_total / v_total) >= p.mixed_threshold
        )

    avg_max_prob = max_prob_sum / len(predictions)
    near_boundary = label != "neutral" and abs(abs(net_tone) - p.tau) < p.low_conf_margin
    low_confidence = bool(near_boundary or avg_max_prob < p.low_conf_max_prob)

    if article_calibrator is not None:
        raw_conf = float(article_calibrator.predict([[abs(net_tone), intensity]])[0])
        confidence = round(_clamp(raw_conf, 0.50, 0.99), 4)
    elif label in ("positive", "negative"):
        raw_conf = 0.50 + 0.50 * abs(net_tone) * min(1.0, intensity / 0.50)
        confidence = round(_clamp(raw_conf, 0.50, 0.99), 4)
    else:
        confidence = round(_clamp(avg_probs.neutral, 0.50, 0.99), 4)

    return SentimentSummary(
        label=label,
        confidence=confidence,
        net_tone=net_tone,
        intensity=intensity,
        mixed=mixed,
        low_confidence=low_confidence,
        probabilities=avg_probs,
    )

"""Indonesian language detector using lingua-py excluding Malay (TRD §7.2, T11)."""

from __future__ import annotations

from functools import lru_cache

from lingua import Language, LanguageDetector, LanguageDetectorBuilder

INDONESIAN_CONFIDENCE_THRESHOLD = 0.50
MAX_SAMPLE_CHARS = 2000


@lru_cache(maxsize=1)
def get_language_detector() -> LanguageDetector:
    """Build singleton lingua detector once (Malay excluded to prevent ID false positives)."""
    return (
        LanguageDetectorBuilder.from_languages(
            Language.INDONESIAN,
            Language.ENGLISH,
            Language.CHINESE,
            Language.JAPANESE,
            Language.ARABIC,
            Language.SPANISH,
            Language.FRENCH,
            Language.GERMAN,
        )
        .with_minimum_relative_distance(0.15)
        .build()
    )


def detect_indonesian_confidence(text: str) -> float:
    """Return Indonesian confidence in [0.0, 1.0] if Indonesian is top language, else 0.0."""
    sample = (text or "").strip()[:MAX_SAMPLE_CHARS]
    if not sample:
        return 0.0

    detector = get_language_detector()
    confidences = detector.compute_language_confidence_values(sample)
    if not confidences:
        return 0.0

    top = confidences[0]
    if top.language != Language.INDONESIAN:
        return 0.0
    return float(top.value)


def is_indonesian(text: str, *, threshold: float = INDONESIAN_CONFIDENCE_THRESHOLD) -> bool:
    """Return True when the first 2,000 characters are detected as Indonesian above threshold."""
    return detect_indonesian_confidence(text) >= threshold

"""Dual-path Indonesian NLP preprocessing for Linear SVM (Path 1) and K7 Viz (Path 2) (TRD §8.1)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Protocol

from Sastrawi.Stemmer.StemmerFactory import StemmerFactory


class _StemmerProtocol(Protocol):
    def stem(self, text: str) -> str: ...

RESOURCES_DIR = Path(__file__).resolve().parent / "resources"

# Mandatory negation words preserved across BOTH preprocessing paths (TRD §8.1)
NEGATION_WORDS: frozenset[str] = frozenset(
    {"tidak", "bukan", "belum", "jangan", "tanpa", "tak", "kurang", "tiada"}
)

_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_HANDLE_RE = re.compile(r"[@#]\w+")
_ALPHA_TOKEN_RE = re.compile(r"[a-z]+")


@dataclass(frozen=True)
class VizToken:
    """Preserves both surface form (for display) and stem (for morphological grouping in K7)."""

    surface: str
    stem: str


def _read_wordlist(path: Path) -> frozenset[str]:
    words: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        token = line.strip().lower()
        if token and not token.startswith("#"):
            words.add(token)
    return frozenset(words)


@lru_cache(maxsize=1)
def load_stopwords_id() -> frozenset[str]:
    """Load Indonesian stopwords guaranteed to exclude all negation words."""
    raw = _read_wordlist(RESOURCES_DIR / "stopwords_id.txt")
    return raw - NEGATION_WORDS


@lru_cache(maxsize=1)
def load_stopwords_news() -> frozenset[str]:
    """Load Indonesian news domain stopwords for K7 lexical visualization."""
    raw = _read_wordlist(RESOURCES_DIR / "stopwords_news.txt")
    return raw - NEGATION_WORDS


@lru_cache(maxsize=1)
def load_slang_dict() -> dict[str, str]:
    """Load Colloquial Indonesian normalization dictionary (O(1) hash lookup)."""
    data = json.loads((RESOURCES_DIR / "slang_dict.json").read_text(encoding="utf-8"))
    return {str(k).lower(): str(v).lower() for k, v in data.items()}


@lru_cache(maxsize=1)
def _get_sastrawi_stemmer() -> _StemmerProtocol:
    factory = StemmerFactory()
    stemmer: _StemmerProtocol = factory.create_stemmer()
    return stemmer


@lru_cache(maxsize=50_000)
def stem_word(word: str) -> str:
    """Stem a single Indonesian word using Sastrawi with a 50k-entry LRU cache (TRD §8.1)."""
    normalized = word.strip().lower()
    if not normalized or normalized in NEGATION_WORDS:
        return normalized
    stemmer = _get_sastrawi_stemmer()
    stemmed = stemmer.stem(normalized)
    return str(stemmed) if stemmed else normalized


def _tokenize_and_normalize(text: str) -> list[str]:
    """Lowercase, strip URLs/mentions/punctuation/digits, and expand colloquial tokens."""
    if not text:
        return []
    cleaned = _URL_RE.sub(" ", text.lower())
    cleaned = _HANDLE_RE.sub(" ", cleaned)
    raw_tokens = _ALPHA_TOKEN_RE.findall(cleaned)

    slang_map = load_slang_dict()
    normalized: list[str] = []
    for tok in raw_tokens:
        replacement = slang_map.get(tok)
        if replacement:
            normalized.extend(replacement.split())
        else:
            normalized.append(tok)
    return normalized


def preprocess_for_svm(
    text: str,
    *,
    use_stemming: bool = True,
    negation_tagging: bool = False,
) -> str:
    """Path 1 preprocessing for TF-IDF + Linear SVM while keeping negation words intact."""
    tokens = _tokenize_and_normalize(text)
    if not tokens:
        return ""

    stopwords = load_stopwords_id()
    filtered: list[str] = []
    for tok in tokens:
        if len(tok) < 2:
            continue
        if tok in NEGATION_WORDS:
            filtered.append(tok)
            continue
        if tok in stopwords:
            continue
        filtered.append(stem_word(tok) if use_stemming else tok)

    if not negation_tagging:
        return " ".join(filtered)

    # Optional negation tagging for Experiment E3: tag next 2 content tokens after negation
    tagged: list[str] = []
    neg_window = 0
    for tok in filtered:
        if tok in NEGATION_WORDS:
            tagged.append(tok)
            neg_window = 2
        elif neg_window > 0:
            tagged.append(f"neg_{tok}")
            neg_window -= 1
        else:
            tagged.append(tok)
    return " ".join(tagged)


def preprocess_for_viz(text: str) -> list[VizToken]:
    """Path 2 preprocessing for K7: strip news stopwords while keeping surface + stem."""
    tokens = _tokenize_and_normalize(text)
    if not tokens:
        return []

    stopwords = load_stopwords_id() | load_stopwords_news()
    viz_tokens: list[VizToken] = []
    for tok in tokens:
        if tok in NEGATION_WORDS:
            viz_tokens.append(VizToken(surface=tok, stem=tok))
            continue
        if len(tok) < 3:
            continue
        if tok in stopwords:
            continue
        viz_tokens.append(VizToken(surface=tok, stem=stem_word(tok)))

    return viz_tokens

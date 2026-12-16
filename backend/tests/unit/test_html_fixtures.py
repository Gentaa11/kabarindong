"""Unit tests validating the offline HTML fixtures created in T09 (Jalur 7)."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
import trafilatura

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures" / "html"

EXPECTED_FIXTURES = [
    "valid_detik.html",
    "valid_kompas.html",
    "valid_antara.html",
    "homepage_index.html",
    "video_page.html",
    "too_short.html",
    "english_news.html",
    "paywall_page.html",
    "js_shell.html",
]


def _extract_text(html: str) -> str:
    extracted = trafilatura.extract(html, include_comments=False, include_tables=False)
    return extracted or ""


@pytest.mark.parametrize("filename", EXPECTED_FIXTURES)
def test_fixture_exists_and_is_valid_utf8(filename: str) -> None:
    path = FIXTURES_DIR / filename
    assert path.is_file(), f"Missing HTML fixture: {filename}"
    content = path.read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in content
    assert "</html>" in content


@pytest.mark.parametrize(
    "filename",
    ["valid_detik.html", "valid_kompas.html", "valid_antara.html"],
)
def test_valid_indonesian_news_fixtures_extract_at_least_200_words(filename: str) -> None:
    html = (FIXTURES_DIR / filename).read_text(encoding="utf-8")
    assert '<link rel="canonical"' in html
    assert '"NewsArticle"' in html
    text = _extract_text(html)
    word_count = len(text.split())
    assert word_count >= 200, f"{filename} extracted only {word_count} words"


def test_too_short_fixture_is_under_100_words() -> None:
    html = (FIXTURES_DIR / "too_short.html").read_text(encoding="utf-8")
    text = _extract_text(html)
    word_count = len(text.split())
    assert 10 <= word_count < 100


def test_english_news_fixture_has_english_content() -> None:
    html = (FIXTURES_DIR / "english_news.html").read_text(encoding="utf-8")
    assert '<html lang="en">' in html
    text = _extract_text(html)
    assert len(text.split()) >= 180


def test_paywall_fixture_declares_is_accessible_for_free_false() -> None:
    html = (FIXTURES_DIR / "paywall_page.html").read_text(encoding="utf-8")
    match = re.search(
        r'<script type="application/ld\+json">(.*?)</script>',
        html,
        flags=re.DOTALL,
    )
    assert match is not None
    ld_json = json.loads(match.group(1))
    assert ld_json.get("isAccessibleForFree") is False


def test_js_shell_fixture_has_root_div_and_no_article_text() -> None:
    html = (FIXTURES_DIR / "js_shell.html").read_text(encoding="utf-8")
    assert '<div id="root"></div>' in html
    text = _extract_text(html)
    assert len(text.split()) < 20

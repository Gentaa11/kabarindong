"""Unit tests for T11: NLP segmenter, 3-path preprocessor, lingua-py, and Kappa/split script."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from app.nlp.preprocess import (
    NEGATION_WORDS,
    load_slang_dict,
    load_stopwords_id,
    load_stopwords_news,
    preprocess_for_svm,
    preprocess_for_viz,
    stem_word,
)
from app.nlp.segmenter import clean_news_boilerplate, segment_article, segment_sentences
from app.scraper.language import detect_indonesian_confidence, is_indonesian

REPO_ROOT = Path(__file__).resolve().parents[3]
KAPPA_SCRIPT = REPO_ROOT / "ml" / "data" / "compute_kappa_and_split.py"


def _load_kappa_module() -> object:
    spec = importlib.util.spec_from_file_location("compute_kappa_and_split", KAPPA_SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["compute_kappa_and_split"] = module
    spec.loader.exec_module(module)
    return module


def test_clean_news_boilerplate_removes_indonesian_portal_artifacts() -> None:
    raw = (
        "Harga beras medium naik di pasar tradisional (Foto: Dok. Redaksi).\n"
        "Baca juga: Daftar Lokasi Operasi Pasar Murah\n"
        "ADVERTISEMENT\n"
        "SCROLL TO CONTINUE WITH CONTENT\n"
        "Operasi pasar mulai digelar pagi ini.\n"
        "Simak breaking news dan berita pilihan kami langsung di ponselmu.\n"
        "Editor: Budi Santoso\n"
        "Halaman 2 dari 3\n"
    )
    cleaned = clean_news_boilerplate(raw)
    assert "Baca juga" not in cleaned
    assert "ADVERTISEMENT" not in cleaned
    assert "SCROLL TO CONTINUE" not in cleaned
    assert "Simak breaking news" not in cleaned
    assert "Editor:" not in cleaned
    assert "Halaman 2" not in cleaned
    assert "Foto:" not in cleaned
    assert "Harga beras medium naik di pasar tradisional" in cleaned
    assert "Operasi pasar mulai digelar pagi ini." in cleaned


def test_segmenter_protects_abbreviations_and_indonesian_numbers() -> None:
    body = (
        "Kementerian Kesehatan memperluas layanan di 1.500 puskesmas berdasarkan "
        "SK No. 142 Tahun 2026. "
        "Juru bicara dr. Budi Santoso menyebut anggaran Rp2,5 triliun telah disiapkan. "
        "Dalam rapat bersama H. Ahmad Fauzi, kompas.com melaporkan distribusi alat berjalan lancar."
    )
    sents = segment_sentences(body)
    assert len(sents) == 3
    assert "1.500 puskesmas" in sents[0]
    assert "No. 142 Tahun 2026." in sents[0]
    assert "dr. Budi Santoso" in sents[1]
    assert "Rp2,5 triliun" in sents[1]
    assert "H. Ahmad Fauzi" in sents[2]
    assert "kompas.com" in sents[2]


def test_segment_article_assigns_title_lead_and_body_roles() -> None:
    title = "Kementerian Kesehatan Perluas Layanan Pemeriksaan Dini"
    body = (
        f"{title}\n"
        "Kalimat pertama lead artikel. Kalimat kedua lead artikel. "
        "Kalimat ketiga lead artikel. Kalimat keempat masuk body. Kalimat kelima juga body."
    )
    segmented = segment_article(title, body)
    assert len(segmented) == 6
    assert segmented[0].index == 0
    assert segmented[0].is_title is True
    assert segmented[0].position == "title"
    assert [s.position for s in segmented[1:4]] == ["lead", "lead", "lead"]
    assert [s.position for s in segmented[4:]] == ["body", "body"]
    assert all(not s.is_title for s in segmented[1:])


def test_stopwords_exclude_all_negation_words() -> None:
    assert NEGATION_WORDS.isdisjoint(load_stopwords_id())
    assert NEGATION_WORDS.isdisjoint(load_stopwords_news())


def test_curated_slang_dict_preserves_formal_news_vocabulary_and_normalizes_colloquial() -> None:
    slang_dict = load_slang_dict()
    assert len(slang_dict) >= 250

    # Formal Indonesian news words & institutional acronyms MUST NOT be corrupted by slang_dict
    protected_formal_words = {
        "ri",
        "bi",
        "as",
        "uu",
        "ma",
        "mk",
        "kpk",
        "polri",
        "bmkg",
        "bumn",
        "umkm",
        "ihsg",
        "apbn",
        "presiden",
        "menteri",
        "polisi",
        "rupiah",
        "inflasi",
        "korupsi",
        "banjir",
        "gempa",
        "ekonomi",
        "pemerintah",
        "berhasil",
        "menang",
        "kalah",
        "tewas",
        "korban",
        "nampak",
        "tidak",
        "bukan",
        "belum",
    }
    assert protected_formal_words.isdisjoint(slang_dict.keys())

    # Curated colloquial terms from kamus-alay normalize cleanly
    assert slang_dict["ngobrol"] == "mengobrol"
    assert slang_dict["nyesel"] == "menyesal"
    assert slang_dict["engga"] == "tidak"
    assert slang_dict["jendral"] == "jenderal"
    assert "tidak" in preprocess_for_svm("Warga engga setuju dan nyesel lihat kebijakan ini")


def test_stopwords_news_protects_sentiment_keywords() -> None:
    sw_news = load_stopwords_news()
    assert len(sw_news) >= 150
    sentiment_words = {
        "berhasil",
        "menang",
        "juara",
        "bantuan",
        "pulih",
        "korupsi",
        "banjir",
        "tewas",
        "anjlok",
        "gagal",
        "kalah",
        "protes",
        "kritik",
    }
    assert sentiment_words.isdisjoint(sw_news)


def test_preprocess_for_svm_preserves_negation_slang_and_uses_lru_cache() -> None:
    svm_text = preprocess_for_svm("Pelayanan publik tidak baik dan belum memuaskan")
    assert "tidak baik" in svm_text
    assert "belum" in svm_text
    assert svm_text == "layan publik tidak baik belum muas"

    assert preprocess_for_svm("Warga gak setuju dgn kenaikan tarif") == (
        "warga tidak tuju naik tarif"
    )
    assert preprocess_for_svm("Pelayanan publik tidak baik", use_stemming=False) == (
        "pelayanan publik tidak baik"
    )
    assert preprocess_for_svm("") == ""

    tagged = preprocess_for_svm("Harga beras tidak turun minggu ini", negation_tagging=True)
    assert "tidak neg_turun" in tagged

    stem_word.cache_clear()
    assert stem_word("mengeluhkan") == "keluh"
    assert stem_word("mengeluhkan") == "keluh"
    assert stem_word.cache_info().hits >= 1


def test_preprocess_for_viz_strips_news_stopwords_and_groups_stems() -> None:
    tokens = preprocess_for_viz(
        "Jakarta, detikcom - Pedagang mengeluh dan keluhan warga dikeluhkan ujarnya tidak stabil."
    )
    surfaces = [t.surface for t in tokens]
    assert "jakarta" not in surfaces
    assert "detikcom" not in surfaces
    assert "ujarnya" not in surfaces
    assert "tidak" in surfaces

    keluh_surfaces = [t.surface for t in tokens if t.stem == "keluh"]
    assert set(keluh_surfaces) == {"mengeluh", "keluhan", "dikeluhkan"}


def test_language_detector_identifies_formal_indonesian_and_rejects_english() -> None:
    indonesian_news = (
        "Kementerian Kesehatan mengumumkan perluasan layanan pemeriksaan kesehatan dini "
        "di seribu lima ratus puskesmas di seluruh Indonesia untuk meningkatkan kualitas "
        "pelayanan primer bagi masyarakat daerah dan perkotaan."
    )
    english_news = (
        "Global funding for solar, wind, and battery storage infrastructure climbed to a "
        "record level during the third quarter as utilities accelerated grid modernization."
    )

    assert is_indonesian(indonesian_news) is True
    assert detect_indonesian_confidence(indonesian_news) >= 0.50
    assert is_indonesian(english_news) is False
    assert is_indonesian("") is False


def test_compute_kappa_and_split_supports_six_annotators_and_zero_leakage() -> None:
    mod = _load_kappa_module()

    # Cohen's Kappa perfect & high agreement
    labels = ["POSITIF", "NETRAL", "NEGATIF"]
    assert mod.cohen_kappa(labels, labels) == 1.0

    # Calibration with 6 named annotators (Rahar, Nelly, Windah, Tama, Rajif, Rina)
    cal_rows = [
        {
            "sentence_id": f"s_{i}",
            "label_Rahar": lbl,
            "label_Nelly": lbl,
            "label_Windah": lbl,
            "label_Tama": lbl,
            "label_Rajif": lbl,
            "label_Rina": lbl if i != 0 else "NETRAL",
        }
        for i, lbl in enumerate(["POSITIF", "NEGATIF", "NETRAL", "POSITIF", "NEGATIF", "NETRAL"])
    ]
    cal_summary = mod.evaluate_calibration(cal_rows, threshold=0.61)
    assert len(cal_summary.annotator_columns) == 6
    assert cal_summary.complete_rows == 6
    assert cal_summary.mean_pairwise_kappa >= 0.80
    assert cal_summary.fleiss_kappa >= 0.80
    assert cal_summary.passed_threshold is True
    assert cal_summary.disagreement_ids == ["s_0"]

    # Blind pairwise test sheet conflict detection
    test_rows = [
        {
            "sentence_id": "t1",
            "article_id": "a1",
            "raw_text": "Kalimat asli 1.",
            "label_1": "POSITIF",
            "label_2": "POSITIF",
            "gold_label": "",
        },
        {
            "sentence_id": "t2",
            "article_id": "a1",
            "raw_text": "Kalimat asli 2.",
            "label_1": "NEGATIF",
            "label_2": "NEGATIF",
            "gold_label": "",
        },
        {
            "sentence_id": "t3",
            "article_id": "a2",
            "raw_text": "Kalimat asli 3.",
            "label_1": "NETRAL",
            "label_2": "POSITIF",
            "gold_label": "",
        },
        {
            "sentence_id": "t4",
            "article_id": "a2",
            "raw_text": "Kalimat asli 4.",
            "label_1": "NETRAL",
            "label_2": "NETRAL",
            "gold_label": "",
        },
    ]
    pw_summary = mod.evaluate_pairwise_sheet(test_rows, threshold=0.50)
    assert pw_summary.both_labeled_rows == 4
    assert len(pw_summary.unresolved_conflicts) == 1
    assert pw_summary.unresolved_conflicts[0]["sentence_id"] == "t3"

    # Strict article_id group split preserving raw_text
    tv_rows = [
        {
            "sentence_id": f"tv_{aid}_{j}",
            "article_id": f"art_{aid}",
            "raw_text": f"Teks Mentah {aid}-{j}!",
        }
        for aid in range(10)
        for j in range(3)
    ]
    train_rows, val_rows = mod.group_split_by_article_id(tv_rows, val_ratio=0.2, seed=42)
    train_aids = {r["article_id"] for r in train_rows}
    val_aids = {r["article_id"] for r in val_rows}
    assert train_aids and val_aids
    assert train_aids.isdisjoint(val_aids)
    assert len(train_rows) + len(val_rows) == len(tv_rows)
    assert all("Teks Mentah" in r["raw_text"] for r in train_rows + val_rows)

"""Build Kabarindong Annotation Dataset v2 (clean, balanced, zero-leakage, 250 articles).

Combines:
1. `ml/data/v2/scraped_articles_v2.csv` (fresh 2026 articles from 5 approved portals)
2. `ml/data/indonesian_news_datasets_clean.csv` (cleaned local hard-news archive)

Outputs (all in new paths — NEVER modifies or deletes v1 files):
- `ml/data/v2/kalibrasi_100_v2.csv`   (100 sentences, ~33/33/34 balanced, 6 annotators, NO prelabel)
- `ml/data/v2/train_val_2500_v2.csv`  (2,500 sentences, ~833/833/834 balanced, WITH news prelabel + assigned_to)
- `ml/data/v2/test_600_v2.csv`        (600 sentences, ~200/200/200 balanced, BLIND — NO prelabel column)
- `ml/data/v2/artikel_250_v2.csv`     (250 whole articles, ~83/83/84 balanced, BLIND — NO prelabel column)
- `ml/data/v2/summary_v2.json`        (full quality & balance audit report)
- `ml/data/Dataset_Anotasi_Kabarindong_v2.xlsx` (ready-to-upload Google Sheets workbook with dropdowns)
"""

from __future__ import annotations

import csv
import hashlib
import json
import random
import re
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

csv.field_size_limit(min(sys.maxsize, 10_000_000))

DATA_DIR = Path(__file__).resolve().parent
V2_DIR = DATA_DIR / "v2"
SCRAPED_PATH = V2_DIR / "scraped_articles_v2.csv"
CLEAN_LOCAL_PATH = DATA_DIR / "indonesian_news_datasets_clean.csv"
XLSX_OUT = DATA_DIR / "Dataset_Anotasi_Kabarindong_v2.xlsx"

ANNOTATORS = ["Rahar", "Nelly", "Windah", "Tama", "Rajif", "Rina"]

CATEGORIES = [
    "politik",
    "ekonomi",
    "hukum",
    "bencana_lingkungan_kesehatan",
    "pendidikan",
    "olahraga",
    "teknologi_internasional",
]

# Abbreviations whose trailing period must NOT split a sentence
ABBREV_END_RE = re.compile(
    r"\b(?:dr|Dr|Prof|Ir|H|Hj|No|Jl|Rp|PT|CV|Tbk|St|Kep|Kab|Kec|Kel|Prov|Yth|dkk|dsb|dll|tsb|"
    r"S\.H|S\.Kom|S\.Pd|M\.Si|M\.Kom|Ph\.D|a\.n|u\.p|s\.d|U\.S|A\.S)\.$"
)

# Legitimate CamelCase brand/unit tokens allowed inside sentences
ALLOWED_CAMEL_TOKENS = {
    "iPhone", "iPad", "iOS", "iCloud", "YouTube", "WhatsApp", "TikTok", "ChatGPT",
    "LinkedIn", "PlayStation", "MacBook", "MyPertamina", "GoPay", "GoJek", "GoTo",
    "TokoPedia", "ShopeePay", "eKTP", "OnePlus", "AirAsia", "SpaceX", "OpenAI",
    "DeepSeek", "McDonald", "mRNA", "kWh", "mAh", "GHz", "MHz", "eSports", "BioFarma",
    "TelkomSel", "IndiHome", "SuperApp", "SmartCity", "FastTrack", "QuickCount",
    "RealCount", "LiveStreaming", "eCatalog", "eKatalog", "mBanking", "eWallet",
    "iMac", "MacOS", "WordPress", "GitHub", "GitLab", "PayPal", "MasterCard",
    "FedEx", "WeChat", "AlibabaCloud", "SoftBank", "BlackBerry", "PowerPoint",
}

# Context-less / dangling sentence openers (including standalone pronouns) that cause annotator confusion (R2)
DANGLING_OPENERS_RE = re.compile(
    r"^(?:Tentu tidak|Tentu saja|Ya,|Tidak,|Oh,|Nah,|Hmm|Kalau itu|Jadi,|Maka dari itu|"
    r"Oleh karena itu|Pasalnya,|Selain itu,|Di sisi lain,|Seperti diketahui|Sementara itu|"
    r"Ia\b|Dia\b|Mereka\b|Beliau\b|Pihaknya\b|Hal\b|Itu\b|Ini\b|"
    r"Menurutnya|Tambahnya|Ujarnya|Katanya|Pungkasnya|Tukasnya|Ungkapnya|Jelasnya|"
    r"Berikut |Simak |Lantas,|Adapun rinciannya|Adapun syarat)",
    re.I,
)

# Noise patterns inside individual sentences
SENTENCE_NOISE_RE = re.compile(
    r"(https?://|www\.|\.co\.id|\.com\b|\.go\.id|@[A-Za-z0-9_]{2,}|#[A-Za-z0-9_]{2,}|"
    r"\b08\d{7,}\b|\+62\s?\d{3,}|email\s*protected|halaman selanjutnya|klik di sini|"
    r"baca juga|pilihan editor|simak video|advertisement|scroll to continue|copyright)",
    re.I,
)

# Clickbait / vague / non-hard-news viral headline patterns to exclude
CLICKBAIT_TITLE_RE = re.compile(
    r"(\bini alasannya\b|\bternyata\b|\bbegini\b|\bbakal jadi apa\b|\bsoal ini\b|"
    r"\bbikin heboh\b|\bbikin geger\b|\bsimak!\b|\bcek di sini\b|\bapa saja\b|\bberapa biaya\b|"
    r"\bini katanya\b|\bini kata\b|\bvideo viral\b|\bpenampakan\b|\bbigfoot\b|\bmistis\b|"
    r"\bhantu\b|\bgaib\b|\bida dayak\b|\bmakhluk misterius\b|\bviral\b)",
    re.I,
)

# Leading dateline cleanup (both "Jakarta, CNBC Indonesia - " and "TEMPO.CO, Jakarta - ")
DATELINE_CLEAN_RE = re.compile(
    r"^\s*(?:[A-Z][A-Za-z.\s]{1,30},\s*)?"
    r"(?:CNBC Indonesia|CNN Indonesia|TEMPO\.CO|REPUBLIKA\.CO\.ID|KOMPAS\.com|ANTARA|"
    r"Suara\.com|Okezone\.com|JawaPos\.com|kumparanNEWS|detik[a-zA-Z]+)"
    r"(?:\s*,\s*[A-Z][A-Za-z.\s]{1,25})?\s*(?:--|—|–|-)\s+",
)

# Broken link-stripped text patterns (common in old Kumparan/Suara scrapes: "via , ", "dengan dalam", " , ")
BROKEN_LINK_TEXT_RE = re.compile(
    r"(\s,\s|\s\.\s|\b(?:via|oleh|dari|dengan|pada)\s+,|\bdengan\s+dalam\b|\bdi\s+pada\b|"
    r"\bdari\s+untuk\b|\bsebagai\s+di\b|\bditulis oleh\s+\.|\bmenjaga\s+\.)",
    re.I,
)

# ---------------------------------------------------------------------------
# Event-polarity news scorer aligned strictly with Panduan Anotasi R1-R19
# ---------------------------------------------------------------------------

POS_PHRASES: list[tuple[re.Pattern[str], float]] = [
    # R7: good news inside bad event
    (re.compile(r"\b(?:tidak ada|nihil|tak ada)\s+korban\s+jiwa\b", re.I), 4.0),
    (re.compile(r"\b(?:seluruh|semua)\s+(?:penumpang|warga|korban)\s+selamat\b", re.I), 3.5),
    (re.compile(r"\bberhasil\s+(?:diselamatkan|dievakuasi|dipadamkan|dikendalikan|diamankan|ditekan)\b", re.I), 3.5),
    (re.compile(r"\b(?:kembali\s+normal|berjalan\s+lancar|berjalan\s+aman|berjalan\s+kondusif)\b", re.I), 3.0),
    # R4: numerical improvement (bad thing down OR good thing up)
    (re.compile(r"\b(?:inflasi|kemiskinan|pengangguran|stunting|kasus\s+dbd|angka\s+kriminalitas|defisit)\b.{0,35}\b(?:turun|menurun|melandai|ditekan|berkurang)\b", re.I), 3.5),
    (re.compile(r"\b(?:ekonomi|ekspor|investasi|laba|pendapatan|produksi|pertumbuhan|ihsg|rupiah|devisa|wisatawan)\b.{0,35}\b(?:tumbuh|naik|meningkat|menguat|surplus|rekor|tertinggi|positif)\b", re.I), 3.5),
    # R9: successful law enforcement (including "gagalkan ... ilegal")
    (re.compile(r"\b(?:polisi|polres|polda|polri|kejaksaan|kpk|tim\s+gabungan|tni|bea\s+cukai)\b.{0,35}\b(?:menangkap|meringkus|mengungkap|mengamankan|menyita\s+aset|berhasil\s+menangkap|menggagalkan|gagalkan|bongkar)\b", re.I), 3.5),
    (re.compile(r"\b(?:pelaku|tersangka|bandar|pengedar|buronan)\b.{0,30}\b(?:ditangkap|diringkus|dibekuk|divonis|dijatuhi\s+hukuman)\b", re.I), 3.0),
    (re.compile(r"\buang\s+negara\b.{0,25}\b(?:dikembalikan|diselamatkan|dipulihkan)\b", re.I), 3.5),
    # R1, R11: achievements & sports wins
    (re.compile(r"\b(?:meraih|sabet|menyabet|borong)\s+(?:medali|juara|penghargaan|prestasi|gelar|kemenangan|emas|perak|perunggu)\b", re.I), 3.5),
    (re.compile(r"\b(?:menang|memenangkan|lolos\s+ke\s+(?:final|semifinal|babak|putaran|piala)|juara\s+(?:pertama|umum|dunia|asia|liga))\b", re.I), 3.5),
    # R8, R13: aid, recovery, infrastructure launch, positive programs
    (re.compile(r"\b(?:menyalurkan|membagikan|mengirimkan|memberikan)\s+(?:bantuan|bansos|beasiswa|subsidi|santunan|logistik|obat|makanan)\b", re.I), 3.0),
    (re.compile(r"\b(?:meresmikan|diresmikan|rampung|selesai\s+dibangun|resmi\s+beroperasi|mulai\s+beroperasi)\b", re.I), 3.0),
    (re.compile(r"\b(?:akan\s+membangun|berencana\s+membangun|meluncurkan\s+program|kerja\s+sama\s+strategis|sepakat\s+memperkuat|meningkatkan\s+kesejahteraan)\b", re.I), 2.5),
    (re.compile(r"\b(?:mengapresiasi|memberikan\s+apresiasi|menyambut\s+baik|menyambut\s+gembira|meraup\s+untung)\b", re.I), 2.5),
    (re.compile(r"\b(?:berhasil|prestasi|penghargaan|beasiswa|surplus|pulih|pemulihan|terkendali|swasembada|penguatan)\b", re.I), 2.5),
]

NEG_PHRASES: list[tuple[re.Pattern[str], float]] = [
    # R12: disasters, accidents, casualties, illness, grief
    (re.compile(r"\b(?:tewas|meninggal\s+dunia|korban\s+jiwa|luka-luka|luka\s+berat|hilang\s+terseret|ditemukan\s+tewas)\b", re.I), 4.0),
    (re.compile(r"\b(?:banjir\s+(?:merendam|bandang|melanda|setinggi)|gempa\s+bumi|tanah\s+longsor|kebakaran\s+(?:melanda|hebat|menghanguskan)|terbakar|meledak|tenggelam|erupsi)\b", re.I), 3.5),
    (re.compile(r"\b(?:kecelakaan|tabrakan|terguling|anjlok\s+di\s+rel|terisolasi|mengungsi|pengungsi|belasungkawa|duka\s+cita|wabah|terjangkit)\b", re.I), 3.0),
    # R9, R10: crime, corruption, suspect designation, violations
    (re.compile(r"\b(?:ditetapkan\s+sebagai\s+tersangka|menetapkan\s+.{0,30}\s+sebagai\s+tersangka|terjaring\s+ott|operasi\s+tangkap\s+tangan)\b", re.I), 4.0),
    (re.compile(r"\b(?:korupsi|suap|pungli|pencurian|perampokan|pembunuhan|penganiayaan|pemerkosaan|penggelapan|penipuan|penyelundupan|pencucian\s+uang|kabur\s+dari\s+sel)\b", re.I), 3.5),
    (re.compile(r"\b(?:pelanggaran|ilegal|tanpa\s+izin|penyalahgunaan|narkoba|sabu|tawuran|penembakan|teror|penyerangan)\b", re.I), 3.0),
    # R4, R11: economic decline, losses, layoffs, sports defeats
    (re.compile(r"\b(?:ekonomi|ekspor|investasi|laba|pendapatan|ihsg|rupiah|daya\s+beli|penjualan)\b.{0,35}\b(?:anjlok|merosot|melemah|turun\s+tajam|defisit|kontraksi|tertekan)\b", re.I), 3.5),
    (re.compile(r"\b(?:inflasi|harga\s+beras|harga\s+pangan|harga\s+cabai|harga\s+bbm|pengangguran|kemiskinan|utang)\b.{0,35}\b(?:naik|melonjak|meroket|melambung|meningkat|membengkak)\b", re.I), 3.5),
    (re.compile(r"\b(?:anjlok|merosot|melemah|defisit|kerugian|rugi\s+besar|bangkrut|pailit|pemutusan\s+hubungan\s+kerja|\bphk\b|dipecat|gagal\s+bayar|membengkak)\b", re.I), 3.0),
    (re.compile(r"\b(?:kalah\s+\d|menelan\s+kekalahan|tersingkir|gagal\s+lolos|zona\s+degradasi|dicekal|disanksi|hukuman\s+sanksi)\b", re.I), 3.0),
    # R8, R14: criticism, protests, warnings, threats, damage
    (re.compile(r"\b(?:mengeluh|mengeluhkan|keluhan|dikritik|mengkritik|kritik\s+keras|mengecam|menyayangkan|kecaman)\b", re.I), 3.0),
    (re.compile(r"\b(?:unjuk\s+rasa|demonstrasi|berdemonstrasi|protes|memprotes|menolak\s+(?:kebijakan|kenaikan|revisi|rencana)|aksi\s+mogok)\b", re.I), 3.0),
    (re.compile(r"\b(?:peringatan\s+dini|mewaspadai|waspada\s+(?:banjir|longsor|gelombang|cuaca|hujan)|potensi\s+(?:banjir|longsor|gempa|bencana|konflik)|ancaman|terancam)\b", re.I), 3.0),
    (re.compile(r"\b(?:konflik|bentrok|ricuh|kericuhan|serangan|rusak\s+parah|kerusakan|terganggu|terhambat|terkendala|macet\s+parah|bocor|tercemar|kekeringan|krisis|kelangkaan|status\s+darurat|tanggap\s+darurat|keadaan\s+darurat|kondisi\s+darurat|perang|pertempuran|berdarah|cemas|kejahatan|penahanan|tuduhan|batal\s+digelar|dibatalkan|mencabut\s+hak|sedih|kecewa|pelemahan|pencopotan|penolakan)\b", re.I), 3.0),
]

# Clear neutral procedural/factual markers (R3, R4 static, R11 draw, R19 denial)
NEUTRAL_MARKERS_RE = re.compile(
    r"\b(?:digelar|berlangsung|dijadwalkan|pukul\s+\d{1,2}[.:]\d{2}|wib|wita|wit|"
    r"berlokasi|terletak|terdiri\s+dari|merupakan|menjabat\s+sebagai|sejak\s+tahun|"
    r"berakhir\s+imbang|skor\s+imbang|membantah|sidang\s+(?:lanjutan|ditunda|perdana)|"
    r"agenda\s+rapat|rapat\s+(?:paripurna|kerja|terbatas|koordinasi)|dihadiri\s+oleh|"
    r"bertemu\s+dengan|mengunjungi|menggelar\s+pertemuan|menyampaikan\s+sambutan|"
    r"berdasarkan\s+data|menurut\s+data|tercatat\s+sebanyak|berjumlah|memiliki\s+luas|"
    r"secara\s+resmi\s+terdaftar|kunjungan\s+kerja|sesuai\s+jadwal|dijadwalkan\s+hadir|"
    r"daftar\s+peserta|masa\s+jabatan|wilayah\s+administrasi|kantor\s+pusat)\b",
    re.I,
)

# Subtle words that might introduce polarity even if not matched by main phrases
SUBTLE_POLARITY_RE = re.compile(
    r"\b(?:tewas|mati|meninggal|korban|banjir|gempa|longsor|bakar|korupsi|suap|tersangka|"
    r"terdakwa|penjara|pidana|kriminal|curi|rampok|bunuh|aniaya|tipu|narkoba|rugi|anjlok|"
    r"gagal|kalah|kritik|protes|demo|tolak|ancam|waspada|rusak|kerusakan|bocor|krisis|darurat|konflik|"
    r"perang|pertempuran|berdarah|serang|sanksi|pecat|phk|keluh|duka|sakit|wabah|polusi|macet|langka|mahal|"
    r"penahanan|tahanan|tuduhan|kejahatan|cemas|ilegal|mata-mata|mutilasi|petaka|"
    r"batal|dibatalkan|dicabut|ditutup|dihentikan|sedih|kecewa|penolakan|pencopotan|dicopot|"
    r"penguatan|pelemahan|kenaikan|penurunan|peningkatan|meningkat|menurun|"
    r"berhasil|juara|menang|prestasi|medali|resmi(?:kan)?|bantuan|bansos|beasiswa|pulih|"
    r"lancar|selamat|tumbuh|surplus|menguat|apresiasi|untung|bangkit|sukses|unggulan|"
    r"tangkap|ringkus|vonis|ungkap|stabil|sejahtera|inovasi|terbaik|hebat|bagus|buruk)\b",
    re.I,
)


def score_news_polarity(text: str) -> tuple[str, float, str]:
    """Return (label, signed_score, clarity) where clarity in {'clear', 'mixed', 'weak'}."""
    pos_score = 0.0
    neg_score = 0.0

    for pat, w in POS_PHRASES:
        if pat.search(text):
            pos_score += w
    for pat, w in NEG_PHRASES:
        if pat.search(text):
            neg_score += w

    # R7 explicit override: "tidak ada korban jiwa" inside fire/disaster sentence -> POSITIF
    if re.search(r"\b(?:tidak ada|nihil|tak ada)\s+korban\s+jiwa\b", text, re.I):
        return "POSITIF", round(max(pos_score, 3.5), 2), "clear"

    # R9 explicit override: police/KPK arresting perpetrator or foiling illegal act -> POSITIF
    if re.search(
        r"\b(?:polisi|polres|polda|polri|tim\s+gabungan|tni|bea\s+cukai)\b.{0,45}\b(?:berhasil\s+)?(?:menangkap|meringkus|membekuk|mengungkap|menggagalkan|gagalkan)\b",
        text,
        re.I,
    ) and not re.search(r"\b(?:tewas|meninggal|korban\s+jiwa)\b", text, re.I):
        return "POSITIF", round(max(pos_score, 3.0), 2), "clear"

    # R6 explicit "meski/walaupun ... berhasil/rampung/lancar/normal" -> POSITIF
    if re.search(r"\b(?:meski|meskipun|walaupun)\b.{0,60}\b(?:berhasil|rampung|lancar|normal|selamat|pulih|menang)\b", text, re.I):
        return "POSITIF", round(max(pos_score, 3.0), 2), "clear"

    if pos_score >= 2.5 and neg_score == 0.0:
        return "POSITIF", round(pos_score, 2), "clear"
    if neg_score >= 2.5 and pos_score == 0.0:
        return "NEGATIF", round(-neg_score, 2), "clear"
    if pos_score == 0.0 and neg_score == 0.0:
        if NEUTRAL_MARKERS_RE.search(text) and not SUBTLE_POLARITY_RE.search(text):
            return "NETRAL", 0.0, "clear"
        if not SUBTLE_POLARITY_RE.search(text):
            return "NETRAL", 0.0, "weak"
        return "NETRAL", 0.0, "mixed"

    # Both pos and neg matched -> mixed sentence (higher ambiguity for annotators)
    net = round(pos_score - neg_score, 2)
    if net >= 2.5:
        return "POSITIF", net, "mixed"
    if net <= -2.5:
        return "NEGATIF", net, "mixed"
    return "NETRAL", net, "mixed"


def has_glued_subhead(sentence: str) -> bool:
    """Detect glued subheadings like `progresifDi lain sisi` while allowing known brands."""
    for m in re.finditer(r"\b([A-Za-z]*[a-z][A-Z][A-Za-z]*)\b", sentence):
        tok = m.group(1)
        if tok in ALLOWED_CAMEL_TOKENS:
            continue
        # Allow McX / DeX / d'X short prefixes? Most Indonesian news glued subheads are longer
        if len(tok) >= 5:
            return True
    if re.search(r'[a-z][.!?]["”’]?[A-Z]', sentence):
        return True
    return False


def has_balanced_quotes(sentence: str) -> bool:
    if sentence.count('"') % 2 != 0:
        return False
    if sentence.count("“") != sentence.count("”"):
        return False
    return True


def is_clean_sentence(sentence: str, position: str) -> bool:
    s = sentence.strip()
    words = s.split()
    n_words = len(words)

    if position == "title":
        if n_words < 6 or n_words > 22 or len(s) < 35 or len(s) > 165:
            return False
        if CLICKBAIT_TITLE_RE.search(s):
            return False
        # Avoid pure clickbait question titles without concrete event
        if s.endswith("?") and len(s) < 55:
            return False
    else:
        if n_words < 9 or n_words > 34 or len(s) < 60 or len(s) > 255:
            return False
        # Must end with valid sentence punctuation
        if s[-1] not in '.!"”':
            return False
        # Avoid rhetorical question sentences in body/lead
        if s.endswith("?"):
            return False
        # Avoid dangling context-less openers
        if DANGLING_OPENERS_RE.search(s):
            return False
        # Must start with uppercase letter or opening quote + uppercase
        if not re.match(r'^["“‘]?(?:[A-Z]|[0-9])', s):
            return False

    if SENTENCE_NOISE_RE.search(s):
        return False
    if BROKEN_LINK_TEXT_RE.search(s):
        return False
    if re.search(r"\b(?:nazi|perang\s+dunia|albert\s+einstein|bigfoot|ida\s+dayak)\b", s, re.I):
        return False
    if not has_balanced_quotes(s):
        return False
    if has_glued_subhead(s):
        return False

    # Reject table-like / price-list lines (too many digits/colons/slashes)
    alpha_chars = sum(1 for ch in s if ch.isalpha() or ch == " ")
    if alpha_chars / max(len(s), 1) < 0.78:
        return False
    if s.count(":") >= 2:
        return False

    return True


def split_clean_sentences(content: str) -> list[str]:
    cleaned_content = DATELINE_CLEAN_RE.sub("", content or "", count=1)
    paragraphs = [
        DATELINE_CLEAN_RE.sub("", re.sub(r"\s+", " ", p).strip(), count=1)
        for p in re.split(r"[\r\n]+", cleaned_content)
        if p.strip()
    ]
    out: list[str] = []
    for para in paragraphs:
        tokens = re.split(r'(?<=[.!?])\s+(?=["“‘(\[]?[A-Z0-9])', para)
        merged: list[str] = []
        for tok in tokens:
            tok = tok.strip()
            if not tok:
                continue
            if merged and ABBREV_END_RE.search(merged[-1]):
                merged[-1] = f"{merged[-1]} {tok}"
            else:
                merged.append(tok)
        out.extend(merged)
    return out


def make_article_id(url: str, title: str) -> str:
    key = (url or title).strip().lower().encode("utf-8")
    return "art_" + hashlib.sha1(key).hexdigest()[:12]


def shingle_set(text: str, k: int = 4) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    if len(words) < k:
        return set(words)
    return {" ".join(words[i : i + k]) for i in range(len(words) - k + 1)}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    if inter == 0:
        return 0.0
    return inter / len(a | b)


def load_all_articles() -> list[dict]:
    """Load fresh scraped 2026 articles + cleaned local archive, deduplicating near-identical titles."""
    raw_articles: list[dict] = []

    if SCRAPED_PATH.exists():
        with SCRAPED_PATH.open("r", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                r["origin"] = "scraped_2026"
                raw_articles.append(r)

    if CLEAN_LOCAL_PATH.exists():
        with CLEAN_LOCAL_PATH.open("r", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                r["origin"] = "local_clean"
                raw_articles.append(r)

    # Process scraped_2026 FIRST so fresh articles win dedup ties
    seen_aids: set[str] = set()
    seen_title_keys: set[str] = set()
    # Lightweight prefix-bucket near-dedup on titles
    title_buckets: dict[str, list[set[str]]] = defaultdict(list)

    articles: list[dict] = []
    for r in raw_articles:
        url = (r.get("url") or "").strip()
        title = (r.get("title") or "").strip()
        content = (r.get("content") or "").strip()
        cat = (r.get("category") or "politik").strip()
        if cat not in CATEGORIES:
            cat = "politik"
        portal = (r.get("portal") or r.get("source") or "unknown").strip()
        aid = make_article_id(url, title)
        if aid in seen_aids:
            continue

        norm_t = re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()
        if norm_t in seen_title_keys:
            continue

        sh = shingle_set(title, k=3)
        bkey = " ".join(norm_t.split()[:2])
        if any(jaccard(sh, prev) >= 0.65 for prev in title_buckets[bkey]):
            continue

        raw_sents = split_clean_sentences(content)
        if len(raw_sents) < 3:
            continue

        # Collect clean candidate sentences (title + first 8 body sentences max)
        cand_sents: list[dict] = []
        if is_clean_sentence(title, "title"):
            lbl, sc, clr = score_news_polarity(title)
            if clr == "clear":
                cand_sents.append(
                    {
                        "sentence_id": f"{aid}_s000",
                        "article_id": aid,
                        "url": url,
                        "portal": portal,
                        "category": cat,
                        "position": "title",
                        "sentence_index": 0,
                        "title_context": title,
                        "raw_text": title,
                        "prelabel_auto": lbl,
                        "prelabel_score": sc,
                        "origin": r["origin"],
                    }
                )

        # Clean lead sentences for article lead_preview (even if not all are selected as sentence rows)
        clean_leads_for_preview: list[str] = []
        for idx, sent in enumerate(raw_sents[:10], start=1):
            pos = "lead" if idx <= 3 else "body"
            if len(clean_leads_for_preview) < 3 and is_clean_sentence(sent, "lead"):
                clean_leads_for_preview.append(sent)
            if idx > 8:
                continue
            if not is_clean_sentence(sent, pos):
                continue
            lbl, sc, clr = score_news_polarity(sent)
            if clr != "clear":
                continue
            cand_sents.append(
                {
                    "sentence_id": f"{aid}_s{idx:03d}",
                    "article_id": aid,
                    "url": url,
                    "portal": portal,
                    "category": cat,
                    "position": pos,
                    "sentence_index": idx,
                    "title_context": title,
                    "raw_text": sent,
                    "prelabel_auto": lbl,
                    "prelabel_score": sc,
                    "origin": r["origin"],
                }
            )

        if not cand_sents and len(clean_leads_for_preview) < 2:
            continue

        # Score whole article (title + first 2 clean lead sentences) for balanced 250-article selection
        lead_preview = " ".join(clean_leads_for_preview[:3])
        art_lbl, art_sc, art_clr = score_news_polarity(f"{title}. {' '.join(clean_leads_for_preview[:2])}")

        seen_aids.add(aid)
        seen_title_keys.add(norm_t)
        title_buckets[bkey].append(sh)

        articles.append(
            {
                "article_id": aid,
                "url": url,
                "portal": portal,
                "category": cat,
                "origin": r["origin"],
                "title": title,
                "lead_preview": lead_preview,
                "sentence_count": len(raw_sents) + 1,
                "art_label": art_lbl,
                "art_score": art_sc,
                "art_clarity": art_clr,
                "sentences": cand_sents,
            }
        )

    return articles


def select_balanced_articles(
    articles: list[dict],
    used_aids: set[str],
    target_total: int = 250,
    max_scraped: int = 60,
    seed: int = 42,
) -> list[dict]:
    """Select 250 strictly disjoint whole articles balanced across 3 labels & 7 categories."""
    rng = random.Random(seed)
    eligible = [
        a
        for a in articles
        if a["article_id"] not in used_aids
        and a["art_clarity"] == "clear"
        and len(a["lead_preview"]) >= 140
        and is_clean_sentence(a["title"], "title")
    ]
    # Reserve enough scraped_2026 articles for ALL 4 splits (cap scraped here at max_scraped)
    scraped = [a for a in eligible if a["origin"] == "scraped_2026"]
    local = [a for a in eligible if a["origin"] != "scraped_2026"]
    rng.shuffle(scraped)
    rng.shuffle(local)
    pool = scraped + local

    # Target per label: 83 POS, 83 NEG, 84 NET
    label_targets = {"POSITIF": target_total // 3, "NEGATIF": target_total // 3, "NETRAL": target_total - 2 * (target_total // 3)}
    cat_cap = (target_total // len(CATEGORIES)) + 4  # ~39 max per category so all 7 stay balanced

    selected: list[dict] = []
    lbl_counts: Counter[str] = Counter()
    cat_counts: Counter[str] = Counter()
    portal_counts: Counter[str] = Counter()
    scraped_used = 0

    # Pass 1: respect label targets, category cap, and scraped cap
    for a in pool:
        if len(selected) >= target_total:
            break
        if a["origin"] == "scraped_2026" and scraped_used >= max_scraped:
            continue
        lbl = a["art_label"]
        cat = a["category"]
        if lbl_counts[lbl] >= label_targets[lbl]:
            continue
        if cat_counts[cat] >= cat_cap:
            continue
        if portal_counts[a["portal"]] >= 55:
            continue
        selected.append(a)
        used_aids.add(a["article_id"])
        lbl_counts[lbl] += 1
        cat_counts[cat] += 1
        portal_counts[a["portal"]] += 1
        if a["origin"] == "scraped_2026":
            scraped_used += 1

    # Pass 2: relax category/portal cap if any label still short
    if len(selected) < target_total:
        for a in pool:
            if len(selected) >= target_total:
                break
            if a["article_id"] in used_aids:
                continue
            lbl = a["art_label"]
            if lbl_counts[lbl] >= label_targets[lbl]:
                continue
            selected.append(a)
            used_aids.add(a["article_id"])
            lbl_counts[lbl] += 1
            cat_counts[a["category"]] += 1

    rng.shuffle(selected)
    return selected


def select_balanced_sentences_split(
    articles: list[dict],
    used_aids: set[str],
    seen_sent_hashes: set[str],
    seen_shingle_index: dict[str, list[set[str]]],
    target_total: int,
    max_per_article: int = 3,
    max_scraped_ratio: float = 0.20,
    seed: int = 42,
) -> list[dict]:
    """Select sentences for one split (e.g. 100, 600, 2500) with:
    - ZERO article_id overlap with other splits
    - Exact 1/3 POSITIF, 1/3 NEGATIF, 1/3 NETRAL balance
    - Even spread across 7 categories and portals (preferring scraped_2026)
    """
    rng = random.Random(seed)
    t_pos = target_total // 3
    t_neg = target_total // 3
    t_net = target_total - t_pos - t_neg
    lbl_targets = {"POSITIF": t_pos, "NEGATIF": t_neg, "NETRAL": t_net}
    cat_target = target_total // len(CATEGORIES) + max(5, target_total // 25)

    # Prepare candidate articles with non-empty clean sentences
    scraped = [a for a in articles if a["article_id"] not in used_aids and a["sentences"] and a["origin"] == "scraped_2026"]
    local = [a for a in articles if a["article_id"] not in used_aids and a["sentences"] and a["origin"] != "scraped_2026"]
    rng.shuffle(scraped)
    rng.shuffle(local)

    # Cap scraped share so every split (including train_val_2500!) gets fresh 2026 news
    max_scraped_sents = max(10, int(target_total * max_scraped_ratio))

    selected_rows: list[dict] = []
    lbl_counts: Counter[str] = Counter()
    cat_counts: Counter[str] = Counter()
    portal_counts: Counter[str] = Counter()
    scraped_sents = 0

    def try_take_from_pool(pool: list[dict], enforce_cat_cap: bool, enforce_portal_cap: bool) -> None:
        nonlocal scraped_sents
        # Order articles dynamically by how well they fill remaining deficits
        for a in pool:
            if len(selected_rows) >= target_total:
                return
            aid = a["article_id"]
            if aid in used_aids:
                continue
            if a["origin"] == "scraped_2026" and scraped_sents >= max_scraped_sents and enforce_cat_cap:
                continue
            cat = a["category"]
            if enforce_cat_cap and cat_counts[cat] >= cat_target:
                continue
            if enforce_portal_cap and portal_counts[a["portal"]] >= max(30, int(target_total * 0.25)):
                continue

            # Pick up to max_per_article sentences from this article that match needed labels
            # Prefer title/lead first, then body
            ordered = sorted(
                a["sentences"],
                key=lambda s: (0 if s["position"] == "title" else (1 if s["position"] == "lead" else 2), s["sentence_index"]),
            )
            chosen_here: list[dict] = []
            # To avoid one article stuffing 3 identical-label sentences when we want diversity,
            # allow at most 2 of the same label per article.
            art_lbl_used: Counter[str] = Counter()
            for s in ordered:
                if len(selected_rows) + len(chosen_here) >= target_total:
                    break
                if len(chosen_here) >= max_per_article:
                    break
                lbl = s["prelabel_auto"]
                if lbl_counts[lbl] + art_lbl_used[lbl] >= lbl_targets[lbl]:
                    continue
                if art_lbl_used[lbl] >= 2 and enforce_cat_cap:
                    continue
                sh = hashlib.md5(re.sub(r"[^a-z0-9]+", " ", s["raw_text"].lower()).strip().encode()).hexdigest()
                if sh in seen_sent_hashes:
                    continue
                sent_shingles = shingle_set(s["raw_text"], k=5)
                is_near_dup = False
                for g in list(sent_shingles)[:8]:
                    for prev_sh in seen_shingle_index.get(g, ()):
                        if jaccard(sent_shingles, prev_sh) >= 0.50:
                            is_near_dup = True
                            break
                    if is_near_dup:
                        break
                if is_near_dup:
                    continue
                chosen_here.append((s, sh, sent_shingles))
                art_lbl_used[lbl] += 1

            if chosen_here:
                used_aids.add(aid)
                for s, sh, sent_shingles in chosen_here:
                    seen_sent_hashes.add(sh)
                    for g in list(sent_shingles)[:8]:
                        seen_shingle_index[g].append(sent_shingles)
                    selected_rows.append(s)
                    lbl_counts[s["prelabel_auto"]] += 1
                    cat_counts[cat] += 1
                    portal_counts[a["portal"]] += 1
                    if a["origin"] == "scraped_2026":
                        scraped_sents += 1

    # Round-robin across categories for maximum balance
    by_cat_scraped = defaultdict(list)
    for a in scraped:
        by_cat_scraped[a["category"]].append(a)
    by_cat_local = defaultdict(list)
    for a in local:
        by_cat_local[a["category"]].append(a)

    interleaved_scraped: list[dict] = []
    while any(by_cat_scraped[c] for c in CATEGORIES):
        for c in CATEGORIES:
            if by_cat_scraped[c]:
                interleaved_scraped.append(by_cat_scraped[c].pop(0))

    interleaved_local: list[dict] = []
    while any(by_cat_local[c] for c in CATEGORIES):
        for c in CATEGORIES:
            if by_cat_local[c]:
                interleaved_local.append(by_cat_local[c].pop(0))

    combined_pool = interleaved_scraped + interleaved_local

    # Pass 1: strict category & portal caps
    try_take_from_pool(combined_pool, enforce_cat_cap=True, enforce_portal_cap=True)
    # Pass 2: relax portal cap
    if len(selected_rows) < target_total:
        try_take_from_pool(combined_pool, enforce_cat_cap=True, enforce_portal_cap=False)
    # Pass 3: relax category cap if any class still needs rows
    if len(selected_rows) < target_total:
        try_take_from_pool(combined_pool, enforce_cat_cap=False, enforce_portal_cap=False)

    # Group rows by article_id order then shuffle article blocks so annotators read coherent articles
    # without seeing all POSITIF grouped together!
    by_art: dict[str, list[dict]] = defaultdict(list)
    for r in selected_rows:
        by_art[r["article_id"]].append(r)
    art_keys = list(by_art.keys())
    rng.shuffle(art_keys)
    final_rows: list[dict] = []
    for k in art_keys:
        grp = sorted(by_art[k], key=lambda x: int(x["sentence_index"]))
        final_rows.extend(grp)
    return final_rows


def assign_balanced_pairs(n_rows: int, members: list[str]) -> list[tuple[str, str]]:
    """Generate n_rows distinct pairs (a1, a2) evenly distributed across all 6 annotators."""
    # All 15 unordered pairs of 6 members, alternating who is a1 vs a2
    ordered_pairs: list[tuple[str, str]] = []
    m = len(members)
    for i in range(m):
        for j in range(i + 1, m):
            ordered_pairs.append((members[i], members[j]))
    for i in range(m):
        for j in range(i + 1, m):
            ordered_pairs.append((members[j], members[i]))
    # 30 directed pairs where each member appears exactly 5 times as a1 and 5 times as a2
    out: list[tuple[str, str]] = []
    for idx in range(n_rows):
        out.append(ordered_pairs[idx % len(ordered_pairs)])
    return out


# ---------------------------------------------------------------------------
# Pure-stdlib OOXML (.xlsx) writer with header styling, freeze panes,
# column widths, wrapText, and Google-Sheets-compatible dropdown validation!
# ---------------------------------------------------------------------------

def _col_letter(col_idx_1based: int) -> str:
    res = ""
    n = col_idx_1based
    while n > 0:
        n, rem = divmod(n - 1, 26)
        res = chr(65 + rem) + res
    return res


def build_sheet_xml(
    headers: list[str],
    rows: list[list[str]],
    col_widths: list[float],
    dropdowns: dict[int, list[str]],  # 1-based col index -> allowed options
    freeze_header: bool = True,
) -> str:
    ncols = len(headers)
    nrows = len(rows) + 1
    last_col = _col_letter(ncols)

    parts: list[str] = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
        f'<dimension ref="A1:{last_col}{nrows}"/>',
    ]

    if freeze_header:
        parts.append(
            '<sheetViews><sheetView workbookViewId="0">'
            '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
            "</sheetView></sheetViews>"
        )
    else:
        parts.append('<sheetViews><sheetView workbookViewId="0"/></sheetViews>')

    parts.append('<sheetFormatPr defaultRowHeight="20"/>')

    # Column widths
    parts.append("<cols>")
    for idx, w in enumerate(col_widths, start=1):
        parts.append(f'<col min="{idx}" max="{idx}" width="{w}" customWidth="1"/>')
    parts.append("</cols>")

    parts.append("<sheetData>")
    # Header row (style 1 = bold white on dark navy)
    parts.append('<row r="1" ht="26" customHeight="1">')
    for cidx, h in enumerate(headers, start=1):
        ref = f"{_col_letter(cidx)}1"
        parts.append(f'<c r="{ref}" s="1" t="inlineStr"><is><t>{xml_escape(str(h))}</t></is></c>')
    parts.append("</row>")

    # Data rows (style 2 = wrap text top-aligned)
    for ridx, rvals in enumerate(rows, start=2):
        parts.append(f'<row r="{ridx}">')
        for cidx, val in enumerate(rvals, start=1):
            ref = f"{_col_letter(cidx)}{ridx}"
            sval = "" if val is None else str(val)
            # Clean any control chars invalid in XML 1.0
            sval = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", sval)
            parts.append(
                f'<c r="{ref}" s="2" t="inlineStr"><is><t xml:space="preserve">{xml_escape(sval)}</t></is></c>'
            )
        parts.append("</row>")
    parts.append("</sheetData>")

    # AutoFilter
    if freeze_header and nrows > 1:
        parts.append(f'<autoFilter ref="A1:{last_col}{nrows}"/>')

    # Data validations (dropdowns)
    if dropdowns and nrows > 1:
        parts.append(f'<dataValidations count="{len(dropdowns)}">')
        for cidx, options in dropdowns.items():
            col_l = _col_letter(cidx)
            sqref = f"{col_l}2:{col_l}{nrows}"
            formula = "&quot;" + ",".join(options) + "&quot;"
            parts.append(
                f'<dataValidation type="list" allowBlank="1" showInputMessage="1" '
                f'showErrorMessage="1" sqref="{sqref}">'
                f"<formula1>{formula}</formula1>"
                f"</dataValidation>"
            )
        parts.append("</dataValidations>")

    parts.append("</worksheet>")
    return "".join(parts)


def write_xlsx_workbook(
    out_path: Path,
    sheets: list[tuple[str, list[str], list[list[str]], list[float], dict[int, list[str]], bool]],
) -> None:
    content_types = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
        '<Default Extension="xml" ContentType="application/xml"/>',
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>',
    ]
    for i in range(1, len(sheets) + 1):
        content_types.append(
            f'<Override PartName="/xl/worksheets/sheet{i}.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        )
    content_types.append("</Types>")

    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        "</Relationships>"
    )

    wb_sheets_xml = []
    wb_rels_xml = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
    ]
    for i, (name, *_rest) in enumerate(sheets, start=1):
        wb_sheets_xml.append(f'<sheet name="{xml_escape(name)}" sheetId="{i}" r:id="rId{i}"/>')
        wb_rels_xml.append(
            f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>'
        )
    wb_rels_xml.append(
        f'<Relationship Id="rId{len(sheets) + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
    )
    wb_rels_xml.append("</Relationships>")

    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f"<sheets>{''.join(wb_sheets_xml)}</sheets>"
        "</workbook>"
    )

    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<fonts count="2">'
        '<font><sz val="10"/><name val="Calibri"/></font>'
        '<font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>'
        "</fonts>"
        '<fills count="3">'
        '<fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FF1F4E78"/><bgColor indexed="64"/></patternFill></fill>'
        "</fills>"
        '<borders count="2">'
        "<border><left/><right/><top/><bottom/><diagonal/></border>"
        '<border><left style="thin"><color rgb="FFD9D9D9"/></left>'
        '<right style="thin"><color rgb="FFD9D9D9"/></right>'
        '<top style="thin"><color rgb="FFD9D9D9"/></top>'
        '<bottom style="thin"><color rgb="FFD9D9D9"/></bottom><diagonal/></border>'
        "</borders>"
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="3">'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">'
        '<alignment horizontal="center" vertical="center" wrapText="1"/></xf>'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" applyAlignment="1">'
        '<alignment vertical="top" wrapText="1"/></xf>'
        "</cellXfs>"
        "</styleSheet>"
    )

    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", "".join(content_types))
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", "".join(wb_rels_xml))
        zf.writestr("xl/styles.xml", styles_xml)
        for i, (_name, headers, rows, widths, dds, freeze) in enumerate(sheets, start=1):
            zf.writestr(
                f"xl/worksheets/sheet{i}.xml",
                build_sheet_xml(headers, rows, widths, dds, freeze_header=freeze),
            )


def build_guide_rows() -> tuple[list[str], list[list[str]]]:
    headers = ["BAGIAN", "ATURAN / KETERANGAN", "CONTOH / TARGET", "LABEL"]
    rows = [
        ["VERSI DATASET", "Dataset Anotasi Kabarindong v2 (Bersih + Seimbang + 250 Artikel)", "File v1 lama tetap disimpan utuh", ""],
        ["TIM ANOTATOR (6 ORANG)", "Rahar, Nelly, Windah, Tama, Rajif, Rina (+ 1 Adjudikator)", "Kerja maksimal 60-90 menit per sesi", ""],
        ["JATAH TAB 2 (Kalibrasi)", "100 kalimat — SEMUA 6 anotator melabeli sendiri-sendiri", "Target Kappa >= 0,61 sebelum lanjut", ""],
        ["JATAH TAB 3 (Train/Val)", "2.500 kalimat — dibagi rata ~416-417 kalimat per orang", "Ada saran prelabel_auto (boleh diubah!)", ""],
        ["JATAH TAB 4 (Test Blind)", "600 kalimat — 2 anotator independen per baris (200 baris/orang)", "TANPA prelabel_auto agar objektif", ""],
        ["JATAH TAB 5 (Artikel 250)", "250 artikel — 2 anotator independen per baris (~83-84 artikel/orang)", "Nilai polaritas keseluruhan artikel", ""],
        ["ATURAN EMAS", "DILARANG mengubah atau menghapus kolom raw_text dan article_id", "Wajib utuh untuk model SVM & IndoBERT", ""],
        ["---", "---", "---", "---"],
        ["DEFINISI LABEL", "POSITIF: Keberhasilan, perbaikan, bantuan, prestasi, penindakan hukum berhasil, kabar baik", "Timnas menang 2-0; Polisi tangkap pelaku; Inflasi turun", "POSITIF"],
        ["DEFINISI LABEL", "NEGATIF: Bencana, korban, kerugian, kriminal/korupsi, tersangka, kekalahan, kritik/protes, ancaman", "Banjir rendam rumah; KPK tetapkan tersangka; Rupiah anjlok", "NEGATIF"],
        ["DEFINISI LABEL", "NETRAL: Jadwal, prosedur, identitas, latar belakang, angka tanpa arah, skor imbang, bantahan", "Sidang digelar Senin pukul 10.00 WIB; Skor imbang 1-1", "NETRAL"],
        ["DEFINISI LABEL", "BUANG: Bukan kalimat berita layak (terpotong, iklan, caption foto, boilerplate)", "Baca juga:...; (Foto: Antara)", "BUANG"],
        ["---", "---", "---", "---"],
        ["R1 (Nilai isi)", "Pahami peristiwanya, jangan terpancing satu kata saja", "Angka pengangguran berhasil ditekan hingga 4,8 persen.", "POSITIF"],
        ["R2 (Berdiri sendiri)", "Nilai kalimat apa adanya; judul hanya untuk pahami rujukan", "Rapat dimulai pukul 09.00 WIB.", "NETRAL"],
        ["R4 (Angka/Statistik)", "Hal baik naik / hal buruk turun = POSITIF; sebaliknya = NEGATIF; tanpa arah = NETRAL", "Inflasi Oktober turun menjadi 2,1 persen.", "POSITIF"],
        ["R6 (Kalimat campuran)", "Ikuti klausa utama (biasanya setelah namun/tetapi/meski)", "Meski diguyur hujan, upacara berjalan lancar.", "POSITIF"],
        ["R7 (Kabar baik di musibah)", "Jika inti kalimat kabar baiknya -> POSITIF", "Dalam kebakaran itu tidak ada korban jiwa.", "POSITIF"],
        ["R8 (Rencana vs Ancaman)", "Program/rencana baik = POSITIF; peringatan/ancaman = NEGATIF", "BMKG memperingatkan potensi banjir rob.", "NEGATIF"],
        ["R9 (Hukum & Kriminal)", "Kejahatan = NEGATIF; Penangkapan/vonis berhasil = POSITIF; Sidang ditunda = NETRAL", "Polisi menangkap dua pelaku pembobolan.", "POSITIF"],
        ["R10 (Tersangka korupsi)", "Penetapan tersangka / OTT pejabat = NEGATIF", "KPK menetapkan Bupati X sebagai tersangka suap.", "NEGATIF"],
        ["R12 (Bencana & Duka)", "Bencana, kecelakaan, kematian, ucapan belasungkawa = NEGATIF", "Presiden menyampaikan duka cita atas wafatnya korban.", "NEGATIF"],
        ["R13 (Bantuan & Pemulihan)", "Penyaluran bantuan, evakuasi selamat, pemulihan = POSITIF", "Pemerintah menyalurkan 10 ton beras kepada korban banjir.", "POSITIF"],
        ["R14 (Kritik & Protes)", "Keluhan, kritik, demonstrasi menolak = NEGATIF", "Ratusan buruh berunjuk rasa menolak kenaikan iuran.", "NEGATIF"],
        ["R19 (Bantahan)", "Bantahan/klarifikasi atas tuduhan umumnya NETRAL", "Kemenkes membantah adanya kasus baru.", "NETRAL"],
        ["R20 (Jika ragu)", "Pilih label paling sesuai, isi confidence = 1, tulis catatan untuk rapat kalibrasi", "Jangan menebak acak", ""],
    ]
    return headers, rows


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    V2_DIR.mkdir(parents=True, exist_ok=True)
    print("Loading & filtering articles...", flush=True)
    articles = load_all_articles()
    print(f"Total clean eligible articles: {len(articles)}")
    print("  By origin  :", dict(Counter(a["origin"] for a in articles)))
    print("  By category:", dict(Counter(a["category"] for a in articles)))

    total_clear_sents = sum(len(a["sentences"]) for a in articles)
    sent_lbl_pool = Counter(s["prelabel_auto"] for a in articles for s in a["sentences"])
    art_lbl_pool = Counter(a["art_label"] for a in articles if a["art_clarity"] == "clear" and len(a["lead_preview"]) >= 140)
    print(f"Total clear candidate sentences: {total_clear_sents} -> {dict(sent_lbl_pool)}")
    print(f"Total clear whole-article pool : {sum(art_lbl_pool.values())} -> {dict(art_lbl_pool)}")

    used_aids: set[str] = set()
    seen_sent_hashes: set[str] = set()
    seen_shingle_index: dict[str, list[set[str]]] = defaultdict(list)

    # 1. Select 250 disjoint whole articles FIRST (cap scraped_2026 at 50 so sentence splits also get 2026 news)
    art_250 = select_balanced_articles(articles, used_aids, target_total=250, max_scraped=50, seed=42)
    aids_art = {a["article_id"] for a in art_250}

    # 2. Select 100 calibration sentences (~15% scraped 2026)
    cal_100 = select_balanced_sentences_split(
        articles, used_aids, seen_sent_hashes, seen_shingle_index, target_total=100, max_per_article=2, max_scraped_ratio=0.15, seed=43
    )
    aids_cal = {r["article_id"] for r in cal_100}

    # 3. Select 600 blind test sentences (~15% scraped 2026)
    test_600 = select_balanced_sentences_split(
        articles, used_aids, seen_sent_hashes, seen_shingle_index, target_total=600, max_per_article=3, max_scraped_ratio=0.15, seed=44
    )
    aids_test = {r["article_id"] for r in test_600}

    # 4. Select 2,500 train/val sentences (takes ALL remaining scraped 2026 articles + balanced local!)
    tv_2500 = select_balanced_sentences_split(
        articles, used_aids, seen_sent_hashes, seen_shingle_index, target_total=2500, max_per_article=3, max_scraped_ratio=0.35, seed=45
    )
    aids_tv = {r["article_id"] for r in tv_2500}

    # STRICT ZERO-LEAKAGE ASSERTIONS
    assert aids_art.isdisjoint(aids_cal), "Leakage: art vs cal"
    assert aids_art.isdisjoint(aids_test), "Leakage: art vs test"
    assert aids_art.isdisjoint(aids_tv), "Leakage: art vs tv"
    assert aids_cal.isdisjoint(aids_test), "Leakage: cal vs test"
    assert aids_cal.isdisjoint(aids_tv), "Leakage: cal vs tv"
    assert aids_test.isdisjoint(aids_tv), "Leakage: test vs tv"

    # Format Tab 2: kalibrasi_100_v2 (NO prelabel columns in exported sheet!)
    cal_fields = [
        "sentence_id", "article_id", "url", "portal", "category",
        "position", "sentence_index", "title_context", "raw_text",
        *[f"label_{m}" for m in ANNOTATORS],
        "notes",
    ]
    cal_export = []
    for r in cal_100:
        row = {k: r.get(k, "") for k in cal_fields}
        cal_export.append(row)
    write_csv(V2_DIR / "kalibrasi_100_v2.csv", cal_fields, cal_export)

    # Format Tab 3: train_val_2500_v2 (WITH prelabel_auto + balanced assigned_to across 6 annotators)
    tv_fields = [
        "sentence_id", "article_id", "url", "portal", "category",
        "position", "sentence_index", "title_context", "raw_text",
        "prelabel_auto", "prelabel_score", "assigned_to",
        "gold_label", "confidence", "notes",
    ]
    tv_export = []
    for idx, r in enumerate(tv_2500):
        row = {k: r.get(k, "") for k in tv_fields}
        row["assigned_to"] = ANNOTATORS[idx % len(ANNOTATORS)]
        row["gold_label"] = ""
        row["confidence"] = ""
        row["notes"] = ""
        tv_export.append(row)
    write_csv(V2_DIR / "train_val_2500_v2.csv", tv_fields, tv_export)

    # Format Tab 4: test_600_v2 (STRICTLY BLIND — NO prelabel columns!)
    test_fields = [
        "sentence_id", "article_id", "url", "portal", "category",
        "position", "sentence_index", "title_context", "raw_text",
        "anotator_1", "anotator_2", "label_1", "label_2", "gold_label", "notes",
    ]
    test_pairs = assign_balanced_pairs(len(test_600), ANNOTATORS)
    test_export = []
    for r, (a1, a2) in zip(test_600, test_pairs, strict=True):
        row = {k: r.get(k, "") for k in test_fields}
        row["anotator_1"] = a1
        row["anotator_2"] = a2
        row["label_1"] = ""
        row["label_2"] = ""
        row["gold_label"] = ""
        row["notes"] = ""
        test_export.append(row)
    write_csv(V2_DIR / "test_600_v2.csv", test_fields, test_export)

    # Format Tab 5: artikel_250_v2 (STRICTLY BLIND — NO prelabel columns!)
    art_fields = [
        "article_id", "url", "portal", "category", "title", "lead_preview",
        "sentence_count", "anotator_1", "anotator_2",
        "label_1", "label_2", "gold_article_label", "notes",
    ]
    art_pairs = assign_balanced_pairs(len(art_250), ANNOTATORS)
    art_export = []
    for a, (a1, a2) in zip(art_250, art_pairs, strict=True):
        art_export.append(
            {
                "article_id": a["article_id"],
                "url": a["url"],
                "portal": a["portal"],
                "category": a["category"],
                "title": a["title"],
                "lead_preview": a["lead_preview"],
                "sentence_count": a["sentence_count"],
                "anotator_1": a1,
                "anotator_2": a2,
                "label_1": "",
                "label_2": "",
                "gold_article_label": "",
                "notes": "",
            }
        )
    write_csv(V2_DIR / "artikel_250_v2.csv", art_fields, art_export)

    # Build Excel workbook `Dataset_Anotasi_Kabarindong_v2.xlsx`
    label_opts = ["POSITIF", "NEGATIF", "NETRAL", "BUANG"]
    conf_opts = ["1", "2", "3"]
    guide_headers, guide_rows = build_guide_rows()

    sheets_spec = [
        (
            "1_Panduan_Contoh",
            guide_headers,
            guide_rows,
            [24, 58, 52, 14],
            {},
            True,
        ),
        (
            "2_Kalibrasi_100",
            cal_fields,
            [[str(r[c]) for c in cal_fields] for r in cal_export],
            [18, 16, 26, 18, 22, 10, 8, 42, 68, 13, 13, 13, 13, 13, 13, 24],
            {10: label_opts, 11: label_opts, 12: label_opts, 13: label_opts, 14: label_opts, 15: label_opts},
            True,
        ),
        (
            "3_Train_Val_2500",
            tv_fields,
            [[str(r[c]) for c in tv_fields] for r in tv_export],
            [18, 16, 26, 18, 22, 10, 8, 42, 68, 14, 12, 14, 14, 12, 24],
            {13: label_opts, 14: conf_opts},
            True,
        ),
        (
            "4_Test_600",
            test_fields,
            [[str(r[c]) for c in test_fields] for r in test_export],
            [18, 16, 26, 18, 22, 10, 8, 42, 68, 13, 13, 13, 13, 14, 24],
            {12: label_opts, 13: label_opts, 14: label_opts},
            True,
        ),
        (
            "5_Artikel_250",
            art_fields,
            [[str(r[c]) for c in art_fields] for r in art_export],
            [16, 28, 18, 22, 48, 72, 12, 13, 13, 13, 13, 18, 24],
            {10: label_opts, 11: label_opts, 12: label_opts},
            True,
        ),
    ]
    write_xlsx_workbook(XLSX_OUT, sheets_spec)

    # Build audit summary
    summary = {
        "counts": {
            "kalibrasi_100": len(cal_100),
            "train_val_2500": len(tv_2500),
            "test_600": len(test_600),
            "artikel_250": len(art_250),
        },
        "estimated_class_balance": {
            "kalibrasi_100": dict(Counter(r["prelabel_auto"] for r in cal_100)),
            "train_val_2500": dict(Counter(r["prelabel_auto"] for r in tv_2500)),
            "test_600_internal_only": dict(Counter(r["prelabel_auto"] for r in test_600)),
            "artikel_250_internal_only": dict(Counter(a["art_label"] for a in art_250)),
        },
        "category_balance": {
            "kalibrasi_100": dict(Counter(r["category"] for r in cal_100)),
            "train_val_2500": dict(Counter(r["category"] for r in tv_2500)),
            "test_600": dict(Counter(r["category"] for r in test_600)),
            "artikel_250": dict(Counter(a["category"] for a in art_250)),
        },
        "position_distribution": {
            "kalibrasi_100": dict(Counter(r["position"] for r in cal_100)),
            "train_val_2500": dict(Counter(r["position"] for r in tv_2500)),
            "test_600": dict(Counter(r["position"] for r in test_600)),
        },
        "origin_distribution": {
            "kalibrasi_100": dict(Counter(r["origin"] for r in cal_100)),
            "train_val_2500": dict(Counter(r["origin"] for r in tv_2500)),
            "test_600": dict(Counter(r["origin"] for r in test_600)),
            "artikel_250": dict(Counter(a["origin"] for a in art_250)),
        },
        "unique_articles_per_split": {
            "kalibrasi_100": len(aids_cal),
            "train_val_2500": len(aids_tv),
            "test_600": len(aids_test),
            "artikel_250": len(aids_art),
            "zero_leakage_verified": True,
        },
        "annotator_workload": {
            "train_val_2500": dict(Counter(r["assigned_to"] for r in tv_export)),
            "test_600_total_per_person": dict(
                Counter([r["anotator_1"] for r in test_export] + [r["anotator_2"] for r in test_export])
            ),
            "artikel_250_total_per_person": dict(
                Counter([r["anotator_1"] for r in art_export] + [r["anotator_2"] for r in art_export])
            ),
        },
        "output_xlsx": str(XLSX_OUT),
    }
    (V2_DIR / "summary_v2.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n=== BUILD SUMMARY V2 ===")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

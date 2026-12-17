"""Clean `indonesian_news_datasets.csv` into `indonesian_news_datasets_clean.csv` without modifying the original file.

Cleaning pipeline (preserving untouched Indonesian wording/casing for IndoBERT & SVM):
1. Drop unused heavy columns (`embedding`, `image`, `created_at`, `updated_at`, `summary`).
2. Remove rows with empty/short content (< 300 chars) or short titles (< 20 chars).
3. Deduplicate by normalized URL and normalized title.
4. Filter out advertorials (`INFO NASIONAL`, `ADV`, `ADVERTORIAL`, `PRESS RELEASE`, `SPONSORED`).
5. Filter out non-hard-news SEO / tutorial / lifestyle / entertainment / gossip / clickbait / cek-fakta articles
   (by URL path and title patterns — e.g. Kumparan `berita-terkini`/`ragam-info`/`kabar-harian` SEO pages).
6. Clean article text:
   - Unescape HTML entities & strip HTML tags.
   - Remove inline/trailing boilerplate (`Pilihan Editor:...`, `Baca Juga:...`, `Simak Video...`,
     `ADVERTISEMENT`, `SCROLL TO CONTINUE`, `[Gambas:...]`, `(Foto:...)`, `Pewarta:`, `Editor:`, `[email protected]`).
   - Strip leading datelines (`TEMPO.CO, Jakarta - `, `Jakarta, CNBC Indonesia - `, `PEKANBARU - `, etc.).
   - Repair glued sentence boundaries (`...2023."Turut...` -> `...2023. "Turut...`, `...ujarnya.Heru...` -> `...ujarnya. Heru...`).
   - Normalize whitespace while preserving paragraph structure and original casing/wording.
7. Assign one of the 7 canonical Kabarindong news categories.
"""

from __future__ import annotations

import csv
import html
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

csv.field_size_limit(min(sys.maxsize, 10_000_000))

DATA_DIR = Path(__file__).resolve().parent
RAW_PATH = DATA_DIR / "indonesian_news_datasets.csv"
CLEAN_PATH = DATA_DIR / "indonesian_news_datasets_clean.csv"

# Kumparan editorial channels that contain actual hard news (NOT SEO/kunci jawaban)
KUMPARAN_ALLOWED_CHANNELS = {
    "kumparannews",
    "kumparanbisnis",
    "kumparansport",
    "kumparantech",
    "kumparansains",
    "kumparanbola",
}

# Non-hard-news URL segments across portals
BLOCKED_URL_PATTERNS = re.compile(
    r"/(lifestyle|hiburan|entertainment|seleb|artis|gaya-hidup|gaya|food|kuliner|travel|wisata|"
    r"otomotif|properti|cantik|zodiak|horoskop|parenting|tips|howto|berita-terkini|berita-hari-ini|"
    r"ragam-info|kabar-harian|berita-update|info-sport|sejarah-dan-sosial|kumparanhits|kumparanmom|"
    r"kumparanfood|kumparantravel|kumparanoto|kumparanstyle|advertorial|info-nasional|info-tempo|"
    r"video|foto|infografis|galeri|cek-fakta)(/|$)",
    re.I,
)

# Non-hard-news / SEO / clickbait / tutorial / gossip title patterns
BLOCKED_TITLE_PATTERNS = re.compile(
    r"(\bkunci jawaban\b|\bsinonim\b|\bantonim\b|\barti kata\b|\barti nama\b|\barti mimpi\b|"
    r"\bcara membuat\b|\bcara cek\b|\bcara daftar\b|\bcara mengatasi\b|\bcara menghitung\b|"
    r"\bcara melihat\b|\bcara mengubah\b|\bcara beli\b|\bcara bayar\b|\bcara mengajukan\b|"
    r"\bjadwal sholat\b|\bjadwal imsak\b|\bniat puasa\b|\bdoa buka\b|\bdoa sahur\b|"
    r"\blirik lagu\b|\bkode redeem\b|\blink nonton\b|\blink live streaming\b|\blive streaming\b|"
    r"\bramalan zodiak\b|\bzodiak\b|\bshio\b|\bweton\b|\bprimbon\b|"
    r"\bprofil dan biodata\b|\bbiodata\b|\bresep\b|\bmenu buka\b|\bmenu sahur\b|"
    r"\bharga hp\b|\bspesifikasi\b|\bdaftar harga\b|\bharga emas hari ini\b|\bcek harga\b|"
    r"\bbiaya tambal\b|\bharga motor\b|\bharga mobil\b|\bpromo\b|\bdiskon\b|"
    r"\bcontoh soal\b|\bcontoh teks\b|\bcontoh surat\b|\bcontoh kalimat\b|\bkata-kata\b|"
    r"\bucapan selamat\b|\bfakta menarik\b|\btips dan trik\b|\btips \b|\btrik \b|"
    r"\brekomendasi\b|\bcek syarat\b|\bsyarat dan cara\b|\bsinopsis\b|\bspoiler\b|"
    r"\breview film\b|\bnonton drakor\b|\bbaca komik\b|\btes kepribadian\b|\bquotes\b|"
    r"\bcek fakta\b|\bcek nama kamu\b|\bcek di sini\b|\bklik di sini\b|"
    r"\bpusing soal ini\b|\bbikin melongo\b|\bbikin geger\b|\bternyata begini\b|"
    r"\bbegini caranya\b|\bini alasannya\b|\bintip harga\b|\bintip\b|\bedan!\b|"
    r"\bviral!\b|\bomong kosong\b|\bselingkuh\b|\bcerai\b|\bmenikah dengan\b|\bhamil anak\b)",
    re.I,
)

# Advertorial / sponsored content markers
ADVERTORIAL_PATTERN = re.compile(
    r"^\s*(INFO NASIONAL|INFO TEMPO|INFO BISNIS|ADV\b|ADVERTORIAL|PRESS RELEASE|SPONSORED|KONTEN BERBAYAR)",
    re.I,
)

# Leading dateline patterns (handles both "Jakarta, CNBC Indonesia - " and "TEMPO.CO, Jakarta - ")
DATELINE_PATTERN = re.compile(
    r"^\s*(?:[A-Z][A-Za-z.\s]{1,30},\s*)?"
    r"(?:TEMPO\.CO|CNN Indonesia|CNBC Indonesia|Suara\.com|Okezone\.com|JawaPos\.com|"
    r"REPUBLIKA\.CO\.ID|KOMPAS\.com|ANTARA|kumparanNEWS|detik[a-zA-Z]+)"
    r"(?:\s*,\s*[A-Z][A-Za-z.\s]{1,25})?\s*(?:--|—|–|-)\s+|"
    r"^\s*[A-Z]{3,20}(?:\s+[A-Z]{2,15})?\s*(?:--|—|–|-)\s+",
)

# Trailing / inline boilerplate patterns to strip
TRAILING_BOILERPLATE_PATTERNS = (
    re.compile(r"\s*Pilihan Editor\s*:.*$", re.I | re.S),
    re.compile(r"\s*Baca\s+[Jj]uga\s*:[^\n]*", re.I),
    re.compile(r"\s*Simak\s+[Jj]uga\s*:[^\n]*", re.I),
    re.compile(r"\s*Simak\s+[Vv]ideo\b[^\n]*", re.I),
    re.compile(r"\s*Lihat\s+[Jj]uga\s*:[^\n]*", re.I),
    re.compile(r"\s*Tonton\s+[Jj]uga\s*:[^\n]*", re.I),
    re.compile(r"\s*Berita\s+[Tt]erkait\s*:[^\n]*", re.I),
    re.compile(r"\s*ADVERTISEMENT\s*", re.I),
    re.compile(r"\s*SCROLL TO CONTINUE WITH CONTENT\s*", re.I),
    re.compile(r"\s*SCROLL TO RESUME CONTENT\s*", re.I),
    re.compile(r"\s*Halaman Selanjutnya\b[^\n]*", re.I),
    re.compile(r"\[Gambas:[^\]]+\]", re.I),
    re.compile(r"\[email\s*protected\]", re.I),
    re.compile(r"\((?:Foto|Dok\.?|ANTARA|Reuters|AP|ist|Istimewa)\s*:?[^)]{0,80}\)", re.I),
    re.compile(r"\b(?:Pewarta|Editor|Reporter|Penulis|Redaktur)\s*:\s*[A-Za-z\s.,/-]{2,60}", re.I),
    re.compile(r"\([A-Z]{2,5}\)\s*$"),
    re.compile(r"COPYRIGHT\s*©.*$", re.I | re.S),
)

# Abbreviations where a period followed by capital should NOT be split
ABBREV_ENDINGS = (
    "dr", "prof", "ir", "hj", "no", "jl", "rp", "pt", "cv", "tbk", "st", "kep",
    "kab", "kec", "kel", "prov", "yth", "dkk", "dsb", "dll", "tsb", "u.s", "a.s",
    "s.h", "s.kom", "s.pd", "m.si", "m.kom", "ph.d", "a.n", "u.p", "s.d", "co", "go",
)

# Category keywords aligned with Kabarindong 7 canonical categories
CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "politik": (
        "presiden", "wapres", "dpr", "mpr", "dpd", "kpu", "bawaslu", "pemilu", "pilkada",
        "pilpres", "menteri", "partai", "gubernur", "bupati", "wali kota", "kabinet",
        "parlemen", "politik", "koalisi", "capres", "cawapres", "pemerintah pusat",
    ),
    "ekonomi": (
        "ekonomi", "inflasi", "rupiah", "bank indonesia", "ihsg", "saham", "ekspor",
        "impor", "pajak", "umkm", "harga beras", "apbn", "investasi", "bumn", "bisnis",
        "perbankan", "ojk", "kemenkeu", "sri mulyani", "bursa efek", "emiten", "subsidi",
        "pdb", "pertumbuhan ekonomi", "resesi", "suku bunga",
    ),
    "hukum": (
        "polisi", "polri", "polda", "polres", "kpk", "kejaksaan", "kejagung", "korupsi",
        "suap", "tersangka", "terdakwa", "pengadilan", "sidang", "vonis", "hukum",
        "pidana", "narkoba", "penjara", "pencurian", "perampokan", "pembunuhan",
        "penganiayaan", "mahkamah agung", "mahkamah konstitusi", "tahanan", "ditangkap",
    ),
    "bencana_lingkungan_kesehatan": (
        "banjir", "gempa", "longsor", "bmkg", "bencana", "kebakaran", "hutan", "polusi",
        "lingkungan", "kesehatan", "rumah sakit", "kemenkes", "vaksin", "dbd", "penyakit",
        "iklim", "sampah", "evakuasi", "bpbd", "basarnas", "erupsi", "gunung api",
        "stunting", "bpjs kesehatan", "covid", "cuaca ekstrem", "kekeringan",
    ),
    "pendidikan": (
        "pendidikan", "sekolah", "guru", "siswa", "mahasiswa", "universitas", "kampus",
        "kemendikbud", "kurikulum", "beasiswa", "snbt", "snbp", "kuliah", "rektor",
        "pelajar", "lpdp", "ppdb", "perguruan tinggi", "dosen", "akreditasi",
    ),
    "olahraga": (
        "timnas", "sepak bola", "liga 1", "liga champions", "pertandingan", "pelatih",
        "stadion", "badminton", "bulu tangkis", "olimpiade", "medali", "atlet",
        "turnamen", "juara", "motogp", "pssi", "fifa", "sea games", "asian games",
        "basket", "tenis", "persija", "persib", "arema",
    ),
    "teknologi_internasional": (
        "teknologi", "aplikasi", "internet", "siber", "kecerdasan buatan", "startup",
        "digital", "satelit", "kominfo", "amerika serikat", "tiongkok", "china",
        "israel", "palestina", "rusia", "ukraina", "asean", "pbb", "internasional",
        "luar negeri", "nato", "uni eropa", "korea utara", "korea selatan", "jepang",
    ),
}


def extract_portal(url: str, source: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    return host or source.lower()


def classify_category(url: str, title: str, content: str) -> str:
    url_l = (url or "").lower()
    if any(k in url_l for k in ("/olahraga", "/bola", "/sepakbola", "/sport", "kumparansport", "kumparanbola")):
        return "olahraga"
    if any(k in url_l for k in ("/ekonomi", "/bisnis", "/market", "/finansial", "/keuangan", "kumparanbisnis")):
        return "ekonomi"
    if any(k in url_l for k in ("/hukum", "/kriminal")):
        return "hukum"
    if any(k in url_l for k in ("/pendidikan", "/edukasi", "/kampus")):
        return "pendidikan"
    if any(k in url_l for k in ("/tekno", "/teknologi", "/tech", "/internasional", "/dunia", "/global", "kumparantech")):
        return "teknologi_internasional"
    if any(k in url_l for k in ("/kesehatan", "/health", "/lingkungan", "/bencana", "/humaniora", "kumparansains")):
        return "bencana_lingkungan_kesehatan"

    blob = f"{title} {title} {content[:900]}".lower()
    scores = {
        cat: sum(1 for kw in kws if kw in blob)
        for cat, kws in CATEGORY_KEYWORDS.items()
    }
    best_cat, best_score = max(scores.items(), key=lambda kv: kv[1])
    if best_score > 0:
        return best_cat
    if any(k in url_l for k in ("/politik", "/pemilu", "/nasional")):
        return "politik"
    return "politik"


def repair_glued_boundaries(text: str) -> str:
    """Fix missing spaces/newlines after sentence endings (especially in Tempo/Okezone)."""
    # 1. Quote closing followed immediately by uppercase letter: `ujarnya."Ia` or `perubahan."Koalisi`
    text = re.sub(r'([.!?]["”’])([A-Z])', r"\1 \2", text)
    # 2. Period/exclamation/question immediately followed by opening quote: `2023."Turut`
    text = re.sub(r'([.!?])(["“‘][A-Z])', r"\1 \2", text)
    # 3. Period/exclamation/question immediately followed by uppercase letter (skip abbreviations & domains)
    def _split_dot(match: re.Match[str]) -> str:
        prefix = match.group(1)
        punct = match.group(2)
        nxt = match.group(3)
        if punct == "." and prefix.lower() in ABBREV_ENDINGS:
            return match.group(0)
        if punct == "." and len(prefix) == 1 and prefix.isupper():
            # Initials like H.M. or S.H.
            return match.group(0)
        return f"{prefix}{punct} {nxt}"

    text = re.sub(r"([A-Za-z0-9]{1,20})([.!?])([A-Z][a-z])", _split_dot, text)
    # 4. Comma followed directly by uppercase without space: `saat itu,Wahono`
    text = re.sub(r",([A-Za-z])", r", \1", text)
    return text


def clean_article_text(raw: str) -> str:
    if not raw:
        return ""
    text = html.unescape(raw)
    # Remove HTML tags
    text = re.sub(r"<[^>]+>", " ", text)
    # Replace non-breaking spaces / replacement chars
    text = text.replace("\u00a0", " ").replace("\ufffd", "")
    # Normalize curly quotes slightly only if malformed? Keep natural Indonesian punctuation.
    # Strip boilerplate patterns
    for pat in TRAILING_BOILERPLATE_PATTERNS:
        text = pat.sub(" ", text)
    # Strip leading dateline
    text = DATELINE_PATTERN.sub("", text, count=1)
    # Repair glued boundaries
    text = repair_glued_boundaries(text)
    # Normalize whitespace (keep paragraph breaks if any)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in re.split(r"[\r\n]+", text)]
    lines = [ln for ln in lines if ln]
    return "\n".join(lines).strip()


def clean_title(raw: str) -> str:
    t = html.unescape(raw or "")
    t = re.sub(r"<[^>]+>", " ", t)
    t = t.replace("\u00a0", " ").replace("\ufffd", "")
    t = re.sub(r"\s+", " ", t).strip()
    return t


def is_valid_hard_news(source: str, url: str, title: str, raw_content: str) -> tuple[bool, str]:
    if not title or len(title) < 20:
        return False, "short_title"
    if not raw_content or len(raw_content.strip()) < 250:
        return False, "empty_or_short_raw"
    if ADVERTORIAL_PATTERN.search(raw_content):
        return False, "advertorial"
    if BLOCKED_URL_PATTERNS.search(url or ""):
        return False, "blocked_url_path"
    if source.lower() == "kumparan":
        path_parts = [p for p in (urlparse(url).path or "").split("/") if p]
        channel = path_parts[0].lower() if path_parts else ""
        if channel not in KUMPARAN_ALLOWED_CHANNELS:
            return False, "kumparan_non_news_channel"
    if BLOCKED_TITLE_PATTERNS.search(title):
        return False, "non_hard_news_title"
    # Skip titles that are purely listicles/tutorials starting with digits ("7 Cara...", "10 Rekomendasi...")
    if re.match(r"^\d+\s+(cara|tips|rekomendasi|tempat|menu|fakta|alasan|contoh|kata|resep)\b", title, re.I):
        return False, "listicle_tutorial_title"
    return True, "ok"


def main() -> None:
    if not RAW_PATH.exists():
        raise FileNotFoundError(f"Missing raw file: {RAW_PATH}")

    reasons: Counter[str] = Counter()
    kept_by_source: Counter[str] = Counter()
    kept_by_cat: Counter[str] = Counter()
    seen_urls: set[str] = set()
    seen_titles: set[str] = set()
    total = 0
    kept = 0

    out_fields = ["id", "source", "portal", "category", "date", "url", "title", "content"]
    with (
        RAW_PATH.open("r", encoding="utf-8", errors="replace") as fin,
        CLEAN_PATH.open("w", encoding="utf-8", newline="") as fout,
    ):
        reader = csv.DictReader(fin)
        writer = csv.DictWriter(fout, fieldnames=out_fields)
        writer.writeheader()

        for row in reader:
            total += 1
            src = (row.get("source") or "").strip().lower()
            url = (row.get("url") or "").strip()
            title = clean_title(row.get("title") or "")
            raw_content = row.get("content") or ""

            ok, reason = is_valid_hard_news(src, url, title, raw_content)
            if not ok:
                reasons[reason] += 1
                continue

            norm_url = url.split("?")[0].rstrip("/").lower()
            norm_title = re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()
            if norm_url in seen_urls or norm_title in seen_titles:
                reasons["duplicate"] += 1
                continue

            cleaned_content = clean_article_text(raw_content)
            if len(cleaned_content) < 300:
                reasons["short_after_clean"] += 1
                continue

            # Final sanity check: no leftover HTML tags or email obfuscation
            if re.search(r"<[a-zA-Z/][^>]*>", cleaned_content):
                reasons["residual_html"] += 1
                continue

            seen_urls.add(norm_url)
            seen_titles.add(norm_title)

            portal = extract_portal(url, src)
            category = classify_category(url, title, cleaned_content)
            writer.writerow(
                {
                    "id": row.get("id", ""),
                    "source": src,
                    "portal": portal,
                    "category": category,
                    "date": (row.get("date") or "")[:10],
                    "url": url,
                    "title": title,
                    "content": cleaned_content,
                }
            )
            kept += 1
            kept_by_source[src] += 1
            kept_by_cat[category] += 1

    print(f"Total raw rows     : {total}")
    print(f"Kept clean rows    : {kept} ({kept / max(total, 1) * 100:.1f}%)")
    print(f"Dropped rows       : {total - kept}")
    print("Drop reasons       :", dict(reasons.most_common()))
    print("Kept by source     :", dict(kept_by_source.most_common()))
    print("Kept by category   :", dict(kept_by_cat.most_common()))
    size_mb = CLEAN_PATH.stat().st_size / (1024 * 1024)
    print(f"Output file        : {CLEAN_PATH} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()

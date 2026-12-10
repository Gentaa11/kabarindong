# Implementation Plan Paralel — Kabarindong (7 Orang / 21 Hari)

## Panduan Eksekusi Harian Terperinci untuk Tim Generalis (Anggaran Rp0, Strategi SVM-First)

| Atribut Rencana | Detail |
|---|---|
| **Produk** | **Kabarindong** — Sistem Analisis Sentimen Berita Online Bahasa Indonesia (Web B2C + Partner API B2B) |
| **Dokumen Acuan** | [PRD-kabarindong.md](PRD-kabarindong.md) (v1.0) & [TRD-kabarindong.md](TRD-kabarindong.md) (v1.0) |
| **Kapasitas Tim** | **7 Orang** (tim generalis / belajar bersama), **3–4 jam/hari per orang** |
| **Durasi Total** | **21 Hari** (Hari 1–14: Tahap 0 selesai 100%; Hari 15–18: Skenario 2 Jalur; Hari 19–21: UAT & Laporan 6 MK) |
| **Alat Kerja Tim** | **GitHub Issues / Projects** (pantau tugas), **Google Sheets** (anotasi data berita 7 orang), **Git Monorepo** (`uv` + `pnpm`) |
| **Strategi Paralel** | **Kontrak Dulu + Data/Model Tiruan (Mock/Stub)** sejak Hari 2 agar 7 jalur langsung berjalan bersamaan tanpa saling tunggu |

---

## Daftar Isi

1. [Kamus Istilah Sederhana (Wajib Baca Semua Anggota)](#1-kamus-istilah-sederhana-wajib-baca-semua-anggota)
2. [Arsitektur Kerja Paralel: 7 Jalur Seimbang & Peta Anti-Bentrok File](#2-arsitektur-kerja-paralel-7-jalur-seimbang--peta-anti-bentrok-file)
3. [Panduan Git Kerja Paralel untuk Pemula (Langkah demi Langkah)](#3-panduan-git-kerja-paralel-untuk-pemula-langkah-demi-langkah)
4. [Protokol Sprint Anotasi 7 Orang di Google Sheets (Hari 3–5)](#4-protokol-sprint-anotasi-7-orang-di-google-sheets-hari-35)
5. [Rencana Kerja Detail — Tahap 0 (Hari 1 s.d. Hari 14)](#5-rencana-kerja-detail--tahap-0-hari-1-sd-hari-14)
6. [Gerbang Evaluasi Hari ke-14 & Skenario 2 Jalur (Hari 15–18)](#6-gerbang-evaluasi-hari-ke-14--skenario-2-jalur-hari-1518)
7. [Rencana Finalisasi: UAT Nyata, Laporan 6 MK & Demo (Hari 19–21)](#7-rencana-finalisasi-uat-nyata-laporan-6-mk--demo-hari-1921)
8. [Template Prompt AI Coding Assistant & Ritual Standup 10 Menit](#8-template-prompt-ai-coding-assistant--ritual-standup-10-menit)

---

## 1. Kamus Istilah Sederhana (Wajib Baca Semua Anggota)

Agar seluruh 7 anggota tim memahami setiap langkah di dokumen ini tanpa kebingungan istilah teknis:

| Istilah | Arti Sederhana dalam Bahasa Sehari-hari |
|---|---|
| **Monorepo** | Semua kode (Backend, Frontend, ML, Dokumentasi) ditaruh di **1 repositori GitHub** yang sama, dipisah dalam folder berbeda (`backend/`, `frontend/`, `ml/`, `docs/`). |
| **Kontrak API (`openapi.yaml`)** | "Perjanjian tertulis" antara Frontend dan Backend tentang bentuk data yang dikirim dan diterima. Jika perjanjiannya dikunci di Hari 2, kedua pihak bisa kerja paralel tanpa salah paham. |
| **Mock / Stub / Dummy** | **Data atau fungsi tiruan sementara**. Contoh: sambil menunggu model SVM asli selesai dilatih di Hari 8, Backend memakai `DummySentimentPredictor` (mengembalikan skor contoh) dan Frontend memakai `mockData.ts` (JSON contoh) agar tampilan grafik sudah bisa dibuat sejak Hari 3. |
| **Branch & Pull Request (PR)** | **Branch** = ruang kerja pribadi di Git agar kodingan kita tidak mengganggu teman lain. **Pull Request (PR)** = permintaan menggabungkan hasil kerja kita ke cabang utama (`main`) setelah dicek otomatis oleh CI. |
| **Merge Conflict** | Bentrok kode karena 2 orang mengubah baris yang sama di file yang sama. Di rencana ini kita cegah dengan aturan **"1 Folder/File = 1 Jalur Pemilik"**. |
| **CI (Continuous Integration)** | Robot otomatis di GitHub (GitHub Actions) yang setiap kali ada kode baru masuk akan langsung menjalankan tes (`pytest` & build Next.js) untuk memastikan tidak ada fitur yang rusak. |
| **Anotasi & Cohen's Kappa** | **Anotasi** = membaca kalimat berita lalu memberi label Positif / Netral / Negatif. **Cohen's Kappa** = skor kekompakan antara 2 orang pelabel (target ≥ `0,61` artinya tim kompak dan aturannya jelas). |
| **Anti-SSRF** | Pagar keamanan agar pengguna jahat tidak bisa memasukkan alamat rahasia server (seperti `127.0.0.1` atau `localhost`) ke kolom URL berita. |
| **Atomic Reserve / Commit** | Cara memotong kredit dengan aman: saat pengguna klik "Analisis", 1 kredit **ditahan dulu** (`reserve`). Jika sukses baru **dipotong** (`commit`); jika gagal langsung **dikembalikan** (`release`). |
| **Static Export** | Cara membangun web Next.js menjadi file HTML/CSS/JS statis murni agar bisa dipasang gratis di Cloudflare Pages tanpa server khusus. |
| **Gerbang Hari ke-14** | Rapat pengecekan di akhir Hari 14: tim memeriksa 7 syarat wajib Tahap 0. Hanya jika semua hijau baru boleh menambah fitur bonus di Hari 15–18. |
| **UAT & SUS** | **UAT** (*User Acceptance Testing*) = meminta pengguna nyata/mitra mencoba aplikasi kita. **SUS** = kuesioner 10 pertanyaan standar untuk mengukur kemudahan pakai (target skor ≥ `70`). |

---

## 2. Arsitektur Kerja Paralel: 7 Jalur Seimbang & Peta Anti-Bentrok File

### 2.1 Mengapa 7 Orang Bisa Kerja Bersamaan Tanpa Saling Tunggu?

Kunci paralelisme ada pada **4 Titik Sinkronisasi (*Sync Checkpoints*)**:

```mermaid
flowchart LR
    subgraph W0["Hari 1-2: Kunci Kontrak & Tiruan"]
        CP1(("CHECKPOINT 1\nAkhir Hari 2:\nopenapi.yaml +\nDummy Model +\nMock JSON +\nDB Supabase"))
    end

    subgraph W1["Hari 3-5: 7 Jalur Paralel + Anotasi"]
        J1["J1: Legal, Harga, Riwayat UI"]
        J2["J2: Data Berita + NLP"]
        J3["J3: Rumus AG-3 + K7"]
        J4["J4: Scraper 8 Lapis + Anti-SSRF"]
        J5["J5: Auth JWT + Kredit + Rate Limit"]
        J6["J6: Form + 8 Chart K1-K8 (Mock)"]
        J7["J7: Test Fixtures + SSRF Tests"]
        CP2(("CHECKPOINT 2\nAkhir Hari 5:\nDataset Selesai\n(Kappa >= 0.61)"))
    end

    subgraph W2["Hari 6-9: Model SVM + Integrasi"]
        CP3(("CHECKPOINT 3\nAkhir Hari 9:\nINTEGRASI BESAR\nSVM Asli + API Asli\n+ UI Asli Nyambung"))
    end

    subgraph W3["Hari 10-14: Deploy Rp0 & Uji"]
        CP4(("CHECKPOINT 4\nAkhir Hari 14:\nGERBANG UPGRADE\nTahap 0 100% Hijau"))
    end

    CP1 --> J1 & J2 & J3 & J4 & J5 & J6 & J7
    J1 & J2 & J3 & J4 & J5 & J6 & J7 --> CP2
    CP2 --> CP3 --> CP4
```

### 2.2 Pembagian 7 Jalur Tugas Seimbang (Beban ±3–4 Jam/Hari per Orang)

Karena tim bersifat generalis, **pilihlah 1 jalur per orang di Hari 1** (tidak perlu ahli duluan—setiap tugas di Bagian 5 punya langkah kerja jelas dan siap dibantu AI coding assistant). Halaman Frontend sengaja dibagi antara **Jalur 1** (halaman sederhana) dan **Jalur 6** (halaman grafik inti) agar tidak menumpuk di satu orang.

| Jalur | Nama Jalur & Fokus Utama | Zona File Milik Eksklusif (Hanya Jalur Ini yang Mengubah) |
|---|---|---|
| **Jalur 1** | **Kontrak API, Halaman Web Operasional (Legal, Harga, Riwayat, QRIS) & Kemitraan** | `docs/openapi.yaml`, `docs/panduan-anotasi-v1.md`, `docs/uat/`, `frontend/src/app/terms/`, `frontend/src/app/privacy/`, `frontend/src/app/refund/`, `frontend/src/app/pricing/`, `frontend/src/app/history/`, `frontend/src/app/orders/` |
| **Jalur 2** | **Pengumpulan Data Berita, Pengelola Anotasi & Pipeline Preprocessing NLP** | `ml/data/`, `backend/app/nlp/`, `backend/app/scraper/language.py`, `docs/datasheet.md` |
| **Jalur 3** | **Model Linear SVM, Eksperimen E1–E5, Mesin Analisis (K1–K8) & Benchmark** | `ml/notebooks/`, `ml/train_svm.py`, `ml/benchmarks/`, `backend/app/ml/`, `backend/app/analysis/`, `backend/artifacts/svm/`, `docs/model-card.md` |
| **Jalur 4** | **Backend Inti: Validasi URL 8 Lapis, Scraper `trafilatura` & Endpoint `/v1/analyses`** | `backend/app/scraper/` (selain `language.py`), `backend/app/api/v1/health.py`, `backend/app/api/v1/analyses.py`, `backend/app/schemas/`, `backend/app/core/errors.py`, `docs/examples/` |
| **Jalur 5** | **Backend Sistem: Database Supabase, Auth JWT, Kredit Atomik, QRIS & Partner API** | `backend/alembic/`, `backend/app/db/`, `backend/app/core/security.py`, `backend/app/billing/`, `backend/app/api/v1/usage.py`, `backend/app/api/web/`, `backend/app/api/admin/`, `backend/app/api/internal/` |
| **Jalur 6** | **Frontend Inti: Setup Next.js, Login, Form Analisis, 8 Chart (K1–K8), Partner & Admin UI** | `frontend/next.config.mjs`, `frontend/src/lib/`, `frontend/src/hooks/`, `frontend/src/app/page.tsx`, `frontend/src/app/auth/`, `frontend/src/app/analyses/`, `frontend/src/app/developer/`, `frontend/src/app/admin/`, `frontend/src/components/` |
| **Jalur 7** | **QA Automation, Security Test (SSRF/Konkurensi), Postman/Newman & DevOps Rp0** | `backend/Dockerfile`, `backend/tests/`, `.github/workflows/`, `docs/postman/`, `docs/test-plan.md`, `tests/contract/` |

> [!IMPORTANT]
> **Aturan File Bersama (*Shared Files*)**: Hanya ada 4 file yang dipakai lintas jalur: `backend/app/main.py` (penjaga: **Jalur 4**), `backend/app/core/config.py` (penjaga: **Jalur 5**), `frontend/src/app/layout.tsx` (penjaga: **Jalur 6**), dan `docs/openapi.yaml` (penjaga: **Jalur 1**). Jika jalur lain butuh menambah baris (misal mendaftarkan router baru atau menu navigasi), cukup buat file modul sendiri lalu minta penjaga file atau buat PR kecil terpisah berdurasi 5 menit.

---

## 3. Panduan Git Kerja Paralel untuk Pemula (Langkah demi Langkah)

### 3.1 Setup Awal Hari ke-1 (Dilakukan 1 Kali oleh Jalur 7, lalu di-clone Semua Anggota)

1. Buat 1 repo GitHub baru bernama `kabarindong`, aktifkan **GitHub Projects** (kolom: `Todo`, `In Progress`, `In Review`, `Done`), dan aktifkan proteksi branch `main` (tidak boleh `git push` langsung ke `main`, wajib lewat Pull Request).
2. Buat folder awal `backend/`, `frontend/`, `ml/`, `docs/`, `tests/`, `.github/workflows/`, serta file `.gitignore` (abaikan `.env`, `.venv/`, `node_modules/`, `.next/`, `out/`, `__pycache__/`).
3. Semua 7 anggota melakukan `git clone <url-repo>` di laptop masing-masing.

### 3.2 Rutinitas Harian 6 Langkah (Wajib Diikuti Setiap Memulai & Mengakhiri Tugas)

```bash
# LANGKAH 1: Pindah ke cabang utama dan tarik kode terbaru teman-teman
git checkout main
git pull origin main

# LANGKAH 2: Buat cabang kerja pribadi sesuai ID tugas (JANGAN coding di main!)
# Contoh untuk Tugas T13 di Jalur 4:
git checkout -b feat/j4-t13-url-validator

# LANGKAH 3: Kerjakan kode HANYA di folder milik jalur Anda, lalu jalankan tes lokal
# (Lihat perintah verifikasi pada masing-masing tugas di Bagian 5)

# LANGKAH 4: Cek file apa saja yang berubah (pastikan .env TIDAK ikut!)
git status

# LANGKAH 5: Simpan (commit) dan kirim (push) ke GitHub
git add <file-yang-dikerjakan>
git commit -m "feat(j4): implementasi validasi URL lapis 1-5 anti-SSRF"
git push -u origin feat/j4-t13-url-validator

# LANGKAH 6: Buka GitHub -> klik tombol "Compare & pull request" -> tunggu centang hijau CI -> minta 1 teman klik Approve & Merge!
```

### 3.3 Jika Muncul Pesan "Merge Conflict" (Jangan Panik!)

```bash
# Tarik perubahan terbaru dari main ke cabang pribadi Anda
git fetch origin
git merge origin/main
# Buka file yang bertanda konflik (<<<<<<<, =======, >>>>>>>) di VS Code,
# pilih bagian yang benar (atau tekan tombol "Accept Both Changes" bila hanya beda baris import/router),
# simpan file, lalu:
git add .
git commit -m "chore: selesaikan konflik dengan main"
git push
```

---

## 4. Protokol Sprint Anotasi 7 Orang di Google Sheets (Hari 3–5)

Agar dataset berita selesai dalam **3 hari** tanpa menghentikan coding jalur masing-masing, **seluruh 7 anggota meluangkan 1,5 jam/hari** (total ±31,5 jam-orang untuk ±4.500 keputusan label — sangat cukup!).

### 4.1 Struktur 4 Tab di Google Sheets (`Dataset Anotasi Kabarindong`)

Disiapkan oleh **Jalur 1** (aturan) dan **Jalur 2** (isi data hasil deduplikasi MinHash & *pre-labeling*):

| Nama Tab | Isi Data | Aturan Pengisian |
|---|---|---|
| **1. Panduan & Contoh** | Ringkasan definisi **Polaritas Peristiwa**, 20 aturan `R1–R20`, dan 40 contoh dari [jawaban-analisis-lanjutan-pjbl.md](jawaban-analisis-lanjutan-pjbl.md#L1040-L1211) | Dibaca bersama saat sesi kalibrasi 30 menit di awal Hari 3 |
| **2. Kalibrasi (100 Kalimat)** | 100 kalimat berita acak lintas kategori + kolom `label_A1` s.d. `label_A7` (pakai *Data Validation Dropdown*: `POSITIF`, `NEGATIF`, `NETRAL`, `BUANG`) | **Semua 7 orang** melabeli 100 kalimat yang sama secara mandiri (tanpa melihat kolom teman). Jalur 2 hitung Kappa; bahas kalimat yang beda sampai **Kappa ≥ 0,61** |
| **3. Train & Val (2.500 Kalimat)** | Kolom: `sentence_id`, `article_id`, `url`, `portal`, `category`, `position`, `title_context`, `raw_text`, `prelabel_auto`, `assigned_to`, `gold_label`, `confidence (1-3)`, `notes` | Dibagi rata **~360 kalimat/orang** (±120 kalimat/hari). Verifikasi/koreksi saran `prelabel_auto` (~250 kalimat/jam → ~30 menit/hari!) |
| **4. Test Set (600 Kalimat) + Artikel (160 Artikel)** | **Tanpa kolom `prelabel_auto`** (wajib buta agar hasil evaluasi jujur!). Setiap baris punya `anotator_1` & `anotator_2` berbeda orang | Tiap anggota melabeli **~170 kalimat test** (pasangan 2 orang) + **~45 artikel** (~45 menit/hari). Konflik diputuskan oleh **Anotator ke-3 (Jalur 1 / Jalur 2)** |

> [!CAUTION]
> **Aturan Emas Google Sheets**: Jangan pernah menghapus atau mengubah kolom `raw_text` (kalimat mentah asli) dan `article_id`. Kolom `raw_text` ini yang nanti membuat proyek bisa langsung naik ke **IndoBERT (Upgrade 3)** tanpa anotasi ulang!

---

## 5. Rencana Kerja Detail — Tahap 0 (Hari 1 s.d. Hari 14)

Setiap tugas di bawah dirancang untuk beban **3–4 jam/hari per jalur**. Salin ID tugas Tahap 0 (`T01`–`T32`) serta tugas fase lanjutan (`T33A/B`–`T47`) langsung menjadi **GitHub Issues** agar progres seluruh tim terlihat transparan.

---

### GELOMBANG 0 (HARI 1–2): Fondasi, Konfirmasi Dosen, Kontrak & Data Tiruan

> **Tujuan Gelombang 0 (Checkpoint 1 — Akhir Hari 2):** Seluruh akun Rp0 aktif, dosen menyetujui strategi SVM-First + QRIS manual, *smoke-test* HF Spaces lulus, kontrak `openapi.yaml` + DB 14 tabel + `DummySentimentPredictor` + `mockData.ts` sudah ter-merge di `main` sehingga **Hari 3 semua 7 jalur bisa berlari penuh tanpa saling tunggu**.

#### `T01` — Konfirmasi Dosen, Proposal Mitra & Setup GitHub Projects
- **Jalur**: Jalur 1 · **Hari**: 1 · **Estimasi**: 3,5 jam · **Syarat Mulai**: Tidak ada
- **File Target**: `docs/panduan-anotasi-v1.md`, `docs/keputusan-kickoff.md`
- **Langkah Kerja**:
  1. Konfirmasi tertulis ke dosen (Pengenalan Pola, NLP, Desain API) mengenai strategi **SVM-First**, **QRIS manual**, **hosting Rp0**, dan standar dokumen 6 MK (menutup `OQ-01`).
  2. Tetapkan tanggal kalender Hari 1–21, catat nama 7 anggota pada 7 jalur, sepakati daftar harga final paket kredit sekali beli (Web & API) + 1 penanggung jawab rekening QRIS UMI (menutup `OQ-03`, `OQ-04`).
  3. Salin Panduan Anotasi v1.0 Tugas 1 (R1–R20 + 40 contoh) dari [jawaban-analisis-lanjutan-pjbl.md](jawaban-analisis-lanjutan-pjbl.md#L1040-L1211) ke `docs/panduan-anotasi-v1.md`.
  4. Buat seluruh GitHub Issues (`T01`–`T32` untuk Tahap 0 dan `T40`–`T47` untuk UAT/Laporan) di papan GitHub Projects dan kirim proposal 2 halaman ke kandidat mitra UAT (Humas kampus, Prodi Ilmu Komunikasi, LPM, Diskominfo — menutup `OQ-02`).
- **Kriteria Selesai (DoD)**: Berita acara persetujuan dosen/tim tercatat di `docs/keputusan-kickoff.md`; `docs/panduan-anotasi-v1.md` ter-merge; seluruh 40 issue awal (Tahap 0 + Finalisasi) tampil di GitHub Projects.

#### `T02` — Kunci Kontrak API (`docs/openapi.yaml`)
- **Jalur**: Jalur 1 · **Hari**: 2 · **Estimasi**: 3,5 jam · **Syarat Mulai**: `T01`
- **File Target**: `docs/openapi.yaml`
- **Langkah Kerja**:
  1. Tulis spesifikasi **OpenAPI 3.1** lengkap sesuai [TRD-kabarindong.md §5](TRD-kabarindong.md#L626-L768) mencakup seluruh endpoint `/v1/*` (`health`, `analyses`, `analyses/text`, `analyses` list, `analyses/{id}`, `usage`), `/me`, `/plans`, `/orders/*`, `/partner/*`, dan `/admin/*`.
  2. Sertakan skema respons 8 konten inti K1–K8 (`net_tone`, `intensity`, `mixed`, `low_confidence`, `text_snippet` ≤ 240 char, `lexical.sufficient_sentences`), header `X-API-Key` / `X-RateLimit-*` / `X-Quota-Remaining`, dan skema error RFC 7807 (17 kode error).
  3. Bagikan ke Jalur 4, 5, 6, 7 untuk review cepat 15 menit.
- **Kriteria Selesai (DoD)**: File `docs/openapi.yaml` lolos validasi sintaks (mis. di Swagger Editor / `npx @redocly/cli lint docs/openapi.yaml`) dan ter-merge ke `main`.

#### `T03` — Unduh Korpus Berita, Cek Lisensi & Skrip Deduplikasi MinHash
- **Jalur**: Jalur 2 · **Hari**: 1 · **Estimasi**: 3,5 jam · **Syarat Mulai**: Tidak ada
- **File Target**: `ml/data/collect_corpus.py`, `ml/data/dedup_minhash.py`, `ml/data/licenses.md`
- **Langkah Kerja**:
  1. Periksa lisensi dataset SmSA (IndoNLU), NusaX-ID, `indonesian-nlp/id_newspapers_2018`, dan `iqballx/indonesian_news_datasets` lalu catat di `ml/data/licenses.md` (menutup `OQ-08`).
  2. Tulis skrip Python untuk mengambil sampel bertingkat lintas 7 kelompok kategori berita (Politik 20%, Ekonomi 15%, Hukum 15%, Bencana/Lingkungan/Kesehatan 15%, Pendidikan 10%, Olahraga 10%, Teknologi/Internasional 15%) + 150–300 artikel terbaru via RSS resmi portal berita Indonesia.
  3. Tulis skrip pemecah kalimat awal dan deduplikasi **MinHash LSH** (`datasketch`) untuk membuang artikel/kalimat sindikasi ganda agar tidak bocor antara train dan test.
- **Kriteria Selesai (DoD)**: `python ml/data/collect_corpus.py` menghasilkan file `ml/data/raw_candidates.csv` berisi ≥ 4.000 kalimat unik dengan kolom `article_id`, `url`, `portal`, `category`, `position`, `title_context`, `raw_text` yang belum diubah/di-stem.

#### `T04` — Pre-Labeling Otomatis & Isi Google Sheets Anotasi (4 Tab)
- **Jalur**: Jalur 2 · **Hari**: 2 · **Estimasi**: 3,5 jam · **Syarat Mulai**: `T03`
- **File Target**: `ml/data/prelabel_to_sheets.py`
- **Langkah Kerja**:
  1. Bagi kandidat kalimat secara terpisah berdasarkan `article_id`: **100 kalimat Kalibrasi**, **2.500 kalimat Train/Val**, **600 kalimat Test Set**, serta **160 artikel utuh** (untuk evaluasi tingkat artikel).
  2. Jalankan *pre-labeling* otomatis (kombinasi leksikon InSet + model sentimen publik Hugging Face) **HANYA pada 2.500 kalimat Train/Val** (JANGAN pada Test Set agar tidak bias!).
  3. Ekspor CSV dan impor ke **4 Tab Google Sheets** sesuai [Bagian 4.1](#41-struktur-4-tab-di-google-sheets-dataset-anotasi-kabarindong), tambahkan *dropdown* validasi label, lalu bagikan link edit ke seluruh 7 anggota tim.
- **Kriteria Selesai (DoD)**: Seluruh 7 anggota bisa membuka Google Sheets dan melihat jatah baris masing-masing siap dilabeli mulai pagi Hari 3.

#### `T05` — Antarmuka `SentimentPredictor`, Hybrid Loader & `DummySentimentPredictor`
- **Jalur**: Jalur 3 · **Hari**: 1–2 · **Estimasi**: 6 jam (3 jam/hari) · **Syarat Mulai**: Repo awal `T09` (Hari 1 pagi)
- **File Target**: `backend/app/ml/predictor.py`, `backend/app/ml/dummy_predictor.py`, `backend/app/ml/loader.py`, `backend/app/ml/__init__.py`
- **Langkah Kerja**:
  1. Implementasikan kelas abstrak `SentimentPredictor` beserta dataclass `SentencePrediction`, `TermContribution`, dan `ArticleExplainability` persis sesuai [TRD-kabarindong.md §8.2](TRD-kabarindong.md#L938-L976).
  2. Buat **`DummySentimentPredictor`** yang secara deterministik (berdasarkan kata kunci sederhana seperti `"naik"`, `"banjir"`, `"berhasil"`, `"aman"`) menghasilkan probabilitas 3 kelas valid, `score`, `margins`, dan `top_terms` sehingga Jalur 4 & 6 bisa langsung menguji seluruh API sejak Hari 3!
  3. Buat `loader.py` dengan factory `load_predictor()` yang membaca env `MODEL_BACKEND` (`dummy` | `svm` | `indobert`) dan `MODEL_SOURCE` (`local` | `hf_hub`) lengkap dengan fungsi verifikasi checksum SHA-256.
- **Kriteria Selesai (DoD)**: `uv run pytest backend/tests/unit/test_dummy_predictor.py` lulus; `MODEL_BACKEND=dummy` mengembalikan output sesuai kontrak tanpa butuh file `.joblib`.

#### `T06` — Kerangka Backend FastAPI, Logging JSON, RFC 7807 & Skema Pydantic
- **Jalur**: Jalur 4 · **Hari**: 1–2 · **Estimasi**: 7 jam (3,5 jam/hari) · **Syarat Mulai**: Repo awal `T09`, sinkron dengan `T02`
- **File Target**: `backend/pyproject.toml`, `backend/app/main.py`, `backend/app/core/logging.py`, `backend/app/core/errors.py`, `backend/app/schemas/analysis.py`, `backend/app/schemas/common.py`
- **Langkah Kerja**:
  1. Inisialisasi `backend/pyproject.toml` memakai `uv` (FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2, `psycopg[binary]`, Alembic, `httpx`, `trafilatura`, `lingua-language-detector`, `Sastrawi`, `scikit-learn`, `joblib`, `PyJWT`, `pytest`, `pytest-cov`, `ruff`) lalu ekspor `backend/requirements.txt`.
  2. Bangun `app/main.py` dengan `lifespan` (load predictor saat startup), middleware `X-Request-Id` + structured JSON logging (tanpa mencatat rahasia/teks penuh), CORS dari `CORS_ALLOWED_ORIGINS`, dan global exception handler **RFC 7807 (`application/problem+json`)** berisi seluruh 17 kode error.
  3. Tulis seluruh skema Pydantic v2 di `app/schemas/` sesuai `docs/openapi.yaml`.
- **Kriteria Selesai (DoD)**: `uv run uvicorn app.main:app --port 7860` berjalan lokal; `/docs` (Swagger UI) & `/redoc` terbuka rapi; error contoh mengembalikan `application/problem+json` lengkap dengan `"credit_charged": false`.

#### `T07` — Setup Supabase, Migrasi Alembic 14 Tabel, Trigger 3 Kredit & RLS Deny-All
- **Jalur**: Jalur 5 · **Hari**: 1–2 · **Estimasi**: 7 jam (3,5 jam/hari) · **Syarat Mulai**: `T06` (`pyproject.toml`), keputusan harga `T01`
- **File Target**: `backend/alembic.ini`, `backend/alembic/env.py`, `backend/alembic/versions/0001_initial_schema.py`, `backend/app/core/config.py`, `backend/app/db/session.py`, `backend/app/db/models.py`, `backend/app/db/seed.py`
- **Langkah Kerja**:
  1. Buat proyek gratis **Supabase** (aktifkan Google OAuth & verifikasi Email di Supabase Auth; buat 2 bucket Storage privat: `qris-assets` dan `payment-proofs`; unggah gambar QRIS statis UMI ke `qris-assets`).
  2. Implementasikan `app/core/config.py` (25 env vars + Feature Flags) dan `app/db/session.py` (Supavisor port `6543`, `prepare_threshold=None`, `pool_pre_ping=True`).
  3. Tulis migrasi `0001_initial_schema.py` berdasarkan DDL **14 tabel**, partial unique index `uq_orders_active_payable_amount`, **Trigger `trg_auth_user_verified`** (auto-provision `public.users` + 3 kredit gratis), dan **RLS deny-all** di [TRD-kabarindong.md §4](TRD-kabarindong.md#L307-L625).
  4. Jalankan `alembic upgrade head` via `DATABASE_MIGRATION_URL` (port `5432`) dan jalankan `seed.py` untuk mengisi tabel `plans` (paket Web sekali beli & paket API) serta mempromosikan akun admin tim.
- **Kriteria Selesai (DoD)**: 14 tabel muncul di Supabase Table Editor; daftar 1 akun email uji + verifikasi email otomatis memunculkan baris di `public.users` (`credit_balance = 3`) & `credit_transactions` (`+3`); query anon PostgREST ditolak RLS.

#### `T08` — Setup Frontend Next.js Static Export, Supabase Auth, Layout & `mockData.ts`
- **Jalur**: Jalur 6 · **Hari**: 1–2 · **Estimasi**: 7 jam (3,5 jam/hari) · **Syarat Mulai**: `T02` (skema JSON), Supabase keys dari `T07`
- **File Target**: `frontend/package.json`, `frontend/next.config.mjs`, `frontend/src/lib/supabase.ts`, `frontend/src/lib/apiClient.ts`, `frontend/src/lib/types.ts`, `frontend/src/lib/mockData.ts`, `frontend/src/hooks/useAuth.ts`, `frontend/src/hooks/useHealthWarmup.ts`, `frontend/src/app/layout.tsx`, `frontend/src/app/auth/callback/page.tsx`, `frontend/src/components/Navbar.tsx`, `frontend/src/components/ColdStartBanner.tsx`
- **Langkah Kerja**:
  1. Inisialisasi Next.js App Router + TypeScript + Tailwind CSS memakai `pnpm`; pasang `recharts`, `wordcloud`, `@supabase/supabase-js`, `lucide-react`; konfigurasi `next.config.mjs` (`output: 'export'`, `trailingSlash: true`, `images: { unoptimized: true }`).
  2. Bangun alur login/register Google OAuth & Email PKCE via Supabase Auth + halaman `/auth/callback/`.
  3. Bangun `apiClient.ts` (otomatis sisipkan `Authorization: Bearer <token>`, tangani RFC 7807) + `ColdStartBanner.tsx` (ping `GET /v1/health` saat halaman dibuka).
  4. Buat `lib/mockData.ts` berisi 2 contoh JSON lengkap `POST /v1/analyses` (1 contoh cukup kalimat ≥ 3, 1 contoh `< 3` kalimat untuk uji *empty state*) + contoh daftar riwayat & pesanan QRIS agar **Jalur 1 & Jalur 6** bisa membangun seluruh UI secara paralel mulai Hari 3!
- **Kriteria Selesai (DoD)**: `pnpm run build` sukses menghasilkan folder `frontend/out/` tanpa error; login Google/Email berjalan lokal di `http://localhost:3000`.

#### `T09` — Setup Monorepo, Smoke-Test Docker HF Spaces, Cloudflare Pages & CI Dasar
- **Jalur**: Jalur 7 · **Hari**: 1–2 · **Estimasi**: 7 jam (3,5 jam/hari) · **Syarat Mulai**: Tidak ada (paling awal Hari 1 pagi!)
- **File Target**: `.gitignore`, `backend/Dockerfile`, `.github/workflows/ci.yml`, `.github/workflows/maintenance-cron.yml`, `backend/tests/fixtures/html/*`
- **Langkah Kerja**:
  1. **Hari 1 Pagi (Prioritas #1)**: Buat struktur folder monorepo awal + proteksi branch `main` di GitHub agar seluruh 6 jalur lain bisa langsung `git clone`.
  2. **Smoke-Test Wajib Hari 1 (`OQ-07`)**: Buat akun & 1 Docker Space kosong di **Hugging Face Spaces**, deploy `backend/Dockerfile` minimal (port `7860`, non-root UID `1000`) untuk membuktikan akun gratis bisa menjalankan Docker Space. *Jika dibatasi, langsung aktifkan Plan B (Render/Koyeb) hari ini juga!*
  3. Hubungkan folder `frontend/` ke **Cloudflare Pages** (`pnpm install --frozen-lockfile && pnpm run build`, output `out`).
  4. Pasang `.github/workflows/ci.yml` (`ruff`, `pytest`, `pnpm run build`) dan `.github/workflows/maintenance-cron.yml`, serta simpan **8–10 file HTML *fixture*** offline di `backend/tests/fixtures/html/` (artikel Detik/Kompas valid, halaman beranda, halaman video, halaman paywall, halaman Bahasa Inggris, halaman < 100 kata).
- **Kriteria Selesai (DoD)**: URL publik HF Spaces (atau Plan B) menjawab `200 OK` pada `/v1/health`; URL `*.pages.dev` aktif; CI GitHub Actions berjalan hijau di PR pertama.

---

### GELOMBANG 1 (HARI 3–5): Kerja Paralel Penuh 7 Jalur + Sprint Anotasi Google Sheets

> **Ritual Khusus Hari 3–5**: Setiap hari seluruh 7 anggota meluangkan **1,5 jam untuk anotasi di Google Sheets** (Hari 3 pagi: kalibrasi 100 kalimat + rapat 30 menit hingga Kappa ≥ 0,61; Hari 3 sore–Hari 5: verifikasi jatah 360 kalimat Train/Val + 170 kalimat Test Set + 45 artikel per orang) dan **2–2,5 jam untuk tugas jalur masing-masing** di bawah ini!
>
> **Tujuan Gelombang 1 (Checkpoint 2 — Akhir Hari 5):** Dataset berita final beres (Kappa ≥ 0,61, teks mentah aman), seluruh blok bangunan backend & frontend berjalan lokal secara paralel memakai `DummySentimentPredictor` dan `mockData.ts`.

#### `T10` — Pimpin Kalibrasi Anotasi + Bangun Halaman Legal, Harga & Riwayat UI (Mock)
- **Jalur**: Jalur 1 · **Hari**: 3–5 · **Estimasi**: 6,5 jam coding + 4,5 jam anotasi · **Syarat Mulai**: `T08` (`Navbar`, `mockData.ts`)
- **File Target**: `frontend/src/app/terms/page.tsx`, `frontend/src/app/privacy/page.tsx`, `frontend/src/app/refund/page.tsx`, `frontend/src/app/pricing/page.tsx`, `frontend/src/app/history/page.tsx`
- **Langkah Kerja**:
  1. Pimpin rapat kalibrasi 100 kalimat di Hari 3, catat keputusan aturan tambahan di Log Keputusan `docs/panduan-anotasi-v1.md`, dan adjudikasi kalimat konflik di Hari 5.
  2. Buat 3 halaman legal berbahasa Indonesia jelas: `/terms` (proyek akademik tanpa SLA, aturan kredit, definisi sentimen), `/privacy` (UU PDP No. 27/2022, retensi TTL 24 jam, cuplikan privat), `/refund`.
  3. Buat halaman `/pricing` (paket kredit sekali beli B2C & info akses Partner API *by approval* — tanpa mencantumkan fitur Upgrade!).
  4. Buat **Halaman Riwayat Analisis (`/history`)** memakai `mockData.ts`: tabel/kartu responsif, filter label (`Semua | Positif | Netral | Negatif`), input cari judul/portal, paginasi, dan tombol **"Lihat Detail"** mengarah ke `/analyses/detail/?id=...`.
- **Kriteria Selesai (DoD)**: `pnpm run build` lulus; ke-5 halaman tampil rapi di lebar 360px & 1280px.

#### `T11` — Hitung Kappa, Finalisasi Dataset Mentah & Bangun Modul NLP + `lingua-py`
- **Jalur**: Jalur 2 · **Hari**: 3–5 · **Estimasi**: 7 jam coding + 4,5 jam anotasi · **Syarat Mulai**: `T04`, `T06`
- **File Target**: `ml/data/compute_kappa_and_split.py`, `backend/app/nlp/segmenter.py`, `backend/app/nlp/preprocess.py`, `backend/app/nlp/resources/*`, `backend/app/scraper/language.py`
- **Langkah Kerja**:
  1. Tulis skrip `compute_kappa_and_split.py` untuk menghitung **Cohen's Kappa** putaran kalibrasi (Hari 3) dan Test Set final (Hari 5, target ≥ `0,61`), lalu ekspor dataset bersih `train.csv`, `val.csv`, `test_news.csv`, dan `articles_eval.csv` (split ketat berbasis `article_id`, **teks mentah asli terjaga**).
  2. Implementasikan `nlp/segmenter.py` (tangani singkatan `dr.`, `H.`, `No.`, `Rp2,5`, `1.500`; indeks 0 selalu judul).
  3. Implementasikan `nlp/preprocess.py`: `preprocess_for_svm()` (hapus stopword **kecuali negasi**, kamus kata tidak baku, Sastrawi `@lru_cache(maxsize=50_000)`) dan `preprocess_for_viz()` (stopword domain berita + pengelompokan stem → tampilkan bentuk kata asli tersering).
  4. Implementasikan `scraper/language.py` memakai **`lingua-py`** (mengecualikan Bahasa Melayu sesuai [TRD-kabarindong.md §7.2](TRD-kabarindong.md#L878-L900)).
- **Kriteria Selesai (DoD)**: Dataset final tersimpan dengan Kappa ≥ 0,61; unit test `nlp` lulus (contoh: `"tidak baik"` tetap utuh, `"dr. Budi"` tidak terpotong, berita formal terdeteksi Indonesia).

#### `T12` — Bangun Mesin Analisis (Net Tone AG-3, K7 Min-Heap & Orkestrator Pipeline)
- **Jalur**: Jalur 3 · **Hari**: 3–5 · **Estimasi**: 7 jam coding + 4,5 jam anotasi · **Syarat Mulai**: `T05`, sinkron kontrak `nlp/` dengan `T11`
- **File Target**: `backend/app/analysis/aggregator.py`, `backend/app/analysis/lexical.py`, `backend/app/analysis/pipeline.py`
- **Langkah Kerja**:
  1. Implementasikan `analysis/aggregator.py` sesuai rumus resmi **Net Tone AG-3 (v2 §8.3)** di [TRD-kabarindong.md §8.3](TRD-kabarindong.md#L981-L1002): bobot $o_i = 1 - p_i(\text{neu})$, guard $\sum v_i \le 10^{-9} \to$ Netral, lencana `mixed` (≥ 30% pos & ≥ 30% neg), `low_confidence`, dan kalibrasi `confidence`.
  2. Implementasikan `analysis/lexical.py` (K7): pisahkan kalimat Positif vs Negatif, terapkan **ambang wajib ≥ 3 kalimat per kelas**, hitung Top 15 kata, Bigram, Trigram, dan data Wordcloud memakai `Counter` + `heapq.nlargest` ($O(V \log k)$).
  3. Implementasikan `analysis/pipeline.py` (`analyze_article()`) yang merangkai `segmenter` → `predictor` → `aggregator` → `lexical` → pemotongan `text_snippet` **≤ 240 karakter** → output JSON lengkap K1–K8 (independen dari FastAPI HTTP router!).
- **Kriteria Selesai (DoD)**: Unit test `test_aggregator.py` & `test_lexical.py` lulus 100%, termasuk edge case semua kalimat netral dan kelas dengan `< 3` kalimat.

#### `T13` — Bangun Validasi URL 8 Lapis, DNS-Pinned Anti-SSRF & Scraper `trafilatura`
- **Jalur**: Jalur 4 · **Hari**: 3–5 · **Estimasi**: 7 jam coding + 4,5 jam anotasi · **Syarat Mulai**: `T06`, `language.py` dari `T11`
- **File Target**: `backend/app/scraper/validator.py`, `backend/app/scraper/fetcher.py`, `backend/app/scraper/extractor.py`
- **Langkah Kerja**:
  1. Bangun `validator.py` (L1–L5): validasi panjang ≤ 2.048, auto-`https://`, skema/port 80/443, buang `utm_*`/`fbclid`/`gclid`, daftar blokir medsos/video/marketplace, dan `resolve_and_validate_public_ip()` menolak semua IP non-global.
  2. Bangun `fetcher.py` (L5–L6): `httpx.Client(follow_redirects=False)`, loop redirect manual maks. 5 hop (cek anti-SSRF di setiap hop + DNS pinning), streaming stop jika > 5 MB, connect timeout 5 dtk / read timeout 10 dtk, deteksi 403/CAPTCHA → `SOURCE_BLOCKED` (jangan diakali!).
  3. Bangun `extractor.py` (L7–L8): `trafilatura.bare_extraction()`, hapus boilerplate berita Indonesia, hitung skor deteksi artikel (tolak jika ≤ 2 → `NOT_AN_ARTICLE`), cek paywall (`PAYWALLED`), cek JS-only (`JS_REQUIRED`), validasi panjang seragam **100–10.000 kata** (`CONTENT_TOO_SHORT`), panggil `is_indonesian()` (`NOT_INDONESIAN`), dan ambil `<link rel="canonical">` untuk `url_hash`.
- **Kriteria Selesai (DoD)**: Seluruh 8–10 HTML *fixture* dari `T09` lulus uji ekstraksi & error code RFC 7807 yang tepat secara offline.

#### `T14` — Bangun Auth JWT Lokal, API Key SHA-256, Rate Limit Postgres & Kredit Atomik
- **Jalur**: Jalur 5 · **Hari**: 3–5 · **Estimasi**: 7 jam coding + 4,5 jam anotasi · **Syarat Mulai**: `T07`
- **File Target**: `backend/app/core/security.py`, `backend/app/api/deps.py`, `backend/app/billing/rate_limit.py`, `backend/app/billing/credits.py`
- **Langkah Kerja**:
  1. Bangun `core/security.py`: verifikasi JWT Supabase lokal (JWKS `ES256`/`RS256` dengan cache 1 jam + fallback `HS256`), fungsi pembuat API key `sk_test_`/`sk_live_` (256-bit `secrets.token_urlsafe(32)` + hash SHA-256), dan pengecekan domain email sekali pakai.
  2. Bangun `billing/rate_limit.py`: sliding window counter atomik berbasis `rate_limit_buckets` + pembangkit header `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`, dan `Retry-After`.
  3. Bangun `billing/credits.py`: lazy sweeper penahanan kredit `> 5 menit`, fungsi atomik `reserve_credit()`, `commit_credit()`, `release_credit()` dengan `credit_reservations` & `credit_transactions` sesuai [TRD-kabarindong.md §9.1](TRD-kabarindong.md#L1044-L1069), serta pemotongan kuota API atomik pada tabel `organizations`.
  4. Bangun `api/deps.py` yang menyatukan autentikasi dua kanal (Web JWT atau `X-API-Key`) menjadi objek `Principal`.
- **Kriteria Selesai (DoD)**: Unit & integration test untuk JWT valid/expired, API key aktif/revoked, rate limit 429, dan siklus *reserve → commit/release* semuanya hijau.

#### `T15` — Bangun Halaman Beranda (Form URL/Teks) & Halaman Hasil 8 Konten Inti K1–K8 (Mock)
- **Jalur**: Jalur 6 · **Hari**: 3–5 · **Estimasi**: 7 jam coding + 4,5 jam anotasi · **Syarat Mulai**: `T08` (`mockData.ts`)
- **File Target**: `frontend/src/app/page.tsx`, `frontend/src/app/analyses/detail/page.tsx`, `frontend/src/components/analysis/*`, `frontend/src/components/ErrorBannerWithFallback.tsx`
- **Langkah Kerja**:
  1. Bangun halaman Beranda `/` dengan 2 tab jelas: **Analisis URL** (validasi sintaks instan di browser sebelum kirim) dan **Input Teks Manual** (input judul + textarea isi + penghitung jumlah kata 100–10.000).
  2. Bangun `ErrorBannerWithFallback.tsx` (menampilkan pesan RFC 7807, badge *"Kredit tidak dipotong"*, dan tombol langsung pindah ke tab Input Teks Manual).
  3. Bangun halaman `/analyses/detail/?id=...` dengan **8 komponen terpisah K1–K8** membaca dari `mockData.ts`:
     - `SentimentHeroCard.tsx` (K1: label, ikon+warna WCAG AA, skor keyakinan, Net Tone, Intensitas, lencana *Campuran* & *Keyakinan Rendah* + tooltip penjelasan)
     - `DistributionChart.tsx` (K2: donut Recharts) & `SentimentFlowChart.tsx` (K3: line chart + garis nol)
     - `ExplainabilityChart.tsx` (K5: bar chart kata pemicu Positif vs Negatif) & `RepresentativeSentences.tsx` (K6: kartu kutipan)
     - `LexicalPanel.tsx` (K7: 2 kolom Wordcloud + tab Top 15/Bigram/Trigram + **empty state** jika `< 3` kalimat)
     - `StatsBar.tsx` (K8) & `HighlightedSentences.tsx` (K4: cuplikan ber-highlight privat + filter kelas + tautan artikel asli).
- **Kriteria Selesai (DoD)**: `pnpm run build` lulus; semua 8 konten K1–K8 dan *empty state* K7 tampil akurat di desktop & mobile menggunakan `mockData.ts`.

#### `T16` — Kerangka Test Suite (`conftest.py`), Test Plan & Security Test Anti-SSRF
- **Jalur**: Jalur 7 · **Hari**: 3–5 · **Estimasi**: 7 jam coding + 4,5 jam anotasi · **Syarat Mulai**: `T06`, `T09`, sinkron dengan `T13`
- **File Target**: `backend/tests/conftest.py`, `backend/tests/security/test_ssrf.py`, `backend/tests/security/test_idor_and_auth.py`, `docs/test-plan.md`
- **Langkah Kerja**:
  1. Tulis `docs/test-plan.md` mengacu standar ISO/IEC/IEEE 29119-3 (ruang lingkup, teknik *Equivalence Partitioning* & *Boundary Value Analysis*, kriteria lulus).
  2. Bangun `conftest.py` berisi fixture database uji Postgres, override auth uji, dan **server HTTP tiruan lokal** yang menyajikan file dari `fixtures/html/` (termasuk simulasi 404, 403 anti-bot, redirect ke `127.0.0.1`, redirect loop 6×, file PDF, respons > 5 MB, dan timeout lambat).
  3. Tulis `test_ssrf.py` (uji lengkap 15 kasus URL berbahaya) dan `test_idor_and_auth.py` (uji anti-IDOR, non-admin ditolak `403`, API key dicabut ditolak `401`).
- **Kriteria Selesai (DoD)**: `uv run pytest backend/tests/security/` hijau 100% di lokal dan GitHub Actions CI.

---

### GELOMBANG 2 (HARI 6–9): Training Model SVM (E1–E5), Fitur Lengkap & INTEGRASI BESAR

> **Tujuan Gelombang 2 (Checkpoint 3 — Akhir Hari 9 — HARI INTEGRASI BESAR):**
> 1. Model SVM asli (`model.joblib` + `metadata.json`) menggantikan `DummySentimentPredictor`.
> 2. Seluruh Frontend beralih dari `mockData.ts` ke Backend FastAPI asli.
> 3. Alur lengkap **Login → 3 kredit gratis → Analisis URL/Teks (K1–K8) → Riwayat (0 kredit) → QRIS → WA → Admin Approve → Partner API** berjalan utuh di lokal!

#### `T17` — Halaman Checkout QRIS (`/orders/detail`) & Sambungkan Riwayat/Harga ke API Asli
- **Jalur**: Jalur 1 · **Hari**: 6–9 · **Estimasi**: 12 jam (3 jam/hari) · **Syarat Mulai**: `T10`, endpoint `/orders` & `/v1/analyses` dari `T20`–`T21`
- **File Target**: `frontend/src/app/orders/detail/page.tsx`, `frontend/src/app/orders/page.tsx`, update `pricing/page.tsx` & `history/page.tsx`
- **Langkah Kerja**:
  1. Bangun halaman daftar pesanan `/orders` dan detail checkout `/orders/detail/?id=...`: tampilkan gambar QRIS statis, nama resmi merchant, nomor `ORD-...`, nominal persis (sudah dikurangi kode unik 1–99) + tombol **Salin Nominal**, countdown 24 jam, unggah bukti opsional (JPG/PNG/WebP ≤ 2 MB), tombol **"Saya Sudah Bayar"**, tombol **"Konfirmasi via WhatsApp (`wa.me`)"**, dan info jam operasional verifikasi admin (tanpa bonus kredit sementara!).
  2. Hari 8–9: Ganti `mockData.ts` di `/pricing`, `/history`, dan `/orders` menjadi pemanggilan `apiClient.ts` ke backend lokal asli.
  3. Follow-up proposal mitra UAT dan targetkan surat kesediaan (LoI) di sekitar Hari 7–9.
- **Kriteria Selesai (DoD)**: Pengguna di browser bisa memilih paket → melihat QRIS & nominal unik → unggah bukti → klik sudah bayar → melihat status `MENUNGGU_VERIFIKASI` → membuka Riwayat Analisis asli tanpa potong kredit.

#### `T18` — EDA Dataset Berita, Pemolesan Stopword Domain & Draf Datasheet
- **Jalur**: Jalur 2 · **Hari**: 6–9 · **Estimasi**: 12 jam (3 jam/hari) · **Syarat Mulai**: `T11` (dataset final)
- **File Target**: `ml/notebooks/01_eda_news_dataset.ipynb`, `docs/datasheet.md`, update `backend/app/nlp/resources/*`
- **Langkah Kerja**:
  1. Buat notebook EDA lengkap: distribusi kelas per portal & kategori, panjang kalimat (kata/token), top unigram/bigram/trigram per kelas, serta identifikasi kata *boilerplate* sisa dari korpus berita.
  2. Perbarui daftar stopword domain berita & kamus normalisasi di `backend/app/nlp/resources/` berdasarkan temuan EDA agar Wordcloud & Top 15 kata (K7) benar-benar bersih.
  3. Susun **Datasheet for Dataset (`docs/datasheet.md`)** mencakup sumber, periode, sampling bertingkat, panduan anotasi, nilai Cohen's Kappa, distribusi split, keterbatasan, dan lisensi.
- **Kriteria Selesai (DoD)**: Notebook EDA berjalan bersih dari awal sampai akhir; `docs/datasheet.md` siap untuk penilaian mata kuliah NLP; unit test `nlp/` coverage ≥ 85%.

#### `T19` — Eksperimen SVM (E1–E5), Baseline, McNemar, Ekspor `model.joblib` & `SvmSentimentPredictor`
- **Jalur**: Jalur 3 · **Hari**: 6–9 · **Estimasi**: 14 jam (3,5 jam/hari) · **Syarat Mulai**: `T11` (dataset final), `T12`
- **File Target**: `ml/notebooks/02_svm_experiments_E1_E5.ipynb`, `ml/train_svm.py`, `backend/app/ml/svm_predictor.py`, `backend/artifacts/svm/model.joblib`, `backend/artifacts/svm/metadata.json`
- **Langkah Kerja**:
  1. **Hari 6–7**: Jalankan seluruh **5 Eksperimen Ilmiah** di `02_svm_experiments_E1_E5.ipynb` pada **test set SmSA** dan **test set berita** (metrik F1-macro + 95% bootstrap CI):
     - **E1**: Linear SVM vs RBF SVM vs Polynomial SVM
     - **E2**: Word (1) vs Word (1–2) vs Word (1–2)+Char (3–5) vs + Fitur Leksikon InSet (menjawab `OQ-06`)
     - **E3**: Ablasi stemming Sastrawi & negasi vs *negation tagging* (menjawab `OQ-06`)
     - **E4**: SmSA saja vs Berita saja vs Gabungan vs Gabungan + `sample_weight` berita (2,0–3,0)
     - **E5**: Kalibrasi `sigmoid` vs `isotonic` (ECE & Brier) + perbandingan agregator **AG-1 s.d. AG-5** pada 160 artikel evaluasi (80 dev tuning, 80 test).
  2. Tambahkan 3 baseline pembanding (**InSet**, **Multinomial NB**, **Logistic Regression**) dan lakukan **McNemar's test** untuk membuktikan signifikansi statistik.
  3. **Hari 8**: Jalankan `ml/train_svm.py` dengan konfigurasi terbaik untuk mengekspor `model.joblib` (termasuk `word_coef_matrix`, `aggregation_params`, dan kalibrator isotonik artikel) + `metadata.json` (berisi SHA-256).
  4. **Hari 9 (Integrasi Besar)**: Implementasikan `SvmSentimentPredictor` di `backend/app/ml/svm_predictor.py` (K5 kontribusi fitur & K6 margin hyperplane), ubah default env `MODEL_BACKEND=svm`, dan verifikasi inferensi < 100 ms/artikel & RAM < 200 MB!
- **Kriteria Selesai (DoD)**: F1-macro test set berita tercatat (target ≥ 0,72); `model.joblib` ≤ 25 MB lolos cek SHA-256; seluruh endpoint analisis langsung menggunakan model SVM asli.

#### `T20` — Bangun Endpoint Analisis `/v1`, Cache 24 Jam & Contoh Klien API
- **Jalur**: Jalur 4 · **Hari**: 6–9 · **Estimasi**: 13 jam (3–3,5 jam/hari) · **Syarat Mulai**: `T12`, `T13`, `T14`
- **File Target**: `backend/app/api/v1/health.py`, `backend/app/api/v1/analyses.py`, `docs/examples/client_python.py`, `docs/examples/client_js.mjs`
- **Langkah Kerja**:
  1. Implementasikan `GET /v1/health` (cek `SELECT 1` DB + status predictor ter-load).
  2. Implementasikan `POST /v1/analyses` & `POST /v1/analyses/text`: sambungkan auth (`Principal`), rate limit, cek cache 24 jam akun sama (0 kredit), atomic `reserve_credit()` → scraper 8 lapis → `analyze_article()` → `commit_credit()` (atau `release_credit()` saat gagal) → simpan ke `analyses` (`JSONB` + `text_snippet` ≤ 240 char) & `analysis_cache` (TTL 24 jam) → catat `usage_logs`.
  3. Implementasikan `GET /v1/analyses` (riwayat terpaginasi + filter `label` + cari `q`) dan `GET /v1/analyses/{id}` (cek kepemilikan anti-IDOR, 0 kredit).
  4. Tulis contoh klien `client_python.py` dan `client_js.mjs` (untuk artefak Praktikum Desain API).
- **Kriteria Selesai (DoD)**: Seluruh 5 endpoint analisis + health berjalan mulus dengan `SvmSentimentPredictor` pada Hari 9; cache hit 24 jam akun sama tidak mengurangi kredit.

#### `T21` — Bangun `ManualQrisProvider`, Endpoint Web/Partner/Admin & Maintenance Cleanup
- **Jalur**: Jalur 5 · **Hari**: 6–9 · **Estimasi**: 13 jam (3–3,5 jam/hari) · **Syarat Mulai**: `T14`
- **File Target**: `backend/app/billing/provider.py`, `backend/app/billing/manual_qris.py`, `backend/app/api/web/*`, `backend/app/api/v1/usage.py`, `backend/app/api/admin/*`, `backend/app/api/internal/maintenance.py`
- **Langkah Kerja**:
  1. Implementasikan interface `PaymentProvider` dan `ManualQrisProvider` (kode unik pengurang 1–99 anti-bentrok dengan retry atas `uq_orders_active_payable_amount`, batas 24 jam, tautan `wa.me` otomatis).
  2. Bangun endpoint `/me`, `/plans`, `/orders`, `/orders/{id}`, `/orders/{id}/confirm-payment` (validasi *magic bytes* JPG/PNG/WebP ≤ 2 MB → unggah ke Supabase Storage privat `payment-proofs`).
  3. Bangun endpoint `/partner/applications`, `/partner/keys` (buat kunci tampil 1×, daftar, cabut), dan `GET /v1/usage`.
  4. Bangun endpoint `/admin/orders` (antrean FIFO + `approve` atomik `FOR UPDATE` idempoten + `reject` alasan wajib + `audit_logs`), `/admin/partners` (approve/reject mitra + kuota), dan `POST /internal/maintenance/cleanup` (terproteksi `X-Internal-Cron-Secret`).
- **Kriteria Selesai (DoD)**: Alur utuh pesanan QRIS → konfirmasi → approval admin → kredit bertambah & tercatat di `credit_transactions` + `audit_logs` berjalan 100% di lokal; endpoint maintenance membersihkan data kedaluwarsa.

#### `T22` — Bangun Panel Partner API, Dashboard Admin & Integrasi Penuh Frontend ke Backend
- **Jalur**: Jalur 6 · **Hari**: 6–9 · **Estimasi**: 13 jam (3–3,5 jam/hari) · **Syarat Mulai**: `T15`, sinkron API dari `T20` & `T21`
- **File Target**: `frontend/src/app/developer/page.tsx`, `frontend/src/app/admin/page.tsx`, update `page.tsx` & `analyses/detail/page.tsx`
- **Langkah Kerja**:
  1. Bangun Panel **Partner API (`/developer`)**: form pengajuan mitra *by approval*, tampilan status `PENDING`/`APPROVED`/`REJECTED`, tombol buat `X-API-Key` dengan modal *"Salin sekarang — hanya tampil sekali!"*, daftar key & tombol cabut, widget sisa kuota, dan tautan Swagger UI (`/docs`) + ReDoc (`/redoc`).
  2. Bangun **Dashboard Admin (`/admin`)**: guard khusus `role === 'admin'`, tab Antrean Pesanan QRIS (`MENUNGGU_VERIFIKASI` terurut FIFO, lihat nominal persis & signed URL bukti, tombol Setujui & Tolak dengan alasan), tab Pengajuan Mitra API, dan tab Log Audit.
  3. **Hari 9 (Integrasi Besar)**: Ganti semua `mockData.ts` di `/` dan `/analyses/detail/` ke backend FastAPI lokal asli; uji seluruh skenario error scraping → tombol fallback teks manual.
- **Kriteria Selesai (DoD)**: Seluruh alur pengguna B2C, Partner API, dan Admin berjalan nyata dari browser Next.js ke FastAPI + Supabase + model SVM asli.

#### `T23` — Integration Test, Concurrency Race Test, Postman Collection & Newman CI
- **Jalur**: Jalur 7 · **Hari**: 6–9 · **Estimasi**: 13 jam (3–3,5 jam/hari) · **Syarat Mulai**: `T16`, sinkron endpoint `T20` & `T21`
- **File Target**: `backend/tests/integration/test_analyses_flow.py`, `backend/tests/integration/test_billing_and_partner.py`, `backend/tests/integration/test_concurrency.py`, `docs/postman/kabarindong.postman_collection.json`, `tests/contract/run_newman.sh`
- **Langkah Kerja**:
  1. Tulis `test_analyses_flow.py` (URL valid, 17 error RFC 7807 tidak potong kredit, cache 24 jam, Riwayat 0 kredit, input teks manual).
  2. Tulis `test_billing_and_partner.py` (QRIS end-to-end, kode unik tidak bentrok, unggah file palsu ditolak, Partner API *by approval*, revoke key).
  3. Tulis `test_concurrency.py` memakai `ThreadPoolExecutor`: 2 request paralel pada `credit_balance = 1` → tepat 1 `200` & 1 `402`; 2 klik paralel admin `approve` → kredit bertambah tepat 1 kali.
  4. Buat **Postman Collection** lengkap untuk seluruh endpoint `/v1/*` dan sambungkan **Newman** ke `.github/workflows/ci.yml`.
- **Kriteria Selesai (DoD)**: Seluruh integration & concurrency test lulus; Newman lulus 100% terhadap API lokal; CI GitHub Actions hijau.

---

### GELOMBANG 3 (HARI 10–12): Deploy Publik Rp0, Pengujian Lengkap & Benchmark Algoritma

> **Tujuan Gelombang 3:** Seluruh aplikasi hidup di URL publik (Cloudflare Pages + HF Spaces + Supabase), seluruh pengujian otomatis (coverage ≥ 75%, CheckList ML, Newman, SSRF, uji nyata QRIS) hijau, serta benchmark kompleksitas Big-O selesai.

| ID | Jalur | Hari | Tugas Detail & File Target | Kriteria Selesai (DoD) |
|---|---|---|---|---|
| **`T24`** | **Jalur 1** | 10–12 | **Uji Nyata Alur Bisnis di Produksi & Persiapan UAT**: Lakukan uji nyata *3 kredit gratis → habis → pesan QRIS nominal real (mis. Rp1.000/paket uji) → `wa.me` → admin cek mutasi & approve → kredit masuk → buka Riwayat*; finalisasi teks S&K/Privasi/Refund & kuesioner SUS (`docs/uat/skenario-uat.md`). | Bukti screenshot & catatan transaksi uji nyata lengkap; skenario UAT & form SUS siap dibagikan. |
| **`T25`** | **Jalur 2** | 10–12 | **Finalisasi Artefak MK NLP**: Lengkapi `docs/datasheet.md` (termasuk metrik akhir & lisensi), dokumentasi arsitektur 3 jalur preprocessing + perbandingan sebelum/sesudah pembersihan stopword berita (`docs/laporan-nlp.md`), serta pastikan unit test `nlp/` hijau. | Dokumen Datasheet & laporan pipeline NLP lengkap dan siap dikumpulkan. |
| **`T26`** | **Jalur 3** | 10–12 | **CheckList Behavioral Test ML, Benchmark Big-O & Model Card**: Tulis `backend/tests/ml/test_checklist.py` (MFT, Invariance ganti nama tokoh/kota, Directional tambah negasi); jalankan `ml/benchmarks/run_benchmarks.py` (artikel 200, 500, 1.000, 2.000, 5.000 kata: Linear vs RBF SVM, Sastrawi tanpa/dengan cache, min-heap vs sort, AG-1..AG-5) beserta grafik; tulis `docs/model-card.md` & `docs/laporan-kompleksitas.md`. | CheckList test hijau di `pytest`; grafik benchmark empiris & Model Card selesai. |
| **`T27`** | **Jalur 4** | 10–12 | **Hardening API, Verifikasi `openapi.yaml` & Uji Portal Berita Nyata**: Uji 15–20 URL artikel nyata dari berbagai portal berita Indonesia terhadap backend produksi, catat tingkat sukses vs `SOURCE_BLOCKED`, perbaiki *edge case* boilerplate/encoding, dan pastikan `docs/openapi.yaml` 100% sinkron dengan `/openapi.json` FastAPI. | Laporan uji 20 URL portal nyata terdokumentasi; 0 perbedaan skema antara `openapi.yaml` dan implementasi; contoh klien Python/JS teruji di URL publik. |
| **`T28`** | **Jalur 5** | 10–12 | **Verifikasi Produksi Supabase, Keamanan & Cron Maintenance**: Pastikan migrasi Alembic produksi & seed `plans` final terpasang, verifikasi RLS deny-all aktif di 14 tabel, uji manual `POST /internal/maintenance/cleanup` via `workflow_dispatch` di GitHub Actions, dan uji rotasi/pencabutan `X-API-Key` di produksi. | `maintenance-cron.yml` sukses `200 OK` di GitHub Actions; seluruh rahasia hanya berada di HF Space Secrets (0 rahasia di repo). |
| **`T29`** | **Jalur 6** | 10–12 | **Polish UI, Responsivitas Mobile (360px), Aksesibilitas WCAG AA & Cold-Start UX**: Uji seluruh 11 halaman Web di desktop & HP nyata; pastikan kontras ≥ 4,5:1, ikon+label selalu mendampingi warna sentimen, *cold-start banner* bekerja saat Space baru bangun, dan tidak ada *console error* di browser. | Skor Lighthouse Accessibility ≥ 90; seluruh halaman mulus di desktop & mobile pada URL `*.pages.dev`. |
| **`T30`** | **Jalur 7** | 10–12 | **Deploy Penuh Rp0, Verifikasi Coverage ≥ 75% & Newman Produksi**: Deploy backend final (`model.joblib` ter-bundle) ke HF Spaces (atau Plan B) & frontend ke Cloudflare Pages; ukur latensi nyata `p95` (< 3 dtk *warm*) & pemakaian RAM (< 250 MB); pastikan CI `pytest --cov-fail-under=75` + Newman hijau 100%; susun draf `docs/test-summary-report.md`. | Tahap 0 live publik (Rp0); CI 100% hijau; latensi & RAM memenuhi NFR-01 & NFR-02. |

---

### GELOMBANG 4 (HARI 13–14): Stabilisasi, Bug-Bash 7 Orang & Gerbang Evaluasi Hari ke-14

| ID | Jalur | Hari | Tugas Detail | Kriteria Selesai (DoD) |
|---|---|---|---|---|
| **`T31`** | **Semua 7 Jalur** | 13 | **Sesi Bug-Bash & Uji Silang Internal (2 jam bersama + 2 jam perbaikan)**: Setiap anggota menguji fitur buatan jalur lain pada URL publik (mencoba URL aneh, klik ganda, buka di HP, coba API via Postman). Catat semua bug di GitHub Issues dengan label `blocker` / `minor`, lalu tiap jalur memperbaiki bug di wilayah filenya. | **0 bug `blocker`** tersisa di GitHub Issues. |
| **`T32`** | **Semua 7 Jalur (Dipimpin J1 & J7)** | 14 | **Audit Formal Checklist Gerbang Upgrade Hari ke-14**: Jalankan demo internal end-to-end memeriksa seluruh **7 syarat wajib** di Bagian 6.1, lalu buat keputusan tertulis tim: masuk **Jalur Hijau** atau **Jalur Kuning** untuk Hari 15–18. | Dokumen keputusan Gerbang Hari 14 ditandatangani tim; tag rilis Git `v1.0.0-stage0` dibuat. |

---

## 6. Gerbang Evaluasi Hari ke-14 & Skenario 2 Jalur (Hari 15–18)

### 6.1 Checklist 7 Syarat Wajib Gerbang Hari ke-14

Seluruh 7 kotak di bawah **harus 100% tercentang hijau** untuk memilih **Skenario A (Jalur Hijau)**:

- [ ] **1. 8 Konten Inti (K1–K8)** tampil akurat di Web & JSON `/v1/analyses` (rumus Net Tone AG-3, lencana *Campuran* & *Keyakinan Rendah*, ambang K7 ≥ 3 kalimat).
- [ ] **2. Riwayat Analisis (P8)** menampilkan daftar terpaginasi + filter & membuka detail ulang dengan **0 kredit** + anti-IDOR.
- [ ] **3. Validasi URL 8 Lapis + Anti-SSRF + Teks Manual** lulus 100% test case (panjang 100–10.000 kata, `text_snippet` ≤ 240 char, TTL cache 24 jam).
- [ ] **4. Alur 3 Kredit Gratis → QRIS → WA → Approval Admin** teruji nyata dengan **0 *race condition***.
- [ ] **5. Partner API** (*by approval*, `X-API-Key` SHA-256, rate limit, kuota, Swagger UI/ReDoc, Postman/Newman) berjalan di URL publik.
- [ ] **6. Eksperimen SVM (E1–E5) + 3 Baseline + McNemar + Benchmark Big-O** sudah menghasilkan angka & grafik lengkap.
- [ ] **7. 7 Fondasi Arsitektur Modular & CI** terpasang lengkap dengan `pytest-cov` ≥ 75% hijau di GitHub Actions.

---

### 6.2 Skenario A — JALUR HIJAU (Jika 7/7 Syarat Lulus di Hari 14)

Tim mengambil **paket Upgrade 1 berdampak tinggi (tetap SVM, Rp0)** selama 4 hari (Hari 15–18), seluruhnya dilindungi ***Feature Flags*** di `.env` agar Tahap 0 tidak pernah terganggu:

| ID | Jalur | Fitur Upgrade 1 (Di Balik Feature Flag) | Kriteria Selesai (DoD) |
|---|---|---|---|
| **`T33A`** | **Jalur 1** | **Demo Tanpa Login (2–3 Contoh Artikel Ter-cache)** + persiapan akhir UAT mitra (`ENABLE_PUBLIC_DEMO=true`) | Pengunjung belum login bisa klik 3 tombol contoh berita di Beranda untuk melihat K1–K8 tanpa memotong kredit. |
| **`T34A`** | **Jalur 2** | **Peringatan Jenis Konten** (deteksi pola URL/JSON-LD opini, advertorial, hiburan) + perluasan evaluasi F1 per kategori berita | Respons JSON menambah field aditif `content_warning`; laporan evaluasi mencantumkan F1 per kategori. |
| **`T35A`** | **Jalur 3** | **Perbandingan Sentimen Judul vs Isi (`ENABLE_TITLE_VS_BODY=true`)** + **Ringkasan Ekstraktif TextRank 3 Kalimat** (bahan perbandingan $O(s^2)$ vs Lead-3 $O(1)$ di Analisis Algoritma!) | Field aditif `title_vs_body` & `summary` tampil di JSON & benchmark TextRank masuk laporan algoritma. |
| **`T36A`** | **Jalur 4** | **Parser Khusus 3–5 Portal Besar Tier A** (Detik, Kompas termasuk paginasi, CNN Indonesia, Antara, Liputan6) di `app/scraper/parsers/` sebelum fallback ke `trafilatura` | Artikel Kompas multi-halaman terekstrak utuh; unit test fixture Tier A lulus 100%. |
| **`T37A`** | **Jalur 5** | **Tombol Umpan Balik *"Hasil Kurang Tepat?"*** (tabel baru `analysis_feedback` + endpoint `POST /v1/analyses/{id}/feedback` untuk *human-in-the-loop* retraining) | Pengguna bisa mengirim koreksi label; tersimpan rapi di DB untuk evaluasi/retraining. |
| **`T38A`** | **Jalur 6** | **UI Fitur Baru Upgrade 1 + Ekspor Laporan PDF di Browser** (kartu Judul vs Isi, ringkasan, tombol umpan balik, tombol *"Cetak / Unduh PDF"* via `window.print()` / CSS `@media print` hemat CPU server) | Seluruh elemen baru tampil rapi, responsif, dan hasil cetak PDF bersih. |
| **`T39A`** | **Jalur 7** | **Load Test (`k6` / `Locust`) & E2E Test (`Playwright`)**: Uji simulasi pengguna bersamaan pada URL produksi + skrip E2E alur login → analisis → riwayat | Laporan load test (p50/p95, throughput, 0% 5xx) & rekaman E2E Playwright masuk `docs/test-summary-report.md`. |

---

### 6.3 Skenario B — JALUR KUNING (Jika Ada Syarat Hari ke-14 yang Belum Hijau)

**Jangan tambah fitur baru apa pun.** Seluruh 7 jalur fokus 100% menstabilkan Tahap 0 dan memperkuat kualitas 6 mata kuliah:

| ID | Jalur | Tugas Penyelamatan Hari 15–18 |
|---|---|---|
| **`T33B`** | **Jalur 1** | Kunci jadwal UAT nyata dengan minimal 15 responden & mitra; lengkapi halaman legal & panduan penggunaan. |
| **`T34B`** | **Jalur 2** | Tambah 300–500 kalimat anotasi khusus pada kategori berita yang F1-nya paling rendah & rapikan `docs/datasheet.md`. |
| **`T35B`** | **Jalur 3** | Retrain model SVM dengan data tambahan/tuning hyperparameter $C$ & bobot agregator AG-3 hingga F1-macro & kalibrasi ECE optimal. |
| **`T36B`** | **Jalur 4** | Perbaiki seluruh bug ekstraksi scraping, error code RFC 7807, dan sinkronisasi `docs/openapi.yaml`. |
| **`T37B`** | **Jalur 5** | Perbaiki bug auth JWT, kredit atomik, QRIS/admin approval, atau rate limit Postgres yang ditemukan di Gerbang H14. |
| **`T38B`** | **Jalur 6** | Perbaiki bug visualisasi K1–K8, responsivitas mobile, dan stabilitas integrasi API pada seluruh halaman Next.js. |
| **`T39B`** | **Jalur 7** | Naikkan `pytest-cov` hingga ≥ 75%, pastikan 100% Newman & SSRF test hijau, serta stabilkan deployment Rp0 (atau pindah ke Plan B bila HF Spaces bermasalah). |

---

## 7. Rencana Finalisasi: UAT Nyata, Laporan 6 MK & Demo (Hari 19–21)

| ID | Jalur | Hari | Tugas Finalisasi & Luaran | Kriteria Selesai (DoD) |
|---|---|---|---|---|
| **`T40`** | **Jalur 1** | 19–20 | **Pelaksanaan UAT Nyata & Rekap Skor SUS**: Jalankan sesi uji coba terpandu dengan ≥ 15 pengguna Web (mahasiswa/peneliti) + mitra (Humas/Prodi Ilmu Komunikasi/LPM), kumpulkan kuesioner SUS & wawancara singkat, tulis `docs/uat/laporan-uat-sus.md`. | Skor SUS terhitung (target ≥ 70) + bukti dokumentasi & testimoni UAT lengkap. |
| **`T41`** | **Jalur 2** | 19–20 | **Finalisasi Paket Laporan MK Pemrosesan Bahasa Alami**: Gabungkan Panduan Anotasi, EDA, Datasheet, pipeline preprocessing 3 jalur, dan analisis n-gram menjadi dokumen siap kumpul. | Paket dokumen MK NLP lengkap & terverifikasi sitasi dataset. |
| **`T42`** | **Jalur 3** | 19–20 | **Finalisasi Paket Laporan MK Pengenalan Pola & Analisis Algoritma**: Gabungkan tabel eksperimen E1–E5, 3 baseline, confusion matrix, McNemar test, kalibrasi ECE, Model Card, serta analisis Big-O + grafik benchmark empiris. | Paket dokumen MK Pengenalan Pola & Analisis Algoritma siap kumpul. |
| **`T43`** | **Jalur 4** | 19–20 | **Finalisasi Paket Laporan MK Desain & Penggunaan API**: Rapikan `docs/openapi.yaml`, dokumen arsitektur/kebijakan API (`/v1`, auth, rate limit, RFC 7807, adapter pembayaran), dan contoh klien. | Paket dokumen MK Desain API & Praktikum API siap kumpul. |
| **`T44`** | **Jalur 5** | 19–20 | **Audit Keamanan Akhir, Backup DB & Perbaikan Minor UAT**: Perbaiki temuan minor UAT di backend, uji pemulihan (*backup*) SQL Supabase, pastikan tidak ada data uji sampah di produksi. | Produksi bersih, aman, dan siap didemokan langsung saat sidang/presentasi. |
| **`T45`** | **Jalur 6** | 19–20 | **Perbaikan Minor UI UAT & Perekaman Video Demo Cadangan (3–5 menit)**: Perbaiki temuan UX minor dari UAT; rekam video demo full HD (alur 3 kredit gratis → K1–K8 → Riwayat → QRIS → Admin Approve → Swagger/Postman API) sebagai cadangan jika internet/server melambat saat presentasi. | Video demo jernih tersimpan & dapat diputar offline saat presentasi. |
| **`T46`** | **Jalur 7** | 19–20 | **Finalisasi Paket Laporan MK Pengujian Perangkat Lunak**: Lengkapi `docs/test-summary-report.md` (Test Plan, hasil unit/integration/concurrency/SSRF/CheckList/Newman, screenshot CI hijau, coverage ≥ 75%, dan integrasi hasil UAT SUS). | Paket dokumen MK Pengujian Perangkat Lunak lengkap sesuai ISO/IEC/IEEE 29119-3. |
| **`T47`** | **Semua 7 Jalur** | 21 | **Slide Presentasi, Gladi Resik & Pemanasan Server (*Warm-Up*)**: Susun slide presentasi (masalah, arsitektur Rp0, demo live, hasil ilmiah E1–E5 & Big-O, hasil QA & UAT, peta jalan Upgrade 1–3), gladi resik pembagian bicara 7 orang, dan lakukan ping `/v1/health` 10 menit sebelum demo live. | Seluruh 7 anggota siap presentasi; rilis final `v1.0.0` ditandai di GitHub. |

---

### 7.2 Matriks Pemenuhan 6 Mata Kuliah → ID Tugas

| Mata Kuliah | ID Tugas Penghasil Artefak | Jalur Penanggung Jawab |
|---|---|---|
| **Desain dan Penggunaan API** | `T02`, `T06`, `T14`, `T21`, `T27`, `T43` | Jalur 1, 4, 5 |
| **Praktikum Desain dan Penggunaan API** | `T08`, `T10`, `T15`, `T17`, `T20`, `T22`, `T23`, `T43` | Jalur 1, 4, 6, 7 |
| **Pemrosesan Bahasa Alami** | `T01`, `T03`, `T04`, `T11`, `T13`, `T18`, `T25`, `T41` | Jalur 1, 2, 4 |
| **Pengenalan Pola** | `T05`, `T12`, `T19`, `T26`, `T42` | Jalur 3 |
| **Analisis Algoritma** | `T11`, `T12`, `T14`, `T19`, `T26`, `T35A`, `T42` | Jalur 2, 3, 5 |
| **Pengujian Perangkat Lunak** | `T09`, `T16`, `T23`, `T26`, `T30`, `T31`, `T40`, `T46` | Jalur 1, 3, 7 |

---

## 8. Template Prompt AI Coding Assistant & Ritual Standup 10 Menit

### 8.1 Template Prompt Siap Pakai untuk AI Coding Assistant

Karena tim belajar bersama dan dapat dibantu AI coding assistant, **setiap anggota cukup menyalin template ini** agar AI menghasilkan kode yang konsisten dengan PRD/TRD dan **tidak merusak file milik jalur teman lain**:

```text
Saya sedang mengerjakan proyek Kabarindong (lihat PRD-kabarindong.md, TRD-kabarindong.md, dan IMPLEMENTATION-PLAN-kabarindong.md).

Tugas saya sekarang: [ISI ID & NAMA TUGAS, misal: T13 - Bangun Validasi URL 8 Lapis & Scraper]
Jalur saya: [ISI JALUR, misal: Jalur 4]

ATURAN WAJIB:
1. HANYA buat atau ubah file di zona milik saya berikut:
   [SALIN DAFTAR FILE TARGET DARI TUGAS TERKAIT]
   JANGAN ubah file milik jalur lain tanpa meminta izin saya terlebih dahulu.
2. Ikuti 100% kontrak API di docs/openapi.yaml dan spesifikasi di TRD-kabarindong.md.
3. Jelaskan kode yang Anda buat dengan bahasa Indonesia sederhana agar saya paham cara kerjanya.
4. Setelah selesai, berikan perintah verifikasi yang harus saya jalankan untuk memastikan Kriteria Selesai (DoD) terpenuhi.
```

### 8.2 Ritual Standup Harian Tim (10 Menit via Chat/Voice Setiap Malam)

Untuk menjaga 7 jalur tetap sinkron tanpa rapat panjang yang melelahkan:
1. Setiap anggota mengirim **3 baris singkat** di grup chat tim (pukul 20.00 WIB):
   - **Hari ini selesai**: `[ID Tugas + link PR]`
   - **Besok dikerjakan**: `[ID Tugas]`
   - **Hambatan / butuh file siapa**: `[Tidak ada / sebutkan jalur & file]`
2. Khusus **Hari 2, Hari 5, Hari 9, dan Hari 14**, lakukan **Sinkronisasi Checkpoint (30 menit)** untuk memastikan seluruh PR masuk ke `main` dan tidak ada anggota yang tertinggal sebelum melangkah ke gelombang berikutnya.

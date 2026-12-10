# Rencana Final Proyek PjBL — Strategi SVM-First & Tanpa Anggaran (v4)

## Kabarindong: Sistem Analisis Sentimen Berita Online Bahasa Indonesia Berbasis Polaritas Peristiwa Tingkat Kalimat Menggunakan Support Vector Machine melalui Web dan REST API

> Dokumen ini adalah **rencana final (v4)** yang menyatukan dan menyederhanakan [analisis-ide-proyek-pjbl.md](analisis-ide-proyek-pjbl.md), [jawaban-analisis-lanjutan-pjbl.md](jawaban-analisis-lanjutan-pjbl.md), dan [revisi-rencana-tanpa-anggaran-pjbl.md](revisi-rencana-tanpa-anggaran-pjbl.md) menjadi strategi **SVM-First**: menyelesaikan seluruh proyek secara tuntas dengan **satu algoritma klasik utama (TF-IDF + Linear SVM terkalibrasi)**, sambil menyiapkan arsitektur modular agar seluruh fitur lanjutan (termasuk IndoBERT, entitas + aspek penuh, Midtrans, dan layanan B2B lengkap) dapat ditambahkan bertahap setelah versi SVM selesai 100% tanpa bongkar ulang.
>
> Jika terdapat perbedaan dengan tiga dokumen sebelumnya, **keputusan pada dokumen v4 ini yang menjadi acuan eksekusi utama**.

---

## Daftar Isi

1. [Ringkasan Keputusan Final (v4)](#1-ringkasan-keputusan-final-v4)
2. [Ruang Lingkup Tahap 0 (Versi SVM-Only Selesai 100%)](#2-ruang-lingkup-tahap-0-versi-svm-only-selesai-100)
3. [Rancangan Pipeline NLP & Model SVM](#3-rancangan-pipeline-nlp--model-svm)
4. [Strategi Dataset (Siap SVM Sekarang, Siap IndoBERT Nanti)](#4-strategi-dataset-siap-svm-sekarang-siap-indobert-nanti)
5. [7 Fondasi Arsitektur Wajib Agar Upgrade Tidak Bongkar Ulang](#5-7-fondasi-arsitektur-wajib-agar-upgrade-tidak-bongkar-ulang)
6. [Skema API `/v1` & Contoh Respons JSON (Aditif)](#6-skema-api-v1--contoh-respons-json-aditif)
7. [Arsitektur Hosting Rp0 (Super Ringan untuk SVM)](#7-arsitektur-hosting-rp0-super-ringan-untuk-svm)
8. [Pemetaan 6 Mata Kuliah & Desain Eksperimen SVM](#8-pemetaan-6-mata-kuliah--desain-eksperimen-svm)
9. [Peta Jalan Upgrade Penuh (Setelah Tahap 0 Selesai 100%)](#9-peta-jalan-upgrade-penuh-setelah-tahap-0-selesai-100)
10. [Jadwal Kerja Tahap 0 & Gerbang Upgrade](#10-jadwal-kerja-tahap-0--gerbang-upgrade)
11. [Langkah Aksi Mulai Hari Ini](#11-langkah-aksi-mulai-hari-ini)

---

## 1. Ringkasan Keputusan Final (v4)

| Aspek | Keputusan Final (v4) | Alasan Utama |
|---|---|---|
| **Nama proyek** | **Kabarindong: Sistem Analisis Sentimen Berita Online Bahasa Indonesia Berbasis Polaritas Peristiwa Tingkat Kalimat Menggunakan Support Vector Machine melalui Web dan REST API** | Menggambarkan definisi sentimen, mekanisme tingkat kalimat, algoritma klasik SVM, serta dua kanal layanan secara akurat tanpa *overclaim*. |
| **Strategi eksekusi** | **Tahap 0 (SVM-Only 100% selesai)** → **Upgrade Bertahap (Tahap 1–3)** | Menurunkan risiko gagal total; sistem utuh cepat live dan seluruh modul lama tetap bisa ditambahkan belakangan tanpa *refactor* besar. |
| **Model produksi (Tahap 0)** | **TF-IDF + Linear SVM** dibungkus `CalibratedClassifierCV` (tingkat kalimat) | Ukuran model 2–20 MB, RAM < 200 MB, inferensi milidetik di CPU, *explainability* instan, tidak perlu GPU training maupun ONNX. |
| **Definisi sentimen** | **Polaritas peristiwa yang diberitakan** (3 kelas: Positif, Netral, Negatif) | Sangat cocok untuk SVM karena peristiwa berita umumnya ditandai kosakata kuat; mengacu Panduan Anotasi Tugas 1 di [jawaban-analisis-lanjutan-pjbl.md](jawaban-analisis-lanjutan-pjbl.md). |
| **Konten sentimen inti** | **8 konten inti** (NO 1, 2, 3, 4, 5, 6, 8, 9) — semua dihasilkan dari **1 model SVM** | Tidak perlu melatih atau menganotasi model kedua/ketiga di Tahap 0; beban anotasi turun lebih dari 50%. |
| **Kanal layanan** | **Web (B2C)** + **Partner API (B2B)** dari satu backend FastAPI | Memenuhi kebutuhan produk sekaligus 6 mata kuliah. |
| **Kuota & pembayaran** | **3 kredit gratis/akun** (wajib login) + **QRIS manual + konfirmasi WA + persetujuan admin** | Biaya Rp0, langsung operasional, memakai *adapter* `PaymentProvider` agar Midtrans mudah dipasang nanti. |
| **Anggaran & hosting** | **Rp0** (Cloudflare Pages/Netlify + HF Spaces atau Render/Koyeb + Supabase/Neon) | Karena model SVM sangat ringan, tidak ada risiko OOM dan opsi hosting gratis jauh lebih leluasa. |

---

## 2. Ruang Lingkup Tahap 0 (Versi SVM-Only Selesai 100%)

Target Tahap 0 adalah menghasilkan **produk utuh, publik, stabil, teruji, dan memenuhi 6 mata kuliah** dengan hanya **1 model SVM**.

### 2.1 Delapan Konten Analisis Sentimen Inti

| No | Konten Inti | Sumber Data / Cara Hitung (Berbasis SVM) | Tampilan di Web |
|---|---|---|---|
| **K1** | **Label Sentimen Artikel + Skor Keyakinan** | Agregasi probabilitas kalimat terkalibrasi (`CalibratedClassifierCV`) dengan bobot lebih tinggi pada judul & paragraf pertama (*lead*). Tambahkan lencana **"Keyakinan Rendah"** jika margin *decision function* mendekati 0 atau entropi tinggi. | Kartu label utama + *gauge*/skor keyakinan (%) + lencana status keyakinan |
| **K2** | **Distribusi Sentimen Kalimat** | Hitung jumlah & persentase kalimat yang diprediksi Positif, Netral, dan Negatif. | Donut chart / stacked bar chart |
| **K3** | **Alur Sentimen (*Sentiment Flow*)** | Skor kontinu tiap kalimat (`P(pos) - P(neg)` atau skor `decision_function` ternormalisasi) dari kalimat ke-1 s.d. terakhir. | Line chart interaktif dengan garis nol |
| **K4** | **Highlight Kalimat Berwarna** | Daftar cuplikan kalimat artikel diberi warna latar sesuai prediksi SVM (hijau = positif, merah = negatif, abu-abu = netral) + skor per kalimat. | Panel bacaan ber-highlight dengan filter kelas |
| **K5** | **Explainability: Kata/Frasa Pemicu Sentimen** | Kontribusi fitur Linear SVM: `kontribusi(f, c) = nilai_TFIDF(f) × bobot_SVM(f, c)`. Ambil top kata/bigram pendorong positif & negatif di tingkat artikel maupun per kalimat. | Bar chart kata pemicu + sorotan kata di dalam kalimat |
| **K6** | **Top Kalimat Paling Mewakili Sentimen** | Ambil 2–3 kalimat dengan jarak terjauh dari *hyperplane* (`decision_function` tertinggi) untuk kelas Positif dan kelas Negatif. | Kartu kutipan "Kalimat Paling Positif" & "Kalimat Paling Negatif" |
| **K7** *(NO 8)* | **Wordcloud, Top 15 Kata, Bigram & Trigram per Kelas Kalimat** | Dihitung dengan `Counter` + *min-heap* (`heapq.nlargest`) dari kumpulan kalimat Positif dan kumpulan kalimat Negatif. **Wajib terapkan ambang minimal ≥ 3 kalimat per kelas** (jika kurang, tampilkan pesan "tidak cukup kalimat"). | 2 kolom (Positif vs Negatif): Wordcloud + bar chart Top 15 kata + tab Bigram/Trigram |
| **K8** *(NO 9)* | **Rasio Subjektivitas / Muatan Berita & Statistik Teks** | Rasio bermuatan sentimen = `(jumlah kalimat positif + negatif) / total kalimat`; jumlah kata, jumlah kalimat, estimasi waktu baca (±200 kata/menit). | Bar metrik ringkas di bagian atas halaman hasil |

> [!NOTE]
> Konten **Perbandingan Judul vs Isi (NO 7)**, **Perbandingan Multi-URL**, **Klasifikasi Kategori**, **Sentimen Entitas & Aspek**, **Ringkasan TextRank**, **Kata Kunci YAKE**, **Deteksi Emosi**, dan **Dashboard Global** dipindahkan ke **Tahap Upgrade** ([Bagian 9](#9-peta-jalan-upgrade-penuh-setelah-tahap-0-selesai-100)) agar Tahap 0 fokus selesai tuntas.

### 2.2 Fitur Platform & Pendukung Wajib (Tahap 0)

| Kode | Fitur / Komponen | Keterangan |
|---|---|---|
| **P1** | **Scraping artikel + fallback input teks manual** | Ekstraksi generik `trafilatura` (ditambah parser khusus portal Tier A jika sempat). Tab/tombol input teks manual (judul + isi) selalu tersedia jika scraping diblokir/paywall. |
| **P2** | **Validasi URL 8 lapis + anti-SSRF** | Sintaks, skema/port, normalisasi, daftar blokir domain non-berita, cek IP publik di setiap redirect, cek HTTP/Content-Type/ukuran, skor deteksi artikel, deteksi bahasa Indonesia (`lingua-py` / `fastText lid`), serta katalog error RFC 7807 (lihat [jawaban-analisis-lanjutan-pjbl.md](jawaban-analisis-lanjutan-pjbl.md#L457-L566)). |
| **P3** | **Akun & Login + 3 Kredit Gratis** | Login Google OAuth / email terverifikasi (Supabase Auth). Kuota 3 kredit sekali seumur akun; kredit ditahan (*reserve*) → dipotong (*commit*) hanya saat sukses atau dilepas (*release*) jika gagal; URL sama oleh akun sama dalam 24 jam diambil dari cache tanpa potong kredit. |
| **P4** | **Pembayaran Manual QRIS + WA + Dashboard Admin** | Pesanan bernomor unik `ORD-...`, nominal dikurangi kode unik 1–99, batas 24 jam, tombol konfirmasi `wa.me` otomatis, unggah bukti opsional, persetujuan admin berdasarkan mutasi, buku besar `credit_transactions`, dan log audit (lihat [revisi-rencana-tanpa-anggaran-pjbl.md](revisi-rencana-tanpa-anggaran-pjbl.md#L325-L427)). |
| **P5** | **Partner API + Manajemen API Key** | Endpoint `/v1/analyses`, `/v1/analyses/text`, `/v1/analyses/{id}`, `/v1/usage`, `/v1/health`. Autentikasi header `X-API-Key` (disimpan dalam hash SHA-256), kuota per paket, rate limit di Postgres, dan dokumentasi Swagger UI / ReDoc otomatis. |
| **P6** | **Halaman Legal Sederhana** | Beranda + Harga, Syarat & Ketentuan (termasuk keterangan proyek akademik tanpa SLA), Kebijakan Privasi, dan Kebijakan Refund. |
| **P7** | **Artefak Wajib 6 Mata Kuliah** | OpenAPI spec (`openapi.yaml`), Postman Collection + 1 contoh klien, Panduan Anotasi & EDA, notebook eksperimen SVM, laporan kompleksitas & benchmark, serta pengujian otomatis + CI GitHub Actions. |

### 2.3 Ilustrasi Halaman Hasil Analisis (Tahap 0)

```text
┌──────────────────────────────────────────────────────────────────────┐
│ Judul: "Harga Beras Naik, Pedagang Mengeluh ..."                     │
│ Portal: detik.com | 620 kata | 28 kalimat | 3 mnt | Muatan: 61% [K8] │
├───────────────────────┬──────────────────────────────────────────────┤
│ [K1] SENTIMEN ARTIKEL │ [K2] Distribusi Kalimat   [K3] Alur Sentimen │
│ NEGATIF (78% yakin)   │  ● Negatif 50% (14)        /\   /\           │
│ [Keyakinan: Tinggi]   │  ● Netral  39% (11)       /  \_/  \___       │
│                       │  ● Positif 11% (3)                           │
├───────────────────────┴──────────────────────────────────────────────┤
│ [K5] Kata/Frasa Pemicu Sentimen (Koefisien SVM)                      │
│ Negatif: "naik" (+0.44), "keluh" (+0.38), "tidak stabil" (+0.31)     │
│ Positif: "operasi pasar" (+0.29), "stok aman" (+0.25)                │
├──────────────────────────────────────────────────────────────────────┤
│ [K6] Kalimat Paling Mewakili                                         │
│ • Paling Negatif: "Lonjakan harga beras membuat omzet anjlok..."     │
│ • Paling Positif: "Pemerintah menyiapkan operasi pasar murah..."     │
├───────────────────────────────────┬──────────────────────────────────┤
│ [K7] Kelas Positif (3 kalimat)    │ [K7] Kelas Negatif (14 kalimat)  │
│ • Wordcloud Positif               │ • Wordcloud Negatif              │
│ • Top 15 Kata | Bigram | Trigram  │ • Top 15 Kata | Bigram | Trigram │
├───────────────────────────────────┴──────────────────────────────────┤
│ [K4] Cuplikan Teks dengan Highlight Kalimat & Sorotan Kata Pemicu    │
│ [Filter: Semua | Positif | Netral | Negatif]                         │
└──────────────────────────────────────────────────────────────────────┘
```

---

## 3. Rancangan Pipeline NLP & Model SVM

### 3.1 Pemisahan Tiga Jalur Teks (Kunci Agar Siap Upgrade)

```mermaid
flowchart TD
    A["HTML atau Teks Input"] --> B["Ekstraksi + Hapus Boilerplate"]
    B --> C["clean_sentences(): Segmentasi Kalimat Indonesia"]
    C --> D["Jalur 1: preprocess_for_svm()"]
    C --> E["Jalur 2: preprocess_for_viz()"]
    C --> F["Jalur 3: Teks Utuh Disimpan untuk Upgrade IndoBERT / NER Nanti"]
    D --> D1["Case folding, hapus URL/angka/tanda baca, normalisasi baku"]
    D1 --> D2["Stopword removal (PERTAHANKAN negasi + opsional negation tagging)"]
    D2 --> D3["Stemming Sastrawi dengan lru_cache"]
    D3 --> G["FeatureUnion: Word TF-IDF (1-2) + Char TF-IDF (3-5) + Opsional InSet"]
    G --> H["LinearSVC + CalibratedClassifierCV"]
    E --> E1["Case folding, hapus stopword + stopword domain berita"]
    E1 --> E2["Kelompokkan dengan stem, tampilkan bentuk asli tersering"]
    H --> I["Agregasi Artikel + 8 Konten Analisis Inti"]
    E2 --> I
```

**Catatan penting preprocessing:**
1. **Jangan pernah menghapus kata negasi** (`tidak`, `bukan`, `belum`, `jangan`, `tanpa`, `tak`, `kurang`) dari daftar stopword.
2. Uji teknik ***negation tagging*** sederhana di eksperimen (misal menggabung `tidak` + kata berikutnya menjadi `tidak_puas` atau mempertahankan bigram `tidak puas`) dan pilih yang memberi F1-macro tertinggi di data validasi.
3. Untuk visualisasi ([K7]), gunakan daftar **stopword domain berita** (`kata`, `ujar`, `ujarnya`, `jelasnya`, `menurut`, `detikcom`, `kompas.com`, `baca juga`, `advertisement`, `halaman`) dan **jangan menampilkan kata hasil stemming mentah**—kelompokkan frekuensinya berdasarkan stem, lalu tampilkan bentuk kata asli yang paling sering muncul di artikel.

### 3.2 Arsitektur & Konfigurasi Model SVM

```python
# Kerangka pipeline scikit-learn (disimpan sebagai .joblib + metadata versi)
from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.calibration import CalibratedClassifierCV

features = FeatureUnion([
    ("word_tfidf", TfidfVectorizer(
        ngram_range=(1, 2),
        min_df=2,
        max_df=0.95,
        sublinear_tf=True,
        max_features=30000,
    )),
    ("char_tfidf", TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=(3, 5),
        min_df=5,
        sublinear_tf=True,
        max_features=30000,
    )),
    # Opsional: ("inset_lexicon", InSetLexiconTransformer())
])

base_svm = LinearSVC(C=1.0, class_weight="balanced", random_state=42)
calibrated_svm = CalibratedClassifierCV(base_svm, method="sigmoid", cv=5)

pipeline = Pipeline([
    ("features", features),
    ("clf", calibrated_svm),
])
```

### 3.3 Rumus Explainability (K5), Top Kalimat (K6), dan Agregasi Artikel (K1)

1. **Probabilitas & Skor Kalimat:**
   * Dari `calibrated_svm.predict_proba(X)` diperoleh `[p_neg, p_neu, p_pos]`.
   * Skor polaritas kontinu tiap kalimat untuk *Sentiment Flow* (K3): `score_i = p_pos - p_neg` (rentang `-1` sampai `+1`).
2. **Explainability Kata/Frasa Pemicu (K5):**
   * Karena `CalibratedClassifierCV` melatih `k` estimator `LinearSVC` pada lipatan CV, ambil rata-rata matriks bobot `W = mean([cc.estimator.coef_ for cc in clf.calibrated_classifiers_], axis=0)` (atau simpan 1 `LinearSVC` tambahan yang dilatih di seluruh data latih khusus untuk inspeksi koefisien).
   * Untuk vektor fitur kalimat/artikel `x` (khusus bagian `word_tfidf` agar terbaca manusia), kontribusi tiap kata/bigram `j` terhadap kelas `c` adalah:
     $$\text{contrib}(j, c) = x_j \cdot W_{c, j}$$
   * Urutkan nilai positif terbesar untuk masing-masing kelas → tampilkan sebagai **Top Kata/Frasa Pemicu Sentimen**.
3. **Top Kalimat Paling Mewakili (K6):**
   * Hitung rata-rata `decision_function` tiap kalimat untuk kelas Positif dan kelas Negatif.
   * Kalimat dengan skor `decision_function` tertinggi (terjauh dari *hyperplane* ke sisi kelas tersebut) adalah kalimat paling kuat mewakili kelas tersebut.
4. **Agregasi Kalimat → Label Artikel (K1):**
   * Gunakan **Net Tone Tertimbang + Ambang Netral `τ`** (detail dasar ilmiah di [jawaban-analisis-lanjutan-pjbl.md](jawaban-analisis-lanjutan-pjbl.md)):
     * Beri bobot `w_judul` (awal: 2,5), `w_lead` untuk 2–3 kalimat pertama (awal: 1,5), dan `w_body = 1,0` untuk kalimat sisanya (nilai bobot dan `τ` wajib dituning di set validasi artikel).
     * Hitung net tone artikel:
       $$S = \frac{\sum_{i=1}^{s} w_i \cdot (p_i(\text{pos}) - p_i(\text{neg}))}{\sum_{i=1}^{s} w_i}$$
     * Jika `S ≥ τ` → **Positif**; jika `S ≤ -τ` → **Negatif**; selain itu → **Netral**.
     * **Keyakinan Rendah (*Low Confidence*):** tampilkan peringatan jika `|S|` berada dekat batas ambang `τ` atau rata-rata probabilitas maksimum kalimat rendah.

---

## 4. Strategi Dataset (Siap SVM Sekarang, Siap IndoBERT Nanti)

Karena Tahap 0 hanya membutuhkan **Tugas 1 (Polaritas Peristiwa Kalimat)**, beban pelabelan jauh lebih ringan dibanding rencana v3:

| Komponen Dataset | Target Jumlah | Sumber & Cara | Fungsi |
|---|---|---|---|
| **Data publik dasar** | ±12.000 kalimat | SmSA (IndoNLU) + NusaX-ID | Fondasi kosakata sentimen umum Indonesia |
| **Dataset berita berlabel (latih + validasi)** | **2.000–3.000 kalimat** (lintas kategori & portal) | Ambil dari korpus `id_newspapers_2018` / `indonesian_news_datasets` + scraping berita terbaru → *pre-labeling* otomatis (leksikon InSet / model publik / LLM gratis) → **verifikasi manusia** (Label Studio / Google Sheets) | Mengatasi *domain mismatch* berita |
| **Test set berita (murni manusia)** | **500–600 kalimat** | Dianotasi 2 orang independen, hitung **Cohen's Kappa (target ≥ 0,6)**, selesaikan konflik oleh anotator ke-3 | Evaluasi resmi performa nyata di berita (**jangan pernah masuk train**) |
| **Set evaluasi tingkat artikel** | **100–200 artikel** (50% dev, 50% test) | Labeli polaritas peristiwa utama per artikel oleh manusia | Tuning bobot judul/lead & ambang `τ`, serta membuktikan agregasi lebih baik dari *majority vote* |

> [!IMPORTANT]
> **Aturan Emas Penyimpanan Dataset (Wajib untuk Upgrade Tahap 3):**
> 1. **Selalu simpan teks kalimat asli (mentah, belum di-stem dan belum dihapus stopword-nya)** bersama metadata (`article_id`, `url`, `portal`, `category`, `is_title`, `sentence_index`, `label`, `annotator_agreement`).
> 2. **Split train/val/test berdasarkan `article_id` + deduplikasi MinHash LSH** agar kalimat dari artikel yang sama atau berita sindikasi Antara tidak bocor ke test set.
> 3. Saat melatih SVM, gunakan **`sample_weight`** lebih tinggi (misal `2.0–3.0`) untuk kalimat berita dibanding data SmSA (`1.0`) agar model lebih memprioritaskan pola bahasa berita.
> 4. Ketika nanti Anda naik ke **IndoBERT**, file dataset mentah yang sama persis ini bisa langsung dipakai *fine-tuning* tanpa anotasi ulang!

---

## 5. 7 Fondasi Arsitektur Wajib Agar Upgrade Tidak Bongkar Ulang

Terapkan 7 prinsip ini sejak hari pertama coding Tahap 0 agar semua fitur di 3 dokumen lama bisa masuk sebagai penambahan modul (*plug-in*):

| No | Fondasi | Implementasi Konkret di Tahap 0 | Dampak Saat Upgrade Nanti |
|---|---|---|---|
| **1** | **Abstraksi `SentimentPredictor`** | Buat kelas abstrak `SentimentPredictor` dengan `predict_sentences(sentences)`. Tahap 0 mengimplementasikan `SvmSentimentPredictor`. | Upgrade ke IndoBERT cukup menambah `IndoBertPredictor` (ONNX) dan mengganti variabel `MODEL_BACKEND` (atau menjalankan keduanya). |
| **2** | **Struktur modul terpisah** | Pisahkan paket: `scraper/`, `nlp/`, `ml/`, `analysis/`, `billing/`, `api/`, `workers/`. | Tidak ada kode ML di dalam file *routing* FastAPI; tiap modul mudah diganti dan diuji. |
| **3** | **Kolom `result` bertipe `JSONB` + `schema_version` + `model_version`** | Simpan hasil analisis (termasuk array prediksi kalimat) di PostgreSQL `JSONB`. | Menambah `entities`, `aspects`, `summary`, `keywords`, `title_vs_body`, `category` nanti cukup menambah kunci baru di JSON tanpa migrasi tabel. |
| **4** | **Versioning API `/v1` aditif saja** | Jangan pernah menghapus/mengubah tipe field lama di respons `/v1/analyses`. | Menambah fitur baru tidak merusak frontend maupun integrasi mitra. |
| **5** | **Adapter `PaymentProvider`** | Antarmuka `PaymentProvider` (`create_order`, `get_instructions`, `confirm`). Tahap 0 memakai `ManualQrisProvider` dengan tabel `orders` yang sudah punya kolom `provider`, `provider_reference`, `expires_at`. | Upgrade ke **Midtrans** cukup menambah `MidtransProvider` + 1 endpoint webhook tanpa menyentuh logika kredit. |
| **6** | **Skema siap B2B & asinkron** | Sediakan tabel `organizations`, tabel `jobs`, serta kolom `scopes` dan `environment` (`test`/`live`) di tabel `api_keys`. | Penambahan Dashboard Mitra, Batch API, Webhook HMAC, dan antrean Redis/worker nanti tidak butuh perombakan database. |
| **7** | ***Feature Flags* via `.env` + Automated Test + CI** | Kontrol fitur lanjutan lewat flag (misal `ENABLE_ENTITIES=false`, `ENABLE_BATCH=false`) dan jalankan `pytest` di GitHub Actions sejak Tahap 0. | Mencegah fitur baru merusak (*regression*) fitur Tahap 0 yang sudah berjalan. |

```text
# Contoh struktur direktori backend yang bersih dan siap upgrade
backend/
├── app/
│   ├── api/            # Router FastAPI (/v1/analyses, /auth, /orders, /admin)
│   ├── scraper/        # Validasi URL 8 lapis, SSRF guard, trafilatura, parser portal
│   ├── nlp/            # clean_sentences, preprocess_for_svm, preprocess_for_viz, lang detect
│   ├── ml/             # predictor.py (interface), svm_predictor.py, [nanti: indobert_predictor.py]
│   ├── analysis/       # aggregator, explainability, wordcloud/ngram, stats, [nanti: entities, textrank]
│   ├── billing/        # provider.py (interface), manual_qris.py, credits ledger, [nanti: midtrans.py]
│   └── db/             # SQLAlchemy models (users, orgs, api_keys, orders, analyses, jobs)
├── notebooks/          # Eksperimen SVM, ablasi fitur, evaluasi, benchmark kompleksitas
├── tests/              # unit, integration, ssrf security, behavioral checklist, fixtures HTML
└── openapi.yaml        # Spesifikasi OpenAPI 3 (API-first)
```

---

## 6. Skema API `/v1` & Contoh Respons JSON (Aditif)

Endpoint inti Tahap 0:
* `GET /v1/health` — status layanan, `model_backend`, `model_version`
* `POST /v1/analyses` — analisis berita dari URL (Web JWT atau `X-API-Key`)
* `POST /v1/analyses/text` — analisis dari teks + judul manual (fallback)
* `GET /v1/analyses/{id}` — ambil detail hasil analisis
* `GET /v1/usage` — sisa kuota & pemakaian periode berjalan

Contoh respons `POST /v1/analyses` (memuat 8 konten inti Tahap 0):

```json
{
  "id": "anl_01JSVM8X2K9M",
  "schema_version": "1.0",
  "model_version": "svm-linear-tfidf-v1.0",
  "article": {
    "url": "https://news.detik.com/berita/d-xxxxxxx/contoh",
    "portal": "detik.com",
    "title": "Harga Beras Naik, Pedagang Mengeluh",
    "published_at": "2026-12-08T08:15:00+07:00",
    "stats": {
      "word_count": 620,
      "sentence_count": 28,
      "reading_time_minutes": 3,
      "sentiment_density": 0.61
    }
  },
  "sentiment": {
    "label": "negative",
    "confidence": 0.78,
    "net_tone": -0.42,
    "low_confidence": false,
    "probabilities": { "positive": 0.08, "neutral": 0.14, "negative": 0.78 }
  },
  "distribution": {
    "counts": { "positive": 3, "neutral": 11, "negative": 14 },
    "percentages": { "positive": 10.7, "neutral": 39.3, "negative": 50.0 }
  },
  "sentiment_flow": [
    { "index": 0, "is_title": true, "label": "negative", "score": -0.82 },
    { "index": 1, "is_title": false, "label": "neutral", "score": 0.04 }
  ],
  "explainability": {
    "method": "linear_svm_coef",
    "top_positive_features": [
      { "term": "operasi pasar", "contribution": 0.29 },
      { "term": "stok aman", "contribution": 0.25 }
    ],
    "top_negative_features": [
      { "term": "naik", "contribution": 0.44 },
      { "term": "tidak stabil", "contribution": 0.31 }
    ]
  },
  "representative_sentences": {
    "positive": [
      { "index": 18, "text": "Pemerintah menyiapkan operasi pasar murah di lima titik.", "margin": 1.12 }
    ],
    "negative": [
      { "index": 4, "text": "Lonjakan harga beras membuat omzet pedagang anjlok drastis.", "margin": 1.68 }
    ]
  },
  "sentences": [
    {
      "index": 0,
      "text": "Harga Beras Naik, Pedagang Mengeluh.",
      "label": "negative",
      "confidence": 0.86,
      "score": -0.82,
      "top_terms": [{ "term": "naik", "contribution": 0.41 }]
    }
  ],
  "lexical": {
    "min_sentences_threshold": 3,
    "top_words": {
      "positive": [{ "word": "operasi", "count": 3 }],
      "negative": [{ "word": "harga", "count": 9 }, { "word": "naik", "count": 7 }]
    },
    "ngrams": {
      "bigram": {
        "positive": [{ "phrase": "operasi pasar", "count": 3 }],
        "negative": [{ "phrase": "harga beras", "count": 7 }]
      },
      "trigram": {
        "positive": [{ "phrase": "operasi pasar murah", "count": 2 }],
        "negative": [{ "phrase": "harga beras naik", "count": 5 }]
      }
    },
    "wordcloud": {
      "positive": [{ "text": "operasi", "value": 3 }],
      "negative": [{ "text": "harga", "value": 9 }]
    }
  },
  "processing_time_ms": 1450,
  "created_at": "2026-12-08T09:00:00+07:00"
}
```

> Saat upgrade di masa depan, fitur baru tinggal menambah field setingkat root seperti `"title_vs_body"`, `"entities"`, `"category"`, `"keywords"`, `"summary"` tanpa mengubah satu pun field di atas.

---

## 7. Arsitektur Hosting Rp0 (Super Ringan untuk SVM)

Karena model `TF-IDF + Linear SVM` berukuran hanya **±2–20 MB** dengan konsumsi RAM **< 200 MB** (tanpa PyTorch/Transformers/ONNX), opsi hosting gratis menjadi jauh lebih stabil dan cepat:

```mermaid
flowchart LR
    U["Pengguna Web"] --> FE["Frontend Next.js / React (Cloudflare Pages atau Netlify)"]
    P["Mitra API"] --> API
    FE -->|"JWT"| API["Backend FastAPI + scikit-learn SVM (HF Spaces Docker / Render / Koyeb)"]
    FE --> AUTH["Supabase Auth (Google OAuth / Email)"]
    API --> DB[("Supabase Postgres / Neon")]
    API --> ST["Supabase Storage (QRIS & Bukti Bayar)"]
    API --> NEWS["Portal Berita"]
    GH["GitHub + GitHub Actions"] -->|"pytest + Newman"| API
    GH --> FE
```

| Komponen | Pilihan Gratis (Rp0) | Kelebihan Versi SVM |
|---|---|---|
| **Frontend** | Cloudflare Pages / Netlify | Mendukung penggunaan komersial pada paket gratis (hindari Vercel Hobby karena non-komersial). |
| **Backend + SVM** | **Hugging Face Spaces (Docker)** *atau* **Render / Koyeb** gratis | Di HF Spaces (16 GB RAM) nyaris tanpa beban memori; di Render/Koyeb (512 MB RAM) **kini tetap muat dengan nyaman** sebagai cadangan instan. |
| **Database & Auth** | Supabase (Postgres 500 MB + Auth + Storage) atau Neon (1 GB) | Rate limit, cache URL (TTL 24 jam), dan job tersimpan di Postgres tanpa butuh Redis di Tahap 0. |
| **Training** | CPU laptop lokal / Kaggle CPU | Training + GridSearchCV selesai dalam detik–menit tanpa antre GPU. |
| **CI/CD** | GitHub Actions | Gratis untuk repo publik. |

---

## 8. Pemetaan 6 Mata Kuliah & Desain Eksperimen SVM

### 8.1 Artefak Minimum 6 Mata Kuliah (Tetap Terpenuhi Penuh di Tahap 0)

| Mata Kuliah | Peran & Artefak di Versi SVM-First |
|---|---|
| **Desain dan Penggunaan API** | Spesifikasi `openapi.yaml` (OpenAPI 3), versioning `/v1`, autentikasi API key ter-hash, rate limiting & kuota, format error RFC 7807, desain *adapter* pembayaran. |
| **Praktikum Desain dan Penggunaan API** | Backend FastAPI live publik, Swagger UI / ReDoc, **Postman Collection**, contoh klien (Python/JS), konsumsi API eksternal (Supabase Auth). |
| **Pemrosesan Bahasa Alami** | Scraping & pembersihan boilerplate, segmentasi kalimat Indonesia, 2 jalur preprocessing (SVM vs visualisasi, negasi dipertahankan), n-gram, TF-IDF, Panduan Anotasi, dataset berita + laporan EDA. |
| **Pengenalan Pola** | Ekstraksi fitur (word/char TF-IDF + opsional leksikon InSet), **matriks eksperimen SVM lengkap** (kernel, fitur, ablasi preprocessing, `sample_weight`, kalibrasi ECE), confusion matrix, uji signifikansi McNemar, dan *explainability* koefisien SVM. |
| **Analisis Algoritma** | Analisis kompleksitas Big-O & **benchmark empiris** (panjang artikel 200–5.000 kata): Linear SVM `O(nnz)` vs RBF SVM `O(n_sv · d)`, Sastrawi tanpa cache vs `lru_cache`, `Counter` + min-heap `O(V log k)` vs full sort `O(V log V)`, agregasi `O(s)`, token bucket `O(1)`, SHA-256 cache `O(1)`. |
| **Pengujian Perangkat Lunak** | Test Plan, unit test (`pytest`), integration test, API/contract test (Postman/Newman), uji keamanan SSRF, *behavioral test* model (CheckList: MFT, Invariance, Directional), CI GitHub Actions, dan UAT. |

### 8.2 Desain Eksperimen Pengenalan Pola (Fokus Mendalam di SVM)

Meskipun produksi hanya menjalankan **1 model (Linear SVM terkalibrasi)**, laporan Pengenalan Pola tetap kuat secara ilmiah melalui 5 eksperimen sistematis berikut (semuanya dievaluasi pada **test set SmSA** dan **test set berita buatan sendiri** dengan metrik utama **F1-macro** + interval kepercayaan bootstrap 95%):

| Eksperimen | Variasi yang Dibandingkan | Pertanyaan Ilmiah yang Dijawab |
|---|---|---|
| **E1 – Kernel SVM** | **Linear SVM** vs **RBF SVM** vs **Polynomial SVM** | Apakah batas linear di ruang TF-IDF berdimensi tinggi lebih akurat dan jauh lebih cepat dibanding kernel non-linear? |
| **E2 – Representasi Fitur** | Word Unigram vs Word (1–2) vs Word (1–2) + Char (3–5) vs + Fitur Leksikon InSet | Seberapa besar kenaikan F1-macro dari bigram negasi, *subword* karakter, dan leksikon? |
| **E3 – Ablasi Preprocessing** | Dengan vs tanpa stemming Sastrawi; stopword standar vs pertahankan negasi vs *negation tagging* | Membuktikan dampak mempertahankan negasi dan efek stemming pada teks berita formal. |
| **E4 – Mengatasi Domain Mismatch** | Latih di SmSA saja vs Berita saja vs Gabungan vs **Gabungan + `sample_weight` berita** | Mengukur besarnya penurunan akibat *domain mismatch* dan efektivitas pembobotan data berita. |
| **E5 – Kalibrasi & Agregasi** | Tanpa kalibrasi vs Platt scaling (`sigmoid`) vs `isotonic` (ukur **ECE & Brier score**); agregasi *majority vote* vs *net tone* tertimbang | Membuktikan skor keyakinan (%) bermakna dan agregasi berbobot judul/lead unggul di tingkat artikel. |

> [!TIP]
> **Saran untuk tabel pembanding laporan (tidak perlu di-deploy):** tambahkan 3 baseline super ringan di notebook eksperimen—**Leksikon InSet**, **Multinomial Naive Bayes**, dan **Logistic Regression** (masing-masing hanya 3–5 baris kode di `scikit-learn`)—lalu lakukan **McNemar's test** untuk membuktikan secara statistik keunggulan Linear SVM terpilih.
>
> **Konfirmasi wajib ke dosen:** pastikan sejak minggu pertama bahwa dosen Pengenalan Pola & NLP menyetujui penggunaan algoritma klasik (SVM) tanpa kewajiban Deep Learning (IndoBERT).

---

## 9. Peta Jalan Upgrade Penuh (Setelah Tahap 0 Selesai 100%)

Setelah Tahap 0 lulus seluruh checklist di [Bagian 10.2](#102-checklist-gerbang-upgrade-akhir-tahap-0), Anda dapat menambahkan seluruh fitur dari [analisis-ide-proyek-pjbl.md](analisis-ide-proyek-pjbl.md), [jawaban-analisis-lanjutan-pjbl.md](jawaban-analisis-lanjutan-pjbl.md), dan [revisi-rencana-tanpa-anggaran-pjbl.md](revisi-rencana-tanpa-anggaran-pjbl.md) dalam **3 tahap berurutan**:

```mermaid
flowchart LR
    T0["Tahap 0: SVM-Only 100% Selesai\n(8 Konten Inti + Platform + 6 MK)"] --> T1["Upgrade 1: Fitur Produk, Konten Tambahan & B2B\n(Tetap SVM, Rp0)"]
    T1 --> T2["Upgrade 2: Pembayaran Otomatis & Skala\n(Midtrans, Redis, VM Mahasiswa)"]
    T2 --> T3["Upgrade 3: Naik Kelas Model ke IndoBERT\n(ONNX INT8, NER, Entitas + Aspek Penuh)"]
```

### 9.1 Tahap Upgrade 1 — Fitur Produk, Konten Tambahan & B2B (Tetap Pakai SVM, Rp0)

| Kelompok | Fitur dari Dokumen v1–v3 | Catatan Implementasi (Mulus di Atas Tahap 0) |
|---|---|---|
| **Konten Sentimen Tambahan** | • **Perbandingan Judul vs Isi** (indikasi clickbait)<br>• **Perbandingan Framing Antar-Portal** (2–3 URL sekaligus)<br>• **Klasifikasi Kategori/Topik Berita** (model SVM ke-2)<br>• **Ringkasan Otomatis (TextRank)** & **Kata Kunci (YAKE)**<br>• **Sentimen Entitas & Aspek Versi Klasik** (kamus pantauan + regex + *clause inheritance* + `OneVsRestClassifier(LinearSVC)`)<br>• **Deteksi Emosi 5 Kelas** (model SVM ke-3 dari EmoT — opsional)<br>• **Dashboard Global / Tren** (per portal, per kategori, kata pembeda *log-odds*) | Cukup tambah modul di `analysis/` dan kunci baru di JSONB `result` (aditif). Karena SVM sangat cepat, perbandingan 3–5 URL sekaligus tetap lancar di hosting gratis. |
| **UX & Keandalan Ekstraksi** | • **Parser khusus 5–10 portal besar (Tier A)** + uji *fixture* HTML & *smoke test* RSS mingguan<br>• **Pratinjau ekstraksi di zona ragu** sebelum potong kredit<br>• **Proses asinkron + indikator progres** (`202 Accepted` + polling `jobs`)<br>• **Demo tanpa login** (2–3 contoh artikel ter-cache)<br>• **Riwayat analisis** per akun<br>• **Tombol umpan balik "Hasil kurang tepat?"** (*feedback loop* → data retraining)<br>• **Peringatan jenis konten** (opini, advertorial, hiburan) & **Status verifikasi Dewan Pers**<br>• **Ekspor laporan PDF** (di sisi browser) & **Tautan berbagi hasil** (cuplikan saja) | Menggunakan tabel `analyses` & `jobs` yang sudah disiapkan sejak Tahap 0. |
| **Layanan B2B & Developer** | • **Dashboard Mitra tanpa coding** (unggah CSV/daftar URL, rekap periode, daftar entitas pantauan, ekspor CSV/Excel)<br>• **Batch API** (maks. 20 URL/request) + **Webhook bertanda tangan HMAC-SHA256**<br>• **Developer Portal** (Scalar/ReDoc, *quick start*, contoh Python/JS/PHP, katalog error)<br>• **SDK Python tipis** & **Integrasi Google Sheets** (`=SENTIMEN(A2)`)<br>• **Dashboard monitoring model sederhana** & **Status page** (`/v1/health`)<br>• **Monitoring isu RSS versi mini** (GitHub Actions cron harian + alert email/Telegram)<br>• **Load test (Locust/k6), E2E UI test (Playwright), dan UAT nyata (SUS)** | Menggunakan tabel `organizations` dan kolom `scopes` pada `api_keys` yang sudah ada sejak Tahap 0. |

### 9.2 Tahap Upgrade 2 — Pembayaran Otomatis & Infrastruktur Skala Lebih Besar

| Fitur dari Dokumen v1–v3 | Cara Aktivasi Tanpa Bongkar Ulang |
|---|---|
| **Pembayaran Otomatis Midtrans** (Sandbox → Production, QRIS/e-wallet/VA) | Tambah kelas `MidtransProvider` (mengimplementasikan `PaymentProvider`) + endpoint `POST /webhooks/midtrans` dengan verifikasi `SHA-512` + cek ganda API status + job rekonsiliasi harian. Logika tabel `orders` dan buku besar kredit tidak berubah. |
| **Cache & Rate Limit di Redis** (Upstash Redis gratis) | Ganti penyimpanan rate limit & cache dari Postgres ke Redis (token bucket / sliding window). |
| **Infrastruktur Tanpa *Cold Start*** | Pindah backend Docker ke VM gratis mahasiswa (**Azure for Students** kredit USD 100 tanpa kartu kredit) + domain `.my.id` murah / benefit GitHub Student Pack. |

### 9.3 Tahap Upgrade 3 — Naik Kelas ke IndoBERT & Sentimen Entitas Kontekstual

| Fitur dari Dokumen v1–v3 | Cara Aktivasi Tanpa Bongkar Ulang |
|---|---|
| **IndoBERT-base / IndoBERT-lite (ONNX INT8)** | Latih di GPU gratis **Kaggle** menggunakan **dataset kalimat berita mentah** yang sudah Anda simpan di Tahap 0 (strategi 2 tahap: SmSA → berita + *temperature scaling*, opsional DAPT/Self-training). Bungkus di `IndoBertPredictor`, unggah ke HF Hub, lalu aktifkan via `MODEL_BACKEND=indobert`. |
| **Peran Baru SVM** | Model SVM dari Tahap 0 **tetap dipakai** sebagai: (1) *fallback* otomatis saat server sibuk/RAM terbatas, (2) model **tier API Basic / Sandbox**, dan (3) **baseline ilmiah** untuk mengukur kenaikan F1 IndoBERT! |
| **NER IndoBERT + Sentimen Entitas *Sentence-Pair* + Aspek Multi-Label (F3 Penuh)** | Tambahkan anotasi Tugas 2 & 3 pada sampel pasangan `(kalimat, entitas)`, fine-tune model NER + *sentence-pair* + aspek, lalu aktifkan flag `ENABLE_ENTITIES=true` dan `ENABLE_ASPECTS=true`. |

### 9.4 Tetap *Won't Have* (Di Luar Ruang Lingkup Proyek Ini)

Mengikuti daftar di [revisi-rencana-tanpa-anggaran-pjbl.md](revisi-rencana-tanpa-anggaran-pjbl.md#L895-L911): ekstraksi frasa aspek bebas (ASTE / L3), crawling massal seluruh portal, monitoring 24/7 lintas ratusan portal, MLOps retraining otomatis, ekstensi browser, aplikasi mobile native, multi-bahasa, kartu kredit/*auto-debit*, dan bot otomatisasi WhatsApp tidak resmi.

---

## 10. Jadwal Kerja Tahap 0 & Gerbang Upgrade

Karena beban training GPU, ONNX, NER, dan anotasi entitas/aspek dihilangkan dari Tahap 0, proyek versi SVM-Only dapat diselesaikan dengan jauh lebih nyaman dalam **12–14 hari** (sehingga bila total durasi 21 hari, Anda punya **7 hari penuh** untuk masuk ke Tahap Upgrade 1 atau mematangkan pengujian & UAT).

### 10.1 Jadwal Tahap 0 (Hari 1–14)

| Hari | Fokus | Aktivitas Utama (Paralel) | Luaran |
|---|---|---|---|
| **1–2** | Fondasi & Kontrak | Konfirmasi ke dosen (SVM klasik + QRIS manual + hosting Rp0); kunci 8 konten inti + 7 fondasi arsitektur; tulis `openapi.yaml` & skema DB (Supabase/Neon); setup repo + CI; finalisasi Panduan Anotasi Tugas 1; siapkan QRIS usaha mikro & nomor WA admin | `openapi.yaml`, ERD/DB, repo + CI, Panduan Anotasi |
| **3–5** | Dataset & Kerangka Sistem | Kumpulkan korpus berita + deduplikasi MinHash → pre-labeling → kalibrasi & verifikasi dataset berita (simpan teks mentah!) + set evaluasi artikel; bangun validasi URL 8 lapis + anti-SSRF + scraper `trafilatura` + input teks; bangun skeleton FastAPI (Supabase Auth, kredit atomik, API key, rate limit, QRIS + admin) | Dataset berita v1, scraper + validasi URL, skeleton API |
| **6–9** | Eksperimen SVM & Integrasi Penuh | Jalankan seluruh eksperimen E1–E5 di notebook (kernel, fitur, ablasi negasi/stemming, `sample_weight`, kalibrasi ECE, agregasi artikel, baseline pembanding); simpan artefak `.joblib` terbaik ke `SvmSentimentPredictor`; implementasikan **8 konten analisis inti (K1–K8)** di backend & frontend (termasuk halaman bayar QRIS + WA, dashboard admin, halaman legal) | Model SVM terkalibrasi + notebook eksperimen, web & API terintegrasi lokal |
| **10–12** | Deploy Rp0 & Pengujian Lengkap | Deploy backend ke HF Spaces / Render, frontend ke Cloudflare Pages / Netlify; jalankan unit test, integration test, Newman API test, SSRF security test, CheckList behavioral test, dan uji nyata alur 3 kredit gratis → QRIS → approval admin; buat benchmark kompleksitas algoritma & dokumentasi (Postman, contoh klien, Datasheet/Model Card) | **Tahap 0 live publik (Rp0), teruji, artefak 6 MK terpenuhi** |
| **13–14** | Stabilisasi & **Gerbang Upgrade** | Perbaiki bug temuan uji, lakukan UAT awal, lalu cek checklist Gerbang Upgrade [10.2](#102-checklist-gerbang-upgrade-akhir-tahap-0) untuk memutuskan masuk ke **Tahap Upgrade 1** atau fokus finalisasi laporan & presentasi | **Tahap 0 selesai 100%** + keputusan upgrade |

### 10.2 Checklist Gerbang Upgrade (Akhir Tahap 0)

Baru boleh mengambil fitur dari **Bagian 9 (Tahap Upgrade 1–3)** apabila **seluruh poin berikut sudah 100% hijau**:

- [ ] Seluruh **8 konten sentimen inti (K1–K8)** tampil akurat di halaman hasil web dan respons JSON `/v1/analyses`.
- [ ] Validasi URL 8 lapis + anti-SSRF + scraping `trafilatura` + fallback input teks manual lulus seluruh test case.
- [ ] Alur 3 kredit gratis → habis → buat pesanan QRIS → konfirmasi WA → admin setujui → kredit bertambah sudah diuji nyata tanpa *race condition*.
- [ ] Partner API (`X-API-Key`, rate limit, kuota, Swagger UI, Postman Collection) berjalan di URL publik.
- [ ] Eksperimen SVM (E1–E5) pada test set berita & evaluasi agregasi artikel sudah menghasilkan angka lengkap dan terkalibrasi.
- [ ] Seluruh **7 fondasi arsitektur** ([Bagian 5](#5-7-fondasi-arsitektur-wajib-agar-upgrade-tidak-bongkar-ulang)) sudah terpasang (antarmuka `SentimentPredictor`, dataset teks mentah tersimpan, `JSONB`, adapter `PaymentProvider`, tabel `organizations`/`jobs`, dan CI hijau).

---

## 11. Langkah Aksi Mulai Hari Ini

1. **Konfirmasi ke dosen pengampu** (khususnya Pengenalan Pola & NLP) bahwa pendekatan **SVM-First** dengan eksperimen fitur/kernel/kalibrasi yang mendalam dan pembayaran QRIS manual sudah disetujui.
2. **Siapkan akun layanan Rp0:** GitHub, Supabase (atau Neon), Cloudflare Pages (atau Netlify), dan Hugging Face Spaces (atau Render/Koyeb), serta QRIS usaha mikro & nomor WA admin.
3. **Mulai 3 jalur kerja paralel di Hari 1–2:**
   * **Jalur ML/NLP:** kumpulkan 2.000–3.000 kalimat berita lintas kategori + 500–600 kalimat test set, simpan dalam format teks mentah asli, lalu mulai verifikasi label Tugas 1.
   * **Jalur Backend/API:** kunci `openapi.yaml`, skema DB dengan 7 fondasi arsitektur, validasi URL 8 lapis + anti-SSRF, dan *adapter* `ManualQrisProvider`.
   * **Jalur Frontend/QA:** bangun wireframe halaman input URL/teks + halaman hasil 8 konten inti, dan siapkan *fixture* HTML portal untuk pengujian otomatis.

---

*Dokumen ini adalah pembaruan versi 4 (SVM-First & Tanpa Anggaran) yang merujuk dan menyelaraskan [analisis-ide-proyek-pjbl.md](analisis-ide-proyek-pjbl.md), [jawaban-analisis-lanjutan-pjbl.md](jawaban-analisis-lanjutan-pjbl.md), dan [revisi-rencana-tanpa-anggaran-pjbl.md](revisi-rencana-tanpa-anggaran-pjbl.md).*

# Analisis Kelayakan Ide Proyek PjBL

## Sistem Analisis Sentimen Pemberitaan pada Portal Berita Online Indonesia

> Dokumen ini berisi analisis kelayakan, tingkat kesulitan, estimasi waktu (14–21 hari), pemetaan 6 mata kuliah, saran peningkatan, rancangan arsitektur dan API, rekomendasi dataset, strategi pengujian, serta risiko proyek.

---

## Daftar Isi

1. [Ringkasan Eksekutif](#1-ringkasan-eksekutif)
2. [Pemahaman Ide dan Alur Sistem](#2-pemahaman-ide-dan-alur-sistem)
3. [Analisis Kelayakan (Feasibility)](#3-analisis-kelayakan-feasibility)
4. [Catatan Kritis terhadap Ide (Wajib Dibaca)](#4-catatan-kritis-terhadap-ide-wajib-dibaca)
5. [Pemetaan 6 Mata Kuliah ke Proyek](#5-pemetaan-6-mata-kuliah-ke-proyek)
6. [Tingkat Kesulitan per Komponen](#6-tingkat-kesulitan-per-komponen)
7. [Konten Hasil Analisis (Yang Diminta + Saran Tambahan)](#7-konten-hasil-analisis-yang-diminta--saran-tambahan)
8. [Rekomendasi Dataset](#8-rekomendasi-dataset)
9. [Rancangan Model (NLP + Pengenalan Pola)](#9-rancangan-model-nlp--pengenalan-pola)
10. [Rancangan Arsitektur Sistem](#10-rancangan-arsitektur-sistem)
11. [Rancangan API dan Model Bisnis (Partner API + Kuota Web)](#11-rancangan-api-dan-model-bisnis-partner-api--kuota-web)
12. [Rancangan Basis Data](#12-rancangan-basis-data)
13. [Strategi Pengujian Perangkat Lunak](#13-strategi-pengujian-perangkat-lunak)
14. [Rencana Waktu 14 dan 21 Hari](#14-rencana-waktu-14-dan-21-hari)
15. [Pembagian Peran Tim](#15-pembagian-peran-tim)
16. [Risiko dan Mitigasi](#16-risiko-dan-mitigasi)
17. [Saran Improvement Tambahan](#17-saran-improvement-tambahan)
18. [Rekomendasi Tech Stack](#18-rekomendasi-tech-stack)
19. [Pertanyaan yang Perlu Dikonfirmasi ke Dosen](#19-pertanyaan-yang-perlu-dikonfirmasi-ke-dosen)
20. [Kesimpulan](#20-kesimpulan)

---

## 1. Ringkasan Eksekutif

| Aspek | Penilaian |
|---|---|
| **Bisa diimplementasikan?** | ✅ **Ya, sangat bisa.** Semua komponen (scraping, preprocessing, model, visualisasi, API berbayar, kuota) sudah punya teknologi dan library yang matang. |
| **Tingkat kesulitan keseluruhan** | 🟠 **Sedang – Menengah Atas** (sekitar 6.5/10 untuk mahasiswa semester 5). Bagian tersulit **bukan** modelnya, melainkan **dataset berlabel domain berita**, **scraping yang andal**, dan **sistem pembayaran/kuota**. |
| **Bisa selesai dalam 14 hari?** | ⚠️ **Bisa, tapi hanya versi MVP** (fitur inti saja, pembayaran mode sandbox, model memakai fine-tuned yang sudah ada + model klasik). |
| **Bisa selesai dalam 21 hari?** | ✅ **Bisa dengan nyaman** untuk tim 4–5 orang, termasuk fine-tuning IndoBERT, dashboard mitra, pengujian lengkap, dan deployment. |
| **Kecocokan dengan 6 mata kuliah** | ✅ **Sangat cocok.** Setiap mata kuliah punya peran nyata dan menghasilkan artefak yang bisa dinilai (lihat [Bagian 5](#5-pemetaan-6-mata-kuliah-ke-proyek)). |
| **Syarat utama keberhasilan** | Scope dikunci sejak awal (MoSCoW), desain API dibuat lebih dulu (*API-first*), dan pelabelan data dimulai **di hari pertama**. |

---

## 2. Pemahaman Ide dan Alur Sistem

Alur yang Anda rancang:

```mermaid
flowchart LR
    A["Pengguna memasukkan URL berita"] --> B["Validasi URL dan cek kuota"]
    B --> C["Scraping / ekstraksi artikel"]
    C --> D["Pembersihan boilerplate"]
    D --> E["Preprocessing NLP"]
    E --> F["Model klasifikasi sentimen"]
    F --> G["Agregasi dan analisis lanjutan"]
    G --> H["Visualisasi di web: label, wordcloud, top kata, n-gram, dll"]
    G --> I["Respons JSON via Partner API"]
```

Ada **dua kanal** pengguna:

1. **Web (B2C)** – pengguna umum, gratis 3 kali analisis, selebihnya bayar.
2. **Partner API (B2B)** – mitra (media monitoring, humas instansi, peneliti, agensi PR) yang mengakses model via API key berbayar / terbatas.

Ini adalah pola produk **"AI-as-a-Service"** yang realistis dan memang dipakai di industri (contoh: layanan *media monitoring* seperti yang dipakai tim humas/PR).

---

## 3. Analisis Kelayakan (Feasibility)

### 3.1 Kelayakan Teknis ✅

| Kebutuhan | Solusi yang tersedia | Status |
|---|---|---|
| Scraping artikel dari URL apa pun | `trafilatura`, `newspaper4k`, `BeautifulSoup`, `httpx` + parser khusus per portal | Matang |
| Preprocessing bahasa Indonesia | `Sastrawi` (stemming), daftar stopword Tala, kamus *colloquial Indonesian lexicon*, `nltk` | Matang |
| Model sentimen bahasa Indonesia | IndoBERT (`indobenchmark/indobert-base-p1`), TF-IDF + SVM/Logistic Regression/Naive Bayes | Matang |
| Visualisasi | `wordcloud2.js` / `react-wordcloud`, Chart.js / Recharts / ECharts | Matang |
| API berbayar + rate limit | FastAPI + Redis (token bucket / sliding window), API key ter-hash | Matang |
| Pembayaran | **Midtrans Sandbox** / **Xendit Test Mode** (gratis, tanpa uang sungguhan) | Matang |
| Training GPU | Google Colab / Kaggle Notebook (GPU gratis) | Tersedia |

### 3.2 Kelayakan Waktu ⚠️ → ✅

- **14 hari**: realistis untuk MVP jika tim ≥ 4 orang dan bekerja paralel.
- **21 hari**: realistis untuk versi lengkap yang siap dipresentasikan ke mitra.

### 3.3 Kelayakan Akademik ✅

Proyek ini menghasilkan banyak artefak yang dapat dinilai: dataset berlabel + panduan anotasi, notebook eksperimen dan perbandingan model, dokumen spesifikasi OpenAPI, laporan analisis kompleksitas algoritma, dokumen rencana dan laporan pengujian, serta aplikasi yang ter-deploy.

### 3.4 Kelayakan Hukum & Etika ⚠️ (perlu perhatian)

- **Hak cipta berita**: jangan menampilkan ulang / menyimpan teks berita lengkap secara publik. Simpan **URL, metadata, dan hasil analisis** saja; teks lengkap cukup disimpan sementara (cache) untuk proses.
- **robots.txt & Terms of Service** portal: scraping hanya untuk URL yang diminta pengguna (bukan crawling massal) sudah jauh lebih aman. Gunakan *User-Agent* yang jujur dan batasi frekuensi request.
- **Data pribadi pengguna**: patuhi prinsip UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi (simpan data seperlunya, password di-hash, API key di-hash).
- **Pembayaran**: untuk proyek kuliah, gunakan **mode sandbox**. Mode produksi payment gateway umumnya memerlukan verifikasi badan usaha/identitas.

---

## 4. Catatan Kritis terhadap Ide (Wajib Dibaca)

Berikut beberapa hal di ide awal yang perlu **diluruskan/diperjelas** agar sistem benar secara metodologi dan tidak bermasalah saat presentasi.

### 4.1 ❗ "Top 15 kata per kelas" dan "N-gram per kelas" dari **satu** berita

Satu berita biasanya diprediksi menjadi **satu label** (misal: negatif). Lalu dari mana kata-kata "kelas positif"-nya?

**Solusi yang direkomendasikan: analisis tingkat kalimat (sentence-level).**

1. Artikel dipecah menjadi kalimat (atau paragraf).
2. Setiap kalimat diklasifikasikan: positif / negatif / netral.
3. **Label artikel** = hasil agregasi seluruh kalimat (misal: rata-rata probabilitas berbobot, dengan bobot lebih besar untuk judul dan paragraf pertama/lead).
4. **Top kata, wordcloud, bigram, trigram per kelas** dihitung dari kumpulan kalimat yang masuk ke kelas tersebut.

Keuntungan tambahan:
- Mengatasi batas panjang input IndoBERT (maks. 512 token) karena artikel panjang tidak perlu dipotong.
- Memungkinkan fitur **"alur sentimen"** (sentiment flow) dan **highlight kalimat** di web.
- Algoritma agregasi menjadi bahan bahasan untuk **Analisis Algoritma**.

Selain itu, sediakan juga **Dashboard Global** (agregat seluruh berita yang pernah dianalisis + dataset training), sehingga top kata & n-gram per kelas juga bisa dilihat dalam skala besar, misalnya per portal atau per kategori berita.

### 4.2 ❗ Gunakan 3 kelas: Positif, Negatif, **Netral**

Sebagian besar kalimat berita bersifat **informatif/netral** ("Rapat digelar pukul 10.00 WIB di Gedung DPR"). Jika hanya ada 2 kelas, model terpaksa memaksakan kalimat netral menjadi positif/negatif sehingga hasilnya menyesatkan. Visualisasi tetap bisa difokuskan ke positif vs negatif sesuai keinginan Anda.

### 4.3 ❗ Definisikan "sentimen berita" dengan jelas

"Sentimen" pada berita bisa berarti:
- (a) **nada/tone pemberitaan** (cara penulis menyampaikan), atau
- (b) **polaritas peristiwa** yang diberitakan (bencana = negatif, prestasi = positif), atau
- (c) **sentimen terhadap entitas tertentu** (tokoh/instansi).

Pilih satu definisi utama (rekomendasi: **(b) polaritas isi kalimat**, karena paling mudah dilabeli secara konsisten), tuliskan dalam **Panduan Anotasi**, dan jadikan (c) sebagai fitur tambahan (lihat [7.2](#72-saran-konten-tambahan)).

### 4.4 ❗ Domain mismatch dataset

Dataset sentimen bahasa Indonesia yang populer (misal SmSA) berasal dari **ulasan/komentar**, bukan berita. Model yang dilatih hanya dengan data ulasan akan menurun performanya pada teks berita yang formal. **Solusi**: buat dataset berita berlabel sendiri (skala kecil-menengah) dan gabungkan dengan dataset publik. Detail di [Bagian 8](#8-rekomendasi-dataset).

### 4.5 ❗ Kuota "3 kali gratis" harus terikat ke akun

Jika kuota hanya dilacak dengan cookie/IP, pengguna bisa mengakalinya (mode incognito, ganti jaringan, VPN). **Rekomendasi**: pengguna wajib login (Google OAuth / email terverifikasi) untuk mendapat **3 kredit gratis per akun**. Opsional: izinkan 1 kali percobaan tanpa login (dilacak dengan IP + cookie) sebagai "demo".

Tentukan juga aturan berikut sejak awal:
- Apakah analisis yang **gagal** (scraping gagal) memotong kuota? → **Sebaiknya tidak.**
- Apakah menganalisis **URL yang sama** dua kali memotong kuota? → Rekomendasi: hasil diambil dari cache dan **tidak** memotong kuota jika dalam 24 jam.

### 4.6 ❗ Preprocessing berbeda untuk model vs visualisasi

- **IndoBERT**: preprocessing **minimal** (hapus URL/boilerplate, normalisasi spasi). Jangan di-stem dan jangan hapus stopword, karena konteks penting bagi transformer.
- **Model klasik (TF-IDF) & visualisasi (wordcloud, top kata, n-gram)**: preprocessing **lengkap** (case folding, hapus stopword, stemming opsional).
- **Jangan hapus kata negasi** ("tidak", "bukan", "belum", "jangan", "tanpa") dari daftar stopword. Jika dihapus, "tidak baik" menjadi "baik" dan bigram "tidak layak" hilang.
- Tambahkan **stopword domain berita**: "kata", "ujar", "ujarnya", "jelasnya", "menurut", "detikcom", "kompas.com", "baca juga", "advertisement", "scroll to continue with content", "simak video", "halaman", dan sejenisnya.

---

## 5. Pemetaan 6 Mata Kuliah ke Proyek

```mermaid
flowchart TD
    P["Sistem Analisis Sentimen Berita"]
    P --> A["Desain dan Penggunaan API"]
    P --> B["Praktikum Desain dan Penggunaan API"]
    P --> C["Pemrosesan Bahasa Alami"]
    P --> D["Analisis Algoritma"]
    P --> E["Pengenalan Pola"]
    P --> F["Pengujian Perangkat Lunak"]
    A --> A1["Spesifikasi OpenAPI, versioning, auth, rate limit, tier"]
    B --> B1["Implementasi FastAPI, Swagger, Postman, SDK contoh"]
    C --> C1["Scraping teks, preprocessing, n-gram, NER, ringkasan"]
    D --> D1["Kompleksitas pipeline, benchmark, optimasi"]
    E --> E1["Ekstraksi fitur, klasifikasi, evaluasi, perbandingan model"]
    F --> F1["Unit, integrasi, API, beban, pengujian model, UAT"]
```

| Mata Kuliah | Peran dalam Proyek | Artefak / Luaran yang Dinilai |
|---|---|---|
| **Desain dan Penggunaan API** | Merancang API secara *API-first*: resource & endpoint RESTful, versioning (`/v1`), autentikasi API key, otorisasi berbasis tier/paket, rate limiting & kuota, format error standar (RFC 7807), header rate limit, idempotensi pembayaran, webhook, kebijakan keamanan. | Dokumen **OpenAPI 3** (`openapi.yaml`), dokumen desain API, diagram arsitektur, kebijakan tier & pricing, *API governance* (penamaan, status code). |
| **Praktikum Desain dan Penggunaan API** | Mengimplementasikan API tersebut: FastAPI, middleware API key & rate limit (Redis), endpoint analisis, endpoint usage, webhook pembayaran, dokumentasi interaktif (Swagger UI / ReDoc), **menggunakan** API pihak ketiga (Midtrans/Xendit, Google OAuth). | Kode API berjalan, Swagger UI, **Postman Collection**, contoh SDK/klien (Python & JavaScript), portal developer sederhana untuk mitra. |
| **Pemrosesan Bahasa Alami** | Ekstraksi & pembersihan teks berita, segmentasi kalimat, tokenisasi, normalisasi kata tidak baku, stopword removal, stemming, n-gram (bigram/trigram), TF-IDF, ekstraksi kata kunci, NER (entitas), ringkasan otomatis, fine-tuning IndoBERT. | Modul pipeline preprocessing, notebook eksplorasi data (EDA), analisis n-gram, panduan anotasi, model IndoBERT ter-fine-tune. |
| **Analisis Algoritma** | Menganalisis kompleksitas waktu & ruang setiap tahap pipeline, membandingkan algoritma alternatif (top-k dengan heap vs sorting, algoritma rate limiting, stemming dengan vs tanpa memoization, agregasi sentimen), serta benchmark empiris terhadap panjang artikel. | **Laporan analisis kompleksitas** (notasi Big-O + grafik benchmark empiris), justifikasi pemilihan algoritma, hasil optimasi (sebelum vs sesudah). |
| **Pengenalan Pola** | Ekstraksi fitur (Bag-of-Words, TF-IDF, n-gram, embedding), pelatihan dan perbandingan classifier (Naive Bayes, Logistic Regression, SVM, Random Forest, IndoBERT), validasi silang, tuning hyperparameter, evaluasi (akurasi, presisi, recall, F1 macro, confusion matrix), penanganan ketidakseimbangan kelas, opsional clustering topik. | Notebook eksperimen, **tabel perbandingan model**, confusion matrix, kurva learning, model terpilih yang diekspor (`.joblib` / `.onnx` / HF format). |
| **Pengujian Perangkat Lunak** | Rencana pengujian, unit test, integration test, API/contract test, pengujian beban, pengujian keamanan dasar, **pengujian model ML** (behavioral testing), pengujian UI end-to-end, UAT dengan mitra, CI otomatis. | **Test Plan**, test case (black-box & white-box), laporan coverage, laporan load test, laporan UAT, pipeline CI (GitHub Actions). |

### 5.1 Detail Konten Analisis Algoritma (contoh yang bisa dibahas)

Misalkan panjang artikel = *n* token, jumlah kalimat = *s*, kosakata unik = *V*, jumlah top kata = *k*.

| Tahap / Masalah | Algoritma | Kompleksitas | Bahan Perbandingan |
|---|---|---|---|
| Tokenisasi & case folding | Linear scan | O(n) | – |
| Normalisasi kata tidak baku | Lookup kamus (hash map) | O(n) rata-rata | Hash map vs list linear O(n·m) |
| Stopword removal | Set lookup | O(n) | `set` vs `list` (O(1) vs O(m) per kata) |
| Stemming Sastrawi | Rule-based + kamus | Mahal per kata | **Tanpa cache vs memoization** (`lru_cache`) → percepatan signifikan karena kata berulang |
| Hitung frekuensi & n-gram | Hash map (Counter) | O(n) | – |
| Top-*k* kata | Min-heap | O(V log k) | vs full sort O(V log V) |
| Agregasi sentimen kalimat | Weighted average / majority vote | O(s) | Majority vote vs rata-rata probabilitas berbobot (judul & lead) |
| Ringkasan TextRank | Graf kemiripan kalimat + PageRank | O(s²) untuk matriks kemiripan | vs Lead-3 baseline O(1) |
| Inferensi IndoBERT | Self-attention | O(L²) per kalimat (L = panjang token) | Sentence-level vs chunking 512 token; batching |
| Inferensi TF-IDF + LR/SVM linear | Dot product sparse | O(nnz) | Bandingkan latency dengan IndoBERT |
| Rate limiting | Fixed window / sliding log / sliding window counter / token bucket | O(1) kecuali sliding log O(r) | Akurasi vs memori; burst handling |
| Deteksi URL duplikat / cache | Hash (SHA-256 URL ternormalisasi) | O(1) lookup | – |

Tambahkan **benchmark empiris**: ukur waktu eksekusi untuk artikel 200, 500, 1000, 2000, 5000 kata, lalu plot grafiknya dan bandingkan dengan prediksi teoritis.

---

## 6. Tingkat Kesulitan per Komponen

Skala: 🟢 Rendah · 🟡 Sedang · 🟠 Menengah Atas · 🔴 Tinggi

| Komponen | Kesulitan | Estimasi (hari-orang) | Catatan |
|---|---|---|---|
| Scraper generik (trafilatura) | 🟡 | 1–2 | Cukup untuk mayoritas portal |
| Parser khusus 5–7 portal besar + artikel multi-halaman | 🟠 | 2–3 | Detik, Kompas (paginasi), CNN Indonesia, Tempo, Liputan6, Tribun, Antara |
| Pembersihan boilerplate ("Baca juga", iklan) | 🟡 | 1 | Regex + daftar pola per portal |
| Preprocessing NLP | 🟢 | 1–2 | Library tersedia |
| Pembuatan & pelabelan dataset berita | 🟠–🔴 | 4–6 | **Paling memakan waktu**; bisa dipercepat dengan pre-labeling |
| Model klasik (TF-IDF + NB/LR/SVM) | 🟢 | 1–2 | Baseline cepat |
| Fine-tuning IndoBERT | 🟡 | 2–3 | Pakai Colab/Kaggle GPU |
| Analisis lanjutan (top kata, n-gram, wordcloud) | 🟢 | 1–2 | |
| Fitur tambahan (NER, ringkasan, entitas, emosi) | 🟡–🟠 | 2–4 | Pilih sesuai waktu |
| Backend API + auth + API key + rate limit | 🟠 | 3–4 | |
| Sistem kredit/kuota + pembayaran sandbox + webhook | 🟠 | 2–3 | Perlu verifikasi signature webhook |
| Frontend (landing, analisis, hasil, dashboard, billing, portal mitra) | 🟡–🟠 | 4–6 | |
| Pengujian (unit, API, load, model, E2E) | 🟡 | 3–4 | Berjalan paralel sejak awal |
| Deployment (Docker, VPS/HF Spaces) | 🟡 | 1–2 | Perhatikan RAM untuk IndoBERT |
| Dokumentasi & laporan | 🟡 | 2–3 | |
| **Total** | | **± 32–50 hari-orang** | Tim 4 orang × 14 hari = 56 hari-orang → **muat untuk MVP**; tim 4–5 orang × 21 hari = 84–105 hari-orang → **muat untuk versi lengkap** |

---

## 7. Konten Hasil Analisis (Yang Diminta + Saran Tambahan)

### 7.1 Konten yang Anda minta

| No | Konten | Cara Implementasi |
|---|---|---|
| 1 | **Label sentimen berita** (positif/negatif/netral) + **skor keyakinan** | Agregasi probabilitas kalimat; tampilkan dalam bentuk gauge/donut chart |
| 2 | **Wordcloud** per kelas (positif & negatif) | API mengembalikan **daftar frekuensi kata (JSON)**, frontend merender wordcloud. Lebih fleksibel dan sesuai prinsip desain API dibanding mengirim gambar |
| 3 | **Top 15 kata** per kelas | Counter + heap, tampilkan sebagai bar chart horizontal |
| 4 | **Analisis N-gram** (bigram & trigram) per kelas | Counter n-gram setelah preprocessing (negasi dipertahankan), bar chart |

### 7.2 Saran konten tambahan

Diurutkan dari yang **paling direkomendasikan** (nilai tinggi, usaha rendah) ke yang opsional.

| Prioritas | Konten | Deskripsi | Mata Kuliah Terkait |
|---|---|---|---|
| ⭐⭐⭐ | **Distribusi sentimen kalimat** | Pie/donut: % kalimat positif, negatif, netral | NLP, Pola |
| ⭐⭐⭐ | **Alur sentimen (Sentiment Flow)** | Line chart sentimen kalimat ke-1 s.d. ke-*n*: memperlihatkan bagaimana "nada" berita berubah dari awal hingga akhir | NLP, Algoritma |
| ⭐⭐⭐ | **Highlight kalimat berwarna** | Teks berita (cuplikan) dengan latar hijau/merah/abu sesuai sentimen kalimat | NLP |
| ⭐⭐⭐ | **Explainability (kata paling berpengaruh)** | Kata yang paling mendorong prediksi (koefisien LR / LIME / SHAP). Penting agar model tidak dianggap "kotak hitam" | Pola |
| ⭐⭐⭐ | **Perbandingan sentimen Judul vs Isi** | Mendeteksi judul yang lebih "sensasional" daripada isinya (indikasi clickbait) | NLP, Pola |
| ⭐⭐ | **Sentimen per Entitas (Entity-Level Sentiment)** | NER untuk mendeteksi tokoh/organisasi/lokasi, lalu hitung sentimen kalimat yang menyebut entitas tersebut. Contoh: "Menteri X: 70% negatif". **Sangat bernilai bagi mitra humas/PR** | NLP, Pola |
| ⭐⭐ | **Ringkasan otomatis** | Ringkasan ekstraktif (TextRank) 3 kalimat | NLP, Algoritma |
| ⭐⭐ | **Ekstraksi kata kunci** | TF-IDF / YAKE / KeyBERT | NLP |
| ⭐⭐ | **Klasifikasi kategori/topik berita** | Politik, ekonomi, olahraga, hukum, dll. (dataset judul berita berkategori tersedia) | Pola |
| ⭐⭐ | **Statistik teks** | Jumlah kata, kalimat, estimasi waktu baca, rasio kalimat bermuatan sentimen (subjektivitas) | NLP |
| ⭐⭐ | **Deteksi emosi** | Marah, takut, senang, sedih, cinta (dataset EmoT – IndoNLU) | Pola, NLP |
| ⭐⭐ | **Perbandingan beberapa berita** | Masukkan 2–3 URL dengan topik sama dari portal berbeda → bandingkan sentimennya (analisis *framing* media). Bisa menjadi fitur berbayar | Semua |
| ⭐ | **Dashboard Global / Tren** | Agregat semua analisis: sentimen per portal, per kategori, tren harian, top kata global | NLP, API |
| ⭐ | **Ekspor laporan PDF** | Laporan hasil analisis untuk diunduh (fitur premium) | API |
| ⭐ | **Riwayat analisis** | Pengguna dapat melihat analisis yang pernah dilakukan | API |
| ⭐ | **Input teks manual** | Jika URL gagal di-scrape, pengguna/mitra dapat menempelkan teks langsung (sangat berguna sebagai *fallback*) | API, NLP |

### 7.3 Ilustrasi halaman hasil analisis

```text
┌──────────────────────────────────────────────────────────────┐
│ Judul: "Harga Beras Naik, Pedagang Mengeluh ..."             │
│ Portal: detik.com | Tanggal: 20 Nov 2026 | 620 kata | 3 menit│
├───────────────┬──────────────────────────────────────────────┤
│  SENTIMEN     │  Distribusi kalimat     Alur sentimen        │
│  NEGATIF 78%  │  [donut chart]          [line chart]         │
├───────────────┴──────────────────────────────────────────────┤
│ Ringkasan (3 kalimat) | Kata kunci | Judul vs Isi            │
├──────────────────────────────────────────────────────────────┤
│ Wordcloud Positif         |  Wordcloud Negatif               │
│ Top 15 kata Positif       |  Top 15 kata Negatif             │
│ Bigram/Trigram Positif    |  Bigram/Trigram Negatif          │
├──────────────────────────────────────────────────────────────┤
│ Sentimen per Entitas: Kementan (neg), Pedagang (neg), ...    │
├──────────────────────────────────────────────────────────────┤
│ Teks dengan highlight kalimat + kata paling berpengaruh      │
└──────────────────────────────────────────────────────────────┘
```

---

## 8. Rekomendasi Dataset

> [!IMPORTANT]
> Tidak ada dataset publik besar yang **khusus** berisi kalimat berita Indonesia berlabel sentimen dengan kualitas tinggi. Strategi terbaik adalah **hybrid**: gabungkan dataset publik + buat dataset berita berlabel sendiri. Dataset buatan sendiri ini juga menjadi **nilai tambah/kontribusi** proyek Anda.

### 8.1 Dataset sentimen berlabel (untuk training)

| Dataset | Sumber | Isi | Label | Kegunaan |
|---|---|---|---|---|
| **SmSA (IndoNLU)** | Hugging Face `indonlp/indonlu` (subset `smsa`), GitHub `IndoNLP/indonlu` | ± 11.000 train, 1.260 validasi, 500 test; ulasan & komentar dari berbagai platform, dianotasi ahli bahasa | Positif / Negatif / Netral | **Dataset utama/pondasi**, benchmark standar |
| **NusaX-Senti (bagian Bahasa Indonesia)** | GitHub `IndoNLP/nusax`, Hugging Face | ± 1.000 kalimat (komentar & ulasan) | Positif / Negatif / Netral | Data tambahan, variasi |
| **EmoT (IndoNLU)** | Hugging Face `indonlp/indonlu` (subset `emot`) | ± 4.400 tweet | Marah, takut, senang, cinta, sedih | Untuk fitur **deteksi emosi** |
| **CASA & HoASA (IndoNLU)** | Hugging Face `indonlp/indonlu` | Ulasan mobil & hotel berbasis aspek | Sentimen per aspek | Referensi jika ingin aspect-based sentiment |
| **Kumpulan dataset sentimen Indonesia** | GitHub `rizalespe/Dataset-Sentimen-Analisis-Bahasa-Indonesia` | Daftar berbagai dataset riset | Bervariasi | Sumber tambahan |

### 8.2 Korpus berita mentah (untuk membuat dataset berita berlabel sendiri)

| Dataset | Sumber | Isi | Kegunaan |
|---|---|---|---|
| **id_newspapers_2018** | Hugging Face `indonesian-nlp/id_newspapers_2018` | ± 500 ribu artikel (Detik, Kompas, Tempo, CNN Indonesia, Sindo, Republika, Poskota) | Sumber kalimat berita untuk dilabeli; korpus EDA |
| **Indonesian News Datasets** | Hugging Face `iqballx/indonesian_news_datasets` | Artikel dari Tempo, CNN Indonesia, CNBC Indonesia, Okezone, Suara, Kumparan, JawaPos | Data berita lebih baru, variasi portal |
| **Dataset-Artikel** | GitHub `feryandi/Dataset-Artikel` | Ratusan ribu artikel (Detik, Kompas, dll.) | Alternatif sumber |
| **Dataset Judul Berita Indonesia** | GitHub `ibamibrahim/dataset-judul-berita-indonesia` | Puluhan ribu judul berita detik.com berkategori | Fitur **klasifikasi kategori berita** + sentimen judul |
| **Hasil scraping sendiri** | Portal target | 500–1.000 artikel terbaru dari 5–7 portal | Paling relevan dengan data produksi |

### 8.3 Sumber daya leksikon & preprocessing

| Sumber | Kegunaan |
|---|---|
| **InSet – Indonesia Sentiment Lexicon** (Koto & Adriani, 2017) | Leksikon kata positif/negatif berbobot → *weak labeling*, fitur tambahan, baseline berbasis leksikon |
| **Colloquial Indonesian Lexicon** (Salsabila dkk., 2018) | Normalisasi kata tidak baku |
| **Stopword list Tala** / stopword Sastrawi | Stopword removal (ingat: **pertahankan kata negasi**) |
| **Sastrawi** | Stemming bahasa Indonesia |
| **Dataset NER Indonesia** (misal NERGrit / NERP di IndoNLU) atau model NER IndoBERT siap pakai di Hugging Face | Fitur sentimen per entitas |

### 8.4 Model pra-latih (pre-trained) yang bisa dipakai

| Model (Hugging Face) | Keterangan |
|---|---|
| `indobenchmark/indobert-base-p1` | IndoBERT dasar dari tim IndoNLU, untuk fine-tuning |
| `indolem/indobert-base-uncased` | Alternatif IndoBERT dari IndoLEM |
| `indobenchmark/indobert-lite-base-p1` | Versi ringan, cocok untuk server dengan RAM kecil |
| `w11wo/indonesian-roberta-base-sentiment-classifier` | Sudah di-fine-tune untuk sentimen (SmSA) → untuk **pre-labeling** atau pembanding |
| `mdhugol/indonesia-bert-sentiment-classification` | Sudah di-fine-tune untuk sentimen → untuk **pre-labeling** atau pembanding |

> [!WARNING]
> Periksa **lisensi** setiap dataset dan model sebelum digunakan, terutama jika API akan dikomersialkan. Beberapa dataset riset hanya mengizinkan penggunaan non-komersial. Cantumkan sitasi di laporan.

### 8.5 Strategi pembuatan dataset berita berlabel (direkomendasikan)

```mermaid
flowchart LR
    A["Ambil 800-1500 artikel dari korpus berita + scraping"] --> B["Pecah menjadi kalimat"]
    B --> C["Sampling seimbang 3000-5000 kalimat"]
    C --> D["Pre-labeling otomatis: model fine-tuned + InSet"]
    D --> E["Verifikasi manual oleh 2 anotator"]
    E --> F["Hitung Cohen's Kappa, target minimal 0.6"]
    F --> G["Resolusi konflik oleh anotator ke-3"]
    G --> H["Dataset Berita Berlabel"]
    H --> I["Gabung dengan SmSA untuk training"]
    H --> J["Sebagian dijadikan test set khusus domain berita"]
```

Langkah kunci:

1. **Buat Panduan Anotasi** (1–2 halaman) berisi definisi positif/negatif/netral beserta contoh kalimat berita. Contoh:
   - Positif: "Timnas Indonesia berhasil lolos ke putaran final setelah menang 2-0."
   - Negatif: "Banjir merendam ratusan rumah warga dan menyebabkan dua orang meninggal."
   - Netral: "Rapat paripurna akan digelar pada Selasa pukul 10.00 WIB."
2. **Pre-labeling** dengan model yang sudah ada mempercepat pelabelan 3–5 kali lipat (anotator cukup mengoreksi, tidak melabeli dari nol). Gunakan tool seperti **Label Studio** (gratis) atau Google Sheets.
3. **Ukur kesepakatan antar-anotator (Cohen's Kappa)**. Ini adalah praktik ilmiah yang akan menambah nilai laporan.
4. **Test set domain berita** (misal 500–800 kalimat) **jangan dipakai untuk training**, gunakan untuk mengukur performa nyata model pada berita.
5. Target realistis dalam 4–6 hari kerja tim: **3.000 kalimat terverifikasi**.

---

## 9. Rancangan Model (NLP + Pengenalan Pola)

### 9.1 Pipeline preprocessing

```mermaid
flowchart TD
    A["Teks mentah hasil scraping"] --> B["Hapus boilerplate: Baca juga, iklan, caption, kredit foto"]
    B --> C["Segmentasi kalimat: tangani singkatan seperti dr., H., dll., No."]
    C --> D{"Untuk model apa?"}
    D -->|IndoBERT| E["Preprocessing minimal: hapus URL, emoji, normalisasi spasi"]
    D -->|Model klasik dan visualisasi| F["Case folding"]
    F --> G["Hapus angka, tanda baca, URL"]
    G --> H["Tokenisasi"]
    H --> I["Normalisasi kata tidak baku"]
    I --> J["Stopword removal: pertahankan negasi, tambah stopword domain berita"]
    J --> K["Stemming Sastrawi dengan cache: opsional"]
    K --> L["TF-IDF unigram + bigram"]
    E --> M["Tokenizer IndoBERT"]
```

### 9.2 Eksperimen model (untuk Pengenalan Pola)

| Kelompok | Model | Fitur | Tujuan |
|---|---|---|---|
| Baseline leksikon | Skor InSet | Jumlah bobot kata | Pembanding paling sederhana |
| Klasik | Multinomial Naive Bayes | TF-IDF (1–2 gram) | Baseline ML |
| Klasik | Logistic Regression | TF-IDF (1–2 gram) | Cepat, mudah dijelaskan (koefisien kata) |
| Klasik | Linear SVM | TF-IDF (1–2 gram) | Biasanya terbaik di antara model klasik |
| Klasik | Random Forest | TF-IDF | Pembanding non-linear |
| Deep learning | IndoBERT fine-tuned | Token embedding kontekstual | Diharapkan akurasi tertinggi |

**Metodologi evaluasi:**
- Split train/validasi/test (stratified), atau **Stratified 5-Fold Cross Validation** untuk model klasik.
- Metrik utama: **F1-macro** (karena kelas tidak seimbang), ditambah akurasi, presisi, recall per kelas, confusion matrix.
- Evaluasi terpisah pada: (1) test set SmSA, (2) **test set berita buatan sendiri** → menunjukkan efek domain mismatch.
- Tuning hyperparameter: GridSearchCV / RandomizedSearchCV (C, alpha, ngram_range, max_features); untuk IndoBERT: learning rate (2e-5 – 5e-5), epoch (3–5), batch size (16–32).
- Penanganan imbalance: `class_weight="balanced"` atau oversampling.

### 9.3 Strategi model produksi

> [!TIP]
> Siapkan **dua model** di produksi: IndoBERT (akurasi tinggi) dan TF-IDF + Linear SVM/LR (sangat ringan). Jika server memiliki RAM terbatas atau beban tinggi, sistem dapat *fallback* ke model klasik. Ini juga bisa dijadikan pembeda tier API (misal tier Basic = model cepat, tier Pro = model IndoBERT).

- Ekspor IndoBERT ke **ONNX** + kuantisasi (opsional) agar inferensi di CPU lebih cepat dan hemat memori.
- Batching kalimat saat inferensi (misal 32 kalimat per batch).
- Simpan versi model (`model_version`) di setiap hasil analisis agar dapat ditelusuri.

### 9.4 Agregasi sentimen artikel (contoh rumus)

Untuk setiap kalimat *i* dengan probabilitas kelas p_i dan bobot w_i (judul dan lead diberi bobot lebih besar):

$$
P(\text{kelas}) = \frac{\sum_{i=1}^{s} w_i \cdot p_i(\text{kelas})}{\sum_{i=1}^{s} w_i}
$$

Label artikel = kelas dengan nilai P tertinggi. Bandingkan dengan *majority vote* sebagai eksperimen (bahan untuk Analisis Algoritma & Pengenalan Pola), lalu validasi dengan sekitar 100 artikel yang dilabeli manual pada tingkat artikel.

---

## 10. Rancangan Arsitektur Sistem

### 10.1 Arsitektur tingkat tinggi

```mermaid
flowchart LR
    subgraph Client["Klien"]
        W["Web App: Next.js / React"]
        M["Sistem Mitra"]
    end
    subgraph Backend["Backend: FastAPI"]
        G["Middleware: Auth, API Key, Rate Limit, Kuota"]
        AS["Analysis Service"]
        SC["Scraper Service"]
        NLP["NLP Pipeline"]
        ML["Model Service: IndoBERT + Model Klasik"]
        BL["Billing Service"]
    end
    subgraph Data["Penyimpanan"]
        PG[("PostgreSQL")]
        RD[("Redis: cache, rate limit, antrean")]
    end
    PAY["Midtrans / Xendit Sandbox"]
    NEWS["Portal Berita"]
    OAUTH["Google OAuth"]

    W --> G
    M -->|X-API-Key| G
    G --> AS
    AS --> SC --> NEWS
    AS --> NLP --> ML
    AS --> PG
    G --> RD
    SC --> RD
    W --> BL --> PAY
    PAY -->|Webhook| BL
    BL --> PG
    W --> OAUTH
```

### 10.2 Alur permintaan analisis

```mermaid
sequenceDiagram
    participant U as Pengguna / Mitra
    participant API as FastAPI
    participant R as Redis
    participant DB as PostgreSQL
    participant S as Scraper
    participant P as NLP + Model

    U->>API: POST /v1/analyses {url}
    API->>API: Validasi auth / API key
    API->>R: Cek rate limit
    API->>DB: Cek sisa kredit / kuota
    alt Kuota habis
        API-->>U: 402 Payment Required
    else Kuota tersedia
        API->>R: Cek cache hash URL
        alt Cache ada
            R-->>API: Hasil tersimpan
        else Cache tidak ada
            API->>S: Ambil dan ekstrak artikel
            S-->>API: Judul, isi, metadata
            API->>P: Preprocessing, prediksi, analisis lanjutan
            P-->>API: Hasil analisis
            API->>R: Simpan cache 24 jam
        end
        API->>DB: Simpan hasil dan kurangi kredit
        API-->>U: 200 OK + JSON hasil analisis
    end
```

> [!NOTE]
> Untuk MVP, proses analisis cukup **sinkron** (biasanya 2–8 detik). Jika ingin lebih robust, gunakan pola **asinkron**: `POST` mengembalikan `202 Accepted` + `job_id`, lalu klien melakukan polling `GET /v1/analyses/{id}` atau menerima **webhook**. Pola ini juga bahan diskusi yang baik untuk mata kuliah Desain API.

---

## 11. Rancangan API dan Model Bisnis (Partner API + Kuota Web)

### 11.1 Daftar endpoint (Public/Partner API)

| Method | Endpoint | Deskripsi | Akses |
|---|---|---|---|
| `GET` | `/v1/health` | Status layanan & versi model | Publik |
| `POST` | `/v1/analyses` | Analisis berita dari URL | API key |
| `POST` | `/v1/analyses/text` | Analisis dari teks langsung (fallback) | API key |
| `GET` | `/v1/analyses/{id}` | Ambil hasil analisis | API key |
| `GET` | `/v1/analyses` | Riwayat analisis (paginasi) | API key |
| `POST` | `/v1/analyses/batch` | Analisis banyak URL sekaligus (maks. 20) | API key tier Pro+ |
| `POST` | `/v1/sentiment/sentences` | Klasifikasi sentimen kalimat mentah saja (ringan) | API key |
| `GET` | `/v1/usage` | Pemakaian kuota periode berjalan | API key |
| `GET` | `/v1/supported-portals` | Daftar portal yang didukung parser khusus | Publik |

Endpoint internal web (tidak untuk mitra): `/auth/*`, `/me`, `/credits`, `/payments/checkout`, `/webhooks/payment`, `/partner/keys` (buat/rotasi/cabut API key).

### 11.2 Konvensi desain API

- **Autentikasi**: header `X-API-Key: sk_live_xxx`. API key **disimpan dalam bentuk hash** (SHA-256) di database, hanya ditampilkan sekali saat dibuat. Sediakan prefix untuk identifikasi (`sk_test_` untuk sandbox, `sk_live_` untuk produksi).
- **Rate limit header**: `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`, dan `Retry-After` saat 429.
- **Format error** mengikuti RFC 7807 (`application/problem+json`).
- **Status code**:

| Kode | Makna |
|---|---|
| `200` | Berhasil |
| `202` | Diterima, diproses asinkron |
| `400` / `422` | Input tidak valid (URL salah format, bukan halaman berita) |
| `401` | API key tidak ada / salah |
| `402` | Kuota/kredit habis, perlu pembayaran |
| `403` | Tier tidak mengizinkan endpoint ini |
| `429` | Melebihi rate limit |
| `502` | Gagal mengambil berita dari portal |
| `504` | Timeout scraping |

### 11.3 Contoh respons `POST /v1/analyses`

```json
{
  "id": "anl_01JD8X2K9M",
  "model_version": "indobert-news-v1.2",
  "article": {
    "url": "https://news.detik.com/berita/d-xxxxxxx/contoh",
    "portal": "detik.com",
    "title": "Harga Beras Naik, Pedagang Mengeluh",
    "published_at": "2026-11-20T08:15:00+07:00",
    "word_count": 620,
    "sentence_count": 28,
    "reading_time_minutes": 3
  },
  "sentiment": {
    "label": "negative",
    "confidence": 0.78,
    "probabilities": { "positive": 0.08, "neutral": 0.14, "negative": 0.78 },
    "title_sentiment": "negative",
    "body_sentiment": "negative"
  },
  "distribution": { "positive": 3, "neutral": 11, "negative": 14 },
  "sentiment_flow": [
    { "index": 0, "label": "negative", "score": -0.82 },
    { "index": 1, "label": "neutral", "score": 0.05 }
  ],
  "top_words": {
    "positive": [{ "word": "bantu", "count": 4 }],
    "negative": [{ "word": "naik", "count": 9 }, { "word": "keluh", "count": 6 }]
  },
  "ngrams": {
    "bigram": {
      "positive": [{ "phrase": "operasi pasar", "count": 3 }],
      "negative": [{ "phrase": "harga beras", "count": 7 }]
    },
    "trigram": {
      "positive": [{ "phrase": "stok beras aman", "count": 2 }],
      "negative": [{ "phrase": "harga beras naik", "count": 5 }]
    }
  },
  "wordcloud": {
    "positive": [{ "text": "bantu", "value": 4 }],
    "negative": [{ "text": "naik", "value": 9 }]
  },
  "entities": [
    { "text": "Kementerian Perdagangan", "type": "ORG", "mentions": 4, "sentiment": "negative" }
  ],
  "keywords": ["harga beras", "pedagang", "operasi pasar"],
  "summary": ["Kalimat ringkasan 1.", "Kalimat ringkasan 2.", "Kalimat ringkasan 3."],
  "processing_time_ms": 3120,
  "created_at": "2026-11-24T12:00:00+07:00"
}
```

### 11.4 Model bisnis & skema harga (contoh, untuk simulasi)

**A. Web (pengguna umum)** – sistem kredit (1 kredit = 1 analisis URL)

| Paket | Harga | Isi |
|---|---|---|
| Gratis | Rp0 | **3 kredit per akun** (sekali seumur akun) |
| Paket Hemat | Rp10.000 | 10 kredit |
| Paket Reguler | Rp35.000 | 50 kredit + ekspor PDF |
| Langganan Bulanan | Rp49.000/bulan | 150 kredit/bulan + perbandingan berita + riwayat tanpa batas |

**B. Partner API (mitra)**

| Tier | Harga | Kuota | Rate Limit | Fitur |
|---|---|---|---|---|
| Sandbox | Gratis | 100 request/bulan | 5 req/menit | Untuk uji integrasi, model klasik |
| Basic | Rp149.000/bulan | 2.000 request/bulan | 30 req/menit | Analisis URL & teks |
| Pro | Rp499.000/bulan | 10.000 request/bulan | 120 req/menit | + IndoBERT, batch, entitas, webhook |
| Mitra Strategis | Kesepakatan (MoU) | Custom | Custom | SLA, dukungan khusus, kuota khusus |

> [!NOTE]
> Akses API dapat dibuat **"by approval"**: calon mitra mendaftar → admin menyetujui → API key diterbitkan. Ini memenuhi syarat dosen bahwa API hanya untuk mitra, sekaligus mendukung skema berbayar.

### 11.5 Alur pembayaran (sandbox)

```mermaid
sequenceDiagram
    participant U as Pengguna
    participant FE as Web
    participant BE as Backend
    participant PG as Payment Gateway Sandbox

    U->>FE: Pilih paket kredit
    FE->>BE: POST /payments/checkout {plan_id}
    BE->>PG: Buat transaksi (order_id unik)
    PG-->>BE: Token / URL pembayaran
    BE-->>FE: URL pembayaran
    U->>PG: Bayar (simulasi sandbox)
    PG->>BE: Webhook notifikasi status
    BE->>BE: Verifikasi signature + idempotensi order_id
    BE->>BE: Tambah kredit pengguna
    FE->>BE: GET /me (saldo kredit terbaru)
```

Poin penting: **verifikasi signature webhook**, **idempotensi** (webhook yang sama dikirim dua kali tidak boleh menambah kredit dua kali), dan **transaksi database atomik** saat mengurangi kredit (hindari *race condition* saat pengguna mengirim 2 request bersamaan dengan sisa 1 kredit).

---

## 12. Rancangan Basis Data

```mermaid
erDiagram
    USERS ||--o{ ANALYSES : membuat
    USERS ||--o{ CREDIT_TRANSACTIONS : memiliki
    USERS ||--o{ PAYMENTS : melakukan
    USERS ||--o| PARTNERS : "dapat menjadi"
    PARTNERS ||--o{ API_KEYS : memiliki
    PARTNERS }o--|| PLANS : berlangganan
    API_KEYS ||--o{ USAGE_LOGS : mencatat
    API_KEYS ||--o{ ANALYSES : membuat
    PAYMENTS }o--|| PLANS : untuk

    USERS {
        uuid id PK
        string email
        string name
        string auth_provider
        int credit_balance
        string role
        datetime created_at
    }
    PARTNERS {
        uuid id PK
        uuid user_id FK
        string organization
        string status
        uuid plan_id FK
    }
    PLANS {
        uuid id PK
        string name
        string type
        int price
        int quota
        int rate_limit_per_min
    }
    API_KEYS {
        uuid id PK
        uuid partner_id FK
        string key_prefix
        string key_hash
        boolean is_active
        datetime last_used_at
    }
    ANALYSES {
        uuid id PK
        uuid user_id FK
        uuid api_key_id FK
        string url
        string url_hash
        string portal
        string label
        float confidence
        json result
        string model_version
        string channel
        datetime created_at
    }
    CREDIT_TRANSACTIONS {
        uuid id PK
        uuid user_id FK
        int amount
        string reason
        uuid reference_id
        datetime created_at
    }
    PAYMENTS {
        uuid id PK
        uuid user_id FK
        uuid plan_id FK
        string order_id
        int amount
        string status
        datetime paid_at
    }
    USAGE_LOGS {
        uuid id PK
        uuid api_key_id FK
        string endpoint
        int status_code
        int latency_ms
        datetime created_at
    }
```

---

## 13. Strategi Pengujian Perangkat Lunak

### 13.1 Piramida pengujian

| Level | Yang diuji | Tools | Contoh test case |
|---|---|---|---|
| **Unit test** | Fungsi preprocessing, n-gram, top-k, agregasi, parser per portal, utilitas API key | `pytest`, `pytest-cov` | "tidak baik" tetap menghasilkan bigram `tidak baik`; stopword domain terhapus; parser Kompas mengambil semua halaman |
| **Integration test** | Endpoint + DB + Redis | `pytest` + `httpx`/`TestClient`, Testcontainers / Docker Compose | Kredit berkurang 1 setelah analisis sukses; tidak berkurang jika scraping gagal |
| **API / Contract test** | Kesesuaian implementasi dengan OpenAPI | Postman + **Newman**, `schemathesis` | Semua respons sesuai skema; 401 tanpa API key; 429 setelah melebihi limit; 402 saat kuota habis |
| **Pengujian model ML** | Kualitas & perilaku model | `scikit-learn` metrics, pendekatan **CheckList** | **MFT**: kalimat jelas positif/negatif harus benar; **Invariance**: ganti nama tokoh/kota → label tetap; **Directional**: tambah "tidak" → polaritas berubah |
| **Load / performance test** | Latency & throughput | **Locust** atau **k6** | 50 pengguna bersamaan: p95 latency < 8 detik; tidak ada error 5xx |
| **Security test dasar** | Validasi input & akses | OWASP ZAP (baseline), test manual | Cegah **SSRF** (URL ke `localhost`/IP internal ditolak), SQL injection, API key orang lain tidak bisa mengakses hasil milik pengguna lain |
| **E2E / UI test** | Alur pengguna di web | **Playwright** / Cypress | Login → analisis 3 kali → analisis ke-4 diarahkan ke halaman pembayaran |
| **Pengujian pembayaran** | Webhook & idempotensi | pytest + payload webhook sandbox | Webhook ganda tidak menggandakan kredit; signature salah ditolak |
| **UAT** | Kebutuhan mitra | Kuesioner + skenario | Mitra mencoba API dan web, memberi skor kepuasan |

> [!CAUTION]
> **SSRF (Server-Side Request Forgery)** adalah risiko keamanan nyata pada sistem yang mengambil URL dari pengguna. Wajib: hanya izinkan skema `http/https`, tolak IP privat/loopback (`127.0.0.1`, `10.x`, `192.168.x`, `169.254.x`), batasi ukuran respons dan timeout, dan pertimbangkan *whitelist* domain portal berita.

### 13.2 Teknik desain test case (untuk laporan)

- **Black-box**: Equivalence Partitioning (URL valid/tidak valid/bukan berita/domain tidak didukung), Boundary Value Analysis (kredit = 0, 1, 3; rate limit tepat di batas), Decision Table (kombinasi login × kredit × tier).
- **White-box**: branch coverage pada modul agregasi & middleware kuota. Target coverage ≥ 70–80%.
- **CI**: GitHub Actions menjalankan lint + unit test + Newman setiap *push/pull request*.

---

## 14. Rencana Waktu 14 dan 21 Hari

### 14.1 Prioritas fitur (MoSCoW)

| Prioritas | Fitur |
|---|---|
| **Must** | Scraper (generik + 3–5 portal), preprocessing, model klasik + IndoBERT (fine-tuned/siap pakai), label + confidence, wordcloud, top 15 kata, bigram/trigram per kelas, distribusi kalimat, API dengan API key + rate limit + kuota, login + 3 kredit gratis, OpenAPI docs, unit & API test, deployment |
| **Should** | Pembayaran sandbox + webhook, highlight kalimat, alur sentimen, judul vs isi, explainability, dataset berita berlabel sendiri, portal mitra (kelola API key, lihat usage), load test |
| **Could** | Sentimen per entitas, ringkasan, kata kunci, kategori berita, deteksi emosi, batch API, dashboard global, perbandingan berita, ekspor PDF |
| **Won't (sekarang)** | Aplikasi mobile, browser extension, crawling otomatis terjadwal semua portal, multi-bahasa |

### 14.2 Rencana 21 hari (direkomendasikan)

| Fase | Hari | Aktivitas Utama | Luaran |
|---|---|---|---|
| **Sprint 0 – Inisiasi** | 1–2 | Finalisasi scope & MoSCoW, definisi sentimen, panduan anotasi, desain **OpenAPI spec**, ERD, wireframe, setup repo + CI + Docker Compose | Dokumen kebutuhan, `openapi.yaml`, ERD, wireframe |
| **Sprint 1 – Data & Fondasi** | 3–8 | Kumpulkan & pre-label data berita, anotasi + Cohen's Kappa; scraper generik + parser portal; pipeline preprocessing; baseline model klasik; skeleton FastAPI (auth, API key, rate limit); skeleton frontend | Dataset v1, scraper, baseline model, API skeleton |
| **Sprint 2 – Model & Fitur Inti** | 9–14 | Fine-tuning IndoBERT + perbandingan model; modul analisis (top kata, n-gram, wordcloud, distribusi, flow, judul vs isi); endpoint analisis lengkap; halaman hasil analisis; sistem kredit; unit + integration test | Model terpilih, API analisis, halaman hasil |
| **Sprint 3 – Monetisasi, Pengujian, Rilis** | 15–19 | Pembayaran sandbox + webhook; portal mitra; fitur *Could* yang sempat; analisis kompleksitas + benchmark; load test, security test, E2E, behavioral test model; deployment | Sistem ter-deploy, laporan pengujian |
| **Sprint 4 – UAT & Dokumentasi** | 20–21 | UAT dengan mitra, perbaikan bug, laporan akhir, video demo, slide presentasi | Laporan akhir, demo |

### 14.3 Rencana 14 hari (versi MVP padat)

| Hari | Aktivitas |
|---|---|
| 1 | Scope, definisi sentimen, OpenAPI spec, ERD, setup repo |
| 2–5 | (Paralel) scraper + preprocessing · anotasi data berita kecil (±1.500 kalimat, untuk test set) · baseline model klasik · skeleton API + auth |
| 6–9 | IndoBERT: gunakan model fine-tuned yang sudah ada / fine-tune singkat di Colab · modul analisis (top kata, n-gram, wordcloud, distribusi) · API key + rate limit + kredit · halaman hasil |
| 10–11 | Pembayaran sandbox (atau simulasi top-up oleh admin jika waktu mepet) · portal mitra sederhana |
| 12–13 | Pengujian (unit, Newman, Locust, behavioral test model) · deployment · laporan kompleksitas |
| 14 | Perbaikan, dokumentasi, presentasi |

> [!WARNING]
> Pada versi 14 hari, **hindari** fitur *Could* (entitas, ringkasan, emosi, perbandingan berita). Fokus pada fitur yang diminta + kuota + API berbayar. Fitur tambahan bisa disebut sebagai *future work*.

```mermaid
flowchart LR
    S0["Hari 1-2: Inisiasi dan desain API"] --> S1["Hari 3-8: Data, scraper, baseline, skeleton"]
    S1 --> S2["Hari 9-14: IndoBERT, fitur analisis, kredit"]
    S2 --> S3["Hari 15-19: Pembayaran, mitra, pengujian, deploy"]
    S3 --> S4["Hari 20-21: UAT, laporan, demo"]
```

---

## 15. Pembagian Peran Tim

Contoh untuk tim 4–5 orang (setiap anggota tetap terlibat di pengujian dan anotasi data):

| Peran | Tanggung Jawab Utama | Mata Kuliah Dominan |
|---|---|---|
| **ML/NLP Engineer 1** | Dataset, anotasi, preprocessing, model klasik, evaluasi | Pengenalan Pola, NLP |
| **ML/NLP Engineer 2** | Fine-tuning IndoBERT, modul analisis lanjutan (n-gram, entitas, ringkasan), benchmark algoritma | NLP, Analisis Algoritma |
| **Backend/API Engineer** | Desain OpenAPI, FastAPI, API key, rate limit, kredit, pembayaran, scraper | Desain API, Praktikum API |
| **Frontend Engineer** | Web app, visualisasi, portal mitra, halaman pembayaran | Praktikum API (konsumsi API) |
| **QA & DevOps** | Test plan, otomasi test, load/security test, CI/CD, deployment, dokumentasi | Pengujian Perangkat Lunak |

---

## 16. Risiko dan Mitigasi

| Risiko | Dampak | Kemungkinan | Mitigasi |
|---|---|---|---|
| Portal memblokir scraping / struktur HTML berubah | Tinggi | Sedang | Scraper generik (trafilatura) + parser khusus + **fallback input teks manual**; caching; header & timeout wajar |
| Konten berbasis JavaScript / paywall | Sedang | Rendah–Sedang | Fokus portal berita gratis; tampilkan pesan error jelas; opsional Playwright untuk kasus tertentu |
| Dataset domain berita kurang / label tidak konsisten | Tinggi | Tinggi | Panduan anotasi, pre-labeling, Cohen's Kappa, mulai di hari pertama |
| Akurasi pada berita rendah karena domain mismatch | Tinggi | Sedang | Fine-tune dengan data berita sendiri; laporkan evaluasi per domain secara jujur |
| Server tidak kuat menjalankan IndoBERT (RAM) | Sedang | Sedang | ONNX/kuantisasi, IndoBERT-lite, fallback model klasik, hosting yang tepat (lihat Bagian 18) |
| Integrasi payment gateway memakan waktu | Sedang | Sedang | Mulai dari sandbox; siapkan opsi cadangan "top-up manual oleh admin" |
| Scope creep (terlalu banyak fitur) | Tinggi | Tinggi | MoSCoW dikunci di hari 1–2; fitur *Could* hanya jika *Must* selesai |
| Penyalahgunaan kuota gratis | Rendah | Sedang | Kuota per akun terverifikasi, rate limit per IP |
| Isu hak cipta konten berita | Sedang | Rendah | Tidak menyimpan/menampilkan teks lengkap secara publik; tampilkan cuplikan + tautan sumber |
| SSRF / keamanan | Tinggi | Rendah | Validasi URL, blokir IP privat, timeout, batas ukuran respons |

---

## 17. Saran Improvement Tambahan

1. **Fallback input teks** – selain URL, sediakan input teks. Sangat membantu saat scraping gagal, dan berguna bagi mitra yang sudah memiliki teks berita sendiri.
2. **Sentimen per entitas (tokoh/instansi)** – fitur paling bernilai untuk calon mitra humas/PR/pemerintah daerah ("bagaimana instansi kami diberitakan?").
3. **Perbandingan framing antar-portal** – 2–3 URL dengan topik sama dari portal berbeda; menarik secara akademik dan cocok dijadikan fitur premium.
4. **Explainability** – tampilkan kata/kalimat yang paling memengaruhi prediksi; meningkatkan kepercayaan pengguna dan menjadi poin kuat di mata kuliah Pengenalan Pola.
5. **Feedback loop (human-in-the-loop)** – tombol "Hasil ini kurang tepat?" agar pengguna dapat mengoreksi label → data baru untuk retraining (active learning). Ini menunjukkan sistem yang "hidup".
6. **Model versioning & monitoring** – catat versi model, distribusi prediksi harian, dan latensi (misal dashboard sederhana atau Prometheus + Grafana) untuk mendeteksi *data drift*.
7. **Webhook untuk mitra** – mitra menerima hasil analisis secara otomatis (mode asinkron).
8. **SDK & Postman Collection** – memudahkan mitra; nilai tambah besar untuk Praktikum Desain API.
9. **Developer Portal** – halaman dokumentasi API (Swagger/ReDoc/Scalar), panduan *quick start*, contoh kode Python/JavaScript/PHP, halaman pricing.
10. **Status page & SLA sederhana** – `/v1/health` + halaman status untuk mitra.
11. **Dashboard admin** – kelola mitra (approve/reject), lihat pendapatan (simulasi), usage, dan analisis terpopuler.
12. **Browser extension (future work)** – analisis berita langsung dari halaman yang sedang dibaca.
13. **Monitoring isu (future work)** – mitra mendaftarkan kata kunci (misal nama instansi), sistem memantau berita terbaru secara berkala dan mengirim notifikasi jika sentimen negatif meningkat.

---

## 18. Rekomendasi Tech Stack

| Lapisan | Rekomendasi | Alasan |
|---|---|---|
| ML/NLP | Python, `scikit-learn`, `transformers`, `datasets`, `Sastrawi`, `nltk`, `trafilatura`/`newspaper4k`, `BeautifulSoup`, `stanza`/model NER IndoBERT (opsional) | Ekosistem NLP Indonesia paling lengkap |
| Training | Google Colab / Kaggle Notebook (GPU gratis) | Tidak perlu GPU lokal |
| Backend API | **FastAPI** + Pydantic + SQLAlchemy + Alembic | Satu bahasa dengan model; **OpenAPI/Swagger otomatis**; performa baik |
| Database | PostgreSQL (kolom JSONB untuk hasil analisis) | Andal, mendukung JSON |
| Cache & rate limit | Redis | Token bucket / sliding window, cache hasil |
| Antrean (opsional) | Celery / RQ / ARQ | Untuk mode asinkron & batch |
| Frontend | Next.js (React) + Tailwind CSS + Recharts/ECharts + `react-wordcloud`/`wordcloud2.js` | Visualisasi kaya |
| Auth | Google OAuth (NextAuth/Auth.js) + JWT ke backend | Kuota terikat ke akun |
| Pembayaran | Midtrans Snap (Sandbox) atau Xendit (Test Mode) | Gateway lokal, mendukung QRIS/VA/e-wallet |
| Pengujian | pytest, pytest-cov, Postman + Newman, schemathesis, Locust/k6, Playwright, OWASP ZAP | Mencakup seluruh level pengujian |
| DevOps | Docker + Docker Compose, GitHub Actions | Reproducible, CI otomatis |
| Hosting | **Backend + model**: VPS (RAM ≥ 2–4 GB) atau Hugging Face Spaces (CPU gratis, cukup untuk demo); **Frontend**: Vercel / Netlify; **DB**: Supabase / Neon (free tier) | Hemat biaya untuk proyek kuliah |

> [!TIP]
> Jika anggota tim lebih menguasai Laravel/Node.js untuk web, arsitektur tetap bisa dipisah: **web app (Laravel/Next.js)** memanggil **ML API (FastAPI)**. Pemisahan ini justru memperlihatkan konsep *microservice* dan *API consumption* secara nyata.

---

## 19. Pertanyaan yang Perlu Dikonfirmasi ke Dosen

1. Apakah pembayaran harus **sungguhan** atau cukup **mode sandbox/simulasi**? (Rekomendasi: sandbox.)
2. Siapa **mitra** konkret yang akan diajak? (Contoh: humas kampus, humas pemerintah daerah, media kampus, UMKM, lembaga riset.) Mitra nyata akan sangat memperkuat UAT.
3. Apakah sentimen yang dianalisis adalah **nada pemberitaan**, **polaritas isi**, atau **sentimen terhadap entitas**?
4. Apakah wajib menggunakan **deep learning (IndoBERT)**, atau cukup model klasik dengan perbandingan?
5. Apakah dataset buatan sendiri (anotasi manual) **diwajibkan** atau cukup dataset publik?
6. Apakah ada standar **dokumen** yang diminta per mata kuliah (misal: SRS, test plan IEEE 829, laporan kompleksitas)?
7. Apakah sistem harus **di-deploy publik** atau cukup didemokan secara lokal?

---

## 20. Kesimpulan

- ✅ **Ide ini layak dan sangat relevan** sebagai real-world project. Pola produknya (*AI-as-a-Service* untuk media monitoring) memang ada di industri.
- 🟠 **Tingkat kesulitan sedang–menengah atas.** Tantangan utama ada pada **dataset berita berlabel**, **keandalan scraping**, dan **sistem kuota/pembayaran**, bukan pada pembuatan modelnya.
- ⏱️ **14 hari**: realistis untuk **MVP** dengan scope ketat. **21 hari**: realistis untuk **versi lengkap** dengan pengujian menyeluruh dan dashboard mitra.
- 🎓 **Keenam mata kuliah terwakili secara nyata**: Desain API (spesifikasi & kebijakan), Praktikum API (implementasi & dokumentasi), NLP (pipeline teks & n-gram), Analisis Algoritma (kompleksitas & benchmark), Pengenalan Pola (fitur, klasifikasi, evaluasi), dan Pengujian Perangkat Lunak (unit sampai UAT).
- 🔑 **Tiga keputusan desain terpenting**:
  1. Gunakan **analisis tingkat kalimat** lalu agregasikan ke tingkat artikel (agar top kata/n-gram per kelas bermakna untuk satu berita).
  2. Gunakan **3 kelas** (positif, negatif, netral) dan buat **panduan anotasi** yang jelas.
  3. Gunakan strategi **dataset hybrid** (SmSA + dataset berita berlabel sendiri) dan lakukan evaluasi khusus domain berita.

**Langkah pertama yang disarankan (hari ini):** kunci scope dengan MoSCoW, tulis definisi sentimen + panduan anotasi, buat draf `openapi.yaml`, dan mulai mengumpulkan data berita untuk dilabeli.

---

*Dokumen ini disusun sebagai bahan analisis awal dan dapat disesuaikan dengan arahan dosen pengampu serta kebutuhan mitra.*

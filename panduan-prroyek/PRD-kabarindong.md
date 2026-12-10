# Product Requirements Document (PRD) — Kabarindong (Rilis v1.0 / Tahap 0)

## Kabarindong: Sistem Analisis Sentimen Berita Online Bahasa Indonesia Berbasis Polaritas Peristiwa Tingkat Kalimat Menggunakan Support Vector Machine melalui Web dan REST API

| Atribut Dokumen | Detail |
|---|---|
| **Nama Produk** | **Kabarindong** |
| **Versi Dokumen** | `1.0` (Standard PRD — Rilis Tahap 0: SVM-First & Tanpa Anggaran) |
| **Tanggal Penyusunan** | 9 Desember 2026 |
| **Status** | Draft Final — Menunggu Review Tim & Konfirmasi Dosen Pengampu |
| **Target Rilis** | Tahap 0 selesai pada Hari ke-14 (Gerbang Upgrade); Finalisasi, UAT & Pengumpulan 6 MK pada Hari ke-21 |
| **Kapasitas Tim** | 7 Orang (Durasi Proyek: 21 Hari) |
| **Anggaran Infrastruktur** | Rp0 (Hosting Gratis + QRIS Manual Usaha Mikro) |
| **Dokumen Acuan** | [rencana-final-svm-first-pjbl.md](rencana-final-svm-first-pjbl.md) (v4 — Acuan Utama), [revisi-rencana-tanpa-anggaran-pjbl.md](revisi-rencana-tanpa-anggaran-pjbl.md) (v3), [jawaban-analisis-lanjutan-pjbl.md](jawaban-analisis-lanjutan-pjbl.md) (v2), [analisis-ide-proyek-pjbl.md](analisis-ide-proyek-pjbl.md) (v1) |

---

## Daftar Isi

1. [Executive Summary](#1-executive-summary)
2. [Problem Statement](#2-problem-statement)
3. [Goals & Objectives](#3-goals--objectives)
4. [User Personas](#4-user-personas)
5. [User Stories & Functional Requirements](#5-user-stories--functional-requirements)
6. [Success Metrics](#6-success-metrics)
7. [Scope](#7-scope)
8. [Technical Considerations](#8-technical-considerations)
9. [Design & UX Requirements](#9-design--ux-requirements)
10. [Timeline, Milestones & Team Plan](#10-timeline-milestones--team-plan)
11. [Risks & Mitigation](#11-risks--mitigation)
12. [Dependencies & Assumptions](#12-dependencies--assumptions)
13. [Open Questions](#13-open-questions)
14. [Stakeholder Sign-Off & Quality Checklist](#14-stakeholder-sign-off--quality-checklist)

---

## 1. Executive Summary

**Kabarindong** adalah platform *AI-as-a-Service* untuk analisis sentimen pemberitaan pada portal berita online berbahasa Indonesia melalui dua kanal terpadu: aplikasi **Web (B2C)** bagi pengguna umum/peneliti dan **REST API (B2B)** bagi mitra seperti tim humas, agensi PR, lembaga riset, dan developer. Sistem menerima tautan (URL) artikel berita atau teks berita manual, mengekstrak isi bersih secara aman, memprediksi sentimen pada **tingkat kalimat** menggunakan definisi operasional **polaritas peristiwa yang diberitakan** (Positif, Netral, Negatif), lalu mengagregasinya menjadi label sentimen artikel lengkap dengan skor keyakinan, visualisasi alur sentimen, distribusi kalimat, *explainability* kata/frasa pemicu, kalimat representatif, visualisasi leksikal per kelas, dan statistik teks.

Untuk menjamin proyek selesai 100% dalam 21 hari oleh tim 7 orang dengan **anggaran Rp0**, Rilis v1.0 (Tahap 0) menerapkan strategi **SVM-First**: seluruh **8 konten analisis sentimen inti (K1–K8)** dihasilkan oleh **satu model utama** yang ringan, cepat, dan terjelaskan, yaitu **Word + Character TF-IDF + Linear SVM terkalibrasi (`CalibratedClassifierCV`)**. Pendekatan ini menghilangkan risiko kehabisan memori (OOM) pada hosting gratis dan ketergantungan antrean GPU, sembari tetap menyediakan fitur platform lengkap: validasi URL 8 lapis + anti-SSRF, *fallback* input teks manual, autentikasi akun + 3 kredit gratis dengan mekanisme kredit atomik, **halaman Riwayat Analisis per akun**, pembayaran manual QRIS statis + konfirmasi WhatsApp + persetujuan admin, Partner API *by approval* dengan kunci API ter-hash, serta halaman legal.

Meskipun Rilis v1.0 berfokus penuh pada Tahap 0 berbasis SVM, sistem dibangun di atas **7 fondasi arsitektur modular** (termasuk antarmuka `SentimentPredictor`, penyimpanan `JSONB` berversi, penyimpanan dataset kalimat teks mentah asli, adapter `PaymentProvider`, serta tabel `organizations` dan `jobs`). Dengan fondasi ini, seluruh fitur lanjutan dari dokumen v1–v3—mulai dari fitur produk & B2B lanjutan (Upgrade 1), integrasi pembayaran otomatis Midtrans & Redis (Upgrade 2), hingga peningkatan model ke IndoBERT ONNX INT8 dan sentimen entitas + aspek penuh (Upgrade 3)—dapat ditambahkan secara bertahap setelah Tahap 0 lulus **Gerbang Upgrade Hari ke-14** tanpa membongkar ulang sistem, sekaligus memenuhi seluruh artefak penilaian **6 mata kuliah PjBL**.

---

## 2. Problem Statement

### 2.1 Latar Belakang Masalah

Setiap hari ribuan artikel berita online berbahasa Indonesia terbit di berbagai portal media. Pembaca kritis, peneliti komunikasi, jurnalis, hingga tim humas instansi/kampus sering membutuhkan cara cepat untuk memahami kecenderungan pemberitaan sebuah artikel—apakah peristiwa yang diberitakan bernilai positif, negatif, atau informatif/netral, bagian kalimat mana yang memicunya, serta kata/frasa apa yang dominan pada sisi positif maupun negatif.

Saat ini terdapat lima celah utama yang ingin diselesaikan oleh Kabarindong:

1. **Pemantauan dan Evaluasi Berita Masih Manual & Lambat**: Unit humas (misalnya humas kampus atau pemda), pers mahasiswa, dan peneliti masih membaca serta mengklasifikasikan kliping berita satu per satu secara manual, yang memakan waktu dan rentan subjektivitas inkonsisten.
2. **Definisi "Sentimen Berita" Sering Kabur & Tidak Terjelaskan (*Black-Box*)**: Sebagian besar alat analisis sentimen sederhana hanya mengeluarkan satu label akhir (Positif/Negatif) tanpa memisahkan kalimat informatif (Netral), tanpa definisi operasional yang jelas (apakah nada penulis atau polaritas peristiwa), dan tanpa menjelaskan kata atau kalimat mana yang menjadi bukti keputusan model.
3. ***Domain Mismatch* pada Model Sentimen Bahasa Indonesia**: Dataset publik yang umum tersedia (seperti SmSA) berasal dari ulasan atau komentar media sosial yang bergaya informal, sehingga akurasinya menurun drastis saat diterapkan langsung pada teks berita formal berbahasa Indonesia.
4. **Kegagalan Ekstraksi, Risiko Keamanan URL & Kerugian Kuota Pengguna**: Layanan berbasis input URL rentan terhadap tautan non-berita (beranda, video, media sosial), pemblokiran anti-bot/paywall, serangan *Server-Side Request Forgery* (SSRF), dan pengurangan kuota yang tidak adil saat analisis gagal atau pengguna ingin melihat ulang hasil sebelumnya.
5. **Hambatan Biaya Infrastruktur & Pembayaran untuk Produk Akademik**: Pengembangan produk *AI-as-a-Service* berbasis *deep learning* (GPU training, VPS RAM besar) dan *payment gateway* otomatis membutuhkan biaya rutin serta verifikasi administratif yang berisiko menggagalkan rilis tepat waktu pada proyek PjBL tanpa anggaran.

### 2.2 Dampak Jika Masalah Tidak Diselesaikan

- Pengguna umum dan mitra tidak memiliki alat yang transparan, terjangkau, dan khusus untuk struktur berita online Indonesia.
- Risiko kegagalan teknis (OOM di hosting gratis, *scope creep*, keterlambatan anotasi multi-tugas) dapat menghambat tercapainya produk yang stabil, publik, dan memenuhi seluruh rubrik 6 mata kuliah PjBL dalam 21 hari.

---

## 3. Goals & Objectives

### 3.1 Tujuan Produk (Product Goals)

1. Menghadirkan platform analisis sentimen berita online berbahasa Indonesia yang **transparan dan terjelaskan** dengan menghasilkan **8 konten analisis inti (K1–K8)** dari setiap artikel yang dianalisis.
2. Menyediakan pengalaman analisis yang **aman, adil, dan bebas buntu** melalui validasi URL 8 lapis + anti-SSRF, *fallback* input teks manual, mekanisme kredit atomik (*reserve → commit/release*), dan **halaman Riwayat Analisis per akun** agar hasil dapat dibuka kembali tanpa memotong kredit.
3. Menyediakan dua kanal layanan dari satu backend terpadu: **Web B2C** (3 kredit gratis, lalu paket kredit sekali beli) dan **REST API B2B (`/v1`)** dengan autentikasi `X-API-Key` berbasis persetujuan admin.

### 3.2 Tujuan Bisnis & Operasional (Business Goals)

1. Menjalankan operasional produk *AI-as-a-Service* secara nyata dengan **total biaya infrastruktur Rp0** (Cloudflare Pages + Hugging Face Spaces Docker + Supabase).
2. Mengoperasikan alur monetisasi paket kredit sekali beli (B2C) dan paket kuota API (B2B) secara tertib dan akuntabel melalui **QRIS statis usaha mikro + konfirmasi WhatsApp + persetujuan mutasi oleh admin** disertai buku besar kredit *append-only* dan log audit.

### 3.3 Tujuan Teknis & Arsitektur (Technical Goals)

1. Memastikan model produksi **TF-IDF + Linear SVM terkalibrasi** berjalan ringan (ukuran 2–20 MB, RAM < 200 MB, inferensi tingkat artikel < 100 ms di CPU) dengan akurasi teruji pada test set domain berita buatan sendiri.
2. Memasang seluruh **7 fondasi arsitektur modular** sejak Hari ke-1 sehingga peningkatan ke fitur Upgrade 1 (fitur produk/B2B), Upgrade 2 (Midtrans & Redis), dan Upgrade 3 (IndoBERT ONNX INT8 & sentimen entitas/aspek) dapat dilakukan secara aditif tanpa bongkar ulang.

### 3.4 Tujuan Akademik (6 Mata Kuliah PjBL)

Memenuhi seluruh luaran wajib 6 mata kuliah secara nyata dalam satu sistem terintegrasi:
- **Desain dan Penggunaan API** (`openapi.yaml` OpenAPI 3, versioning `/v1`, auth, rate limit, RFC 7807, adapter pembayaran).
- **Praktikum Desain dan Penggunaan API** (FastAPI publik, Swagger UI/ReDoc, Postman Collection, contoh klien Python/JS, integrasi Supabase Auth).
- **Pemrosesan Bahasa Alami** (scraping + hapus boilerplate, segmentasi kalimat Indonesia, pipeline preprocessing 3 jalur dengan pemertahanan negasi, n-gram, TF-IDF, Panduan Anotasi Tugas 1, dataset berita + EDA + Datasheet).
- **Pengenalan Pola** (eksperimen SVM E1–E5, 3 baseline pembanding, evaluasi pada SmSA & test set berita, F1-macro + bootstrap 95% CI, confusion matrix, McNemar's test, kalibrasi ECE/Brier, *explainability* koefisien SVM, Model Card).
- **Analisis Algoritma** (analisis kompleksitas Big-O + benchmark empiris 200–5.000 kata: Linear vs RBF SVM, Sastrawi tanpa/dengan `lru_cache`, `Counter` + min-heap vs full sort, perbandingan agregator AG-1..AG-5, token bucket, SHA-256 cache).
- **Pengujian Perangkat Lunak** (Test Plan ISO/IEC/IEEE 29119-3, unit test, integration test, API/contract test Newman, SSRF security test, CheckList behavioral test model, CI GitHub Actions, UAT berbasis SUS).

### 3.5 Non-Goals (Bukan Tujuan Rilis v1.0 / Tahap 0)

- Tidak melatih atau men-deploy model Deep Learning (IndoBERT / NER / sentimen entitas-aspek) di Tahap 0 (dipindahkan ke Upgrade 3 setelah gerbang Hari ke-14).
- Tidak membangun *payment gateway* otomatis (Midtrans) maupun langganan *auto-debit* di Tahap 0 (dipindahkan ke Upgrade 2).
- Tidak melakukan *crawling* massal portal berita, mengakali paywall/CAPTCHA, atau menyimpan/memublikasikan arsip teks berita penuh secara publik.

---

## 4. User Personas

### Persona 1 — Rina (Pengguna Web B2C: Mahasiswa / Peneliti / Pembaca Kritis)
- **Profil**: Mahasiswa tingkat akhir atau peneliti muda (20–28 tahun) yang sering membaca dan mengkaji pemberitaan isu publik (ekonomi, pendidikan, kebijakan) dari berbagai portal berita Indonesia.
- **Kebutuhan**: Memasukkan URL berita (atau menempelkan teks jika portal memblokir), langsung melihat apakah peristiwa dalam berita bersifat positif, netral, atau negatif beserta bukti kalimat dan kata pemicunya, lalu membuka kembali hasil analisis lama untuk bahan tugas/riset tanpa membayar ulang.
- **Kendala (*Pain Points*)**: Bingung mengapa alat sentimen biasa melabeli berita faktual secara tidak konsisten; kesal jika kuota terpotong saat tautan gagal diambil; sensitif terhadap harga sehingga ingin mencoba gratis (3 kredit) sebelum membeli paket kredit kecil sekali beli.

### Persona 2 — Pak Hendra (Pengguna B2B Non-Teknis / Pengambil Keputusan: Humas Kampus, Humas Pemda, atau Agensi PR)
- **Profil**: Staf atau kepala unit humas/komunikasi (30–48 tahun) yang bertanggung jawab memantau pemberitaan organisasi di media online (kandidat mitra UAT).
- **Kebutuhan**: Mendapatkan ringkasan sentimen artikel yang objektif dan dapat dipertanggungjawabkan ke pimpinan (lengkap dengan kalimat paling positif/negatif dan distribusi kalimat), memahami aturan layanan/privasi secara transparan, serta memiliki akses paket kuota yang terukur.
- **Kendala (*Pain Points*)**: Proses kliping dan penilaian sentimen manual memakan waktu; membutuhkan definisi sentimen yang jelas dan tidak menyesatkan; belum tentu memiliki tim developer sendiri (sehingga tetap memanfaatkan Web + Riwayat di Tahap 0, dan menjadi target utama Dashboard Mitra di Upgrade 1).

### Persona 3 — Dimas (Pengguna B2B Teknis: Developer Mitra / Integrator Sistem)
- **Profil**: Software engineer (23–35 tahun) di tim media monitoring, lembaga riset, atau unit IT mitra yang ingin mengintegrasikan analisis sentimen berita ke aplikasi atau *pipeline* data internal.
- **Kebutuhan**: REST API `/v1` yang stabil dengan dokumentasi OpenAPI 3 / Swagger UI / ReDoc, Postman Collection, contoh klien siap pakai, autentikasi `X-API-Key`, header informasi rate limit dan sisa kuota, serta struktur respons JSON yang konsisten dan terprediksi.
- **Kendala (*Pain Points*)**: Dokumentasi API tidak sinkron dengan implementasi, format error tidak seragam, atau perubahan skema JSON mendadak yang merusak integrasi (*breaking changes*).

### Persona 4 — Sari (Admin Sistem / Tim Operasional PjBL)
- **Profil**: Anggota tim pengembang Kabarindong yang bertugas bergiliran mengelola verifikasi pembayaran manual, persetujuan mitra API, dan pengawasan operasional sistem.
- **Kebutuhan**: Antrean pesanan QRIS berstatus `MENUNGGU_VERIFIKASI` yang terurut waktu lengkap dengan nominal unik dan nomor pesanan agar mudah dicocokkan dengan mutasi aplikasi merchant, tombol setujui/tolak dengan alasan, daftar pengajuan akses Partner API, serta log audit permanen demi transparansi keuangan tim.
- **Kendala (*Pain Points*)**: Risiko bukti transfer palsu bila hanya melihat tangkapan layar, bentrok nominal antar-pesanan, dan potensi kesalahan penambahan kredit ganda (*race condition*).

---

## 5. User Stories & Functional Requirements

Seluruh kebutuhan fungsional Rilis v1.0 (Tahap 0) dikelompokkan ke dalam 6 Epic (`US-01` s.d. `US-18`) dan diikuti oleh Kebutuhan Non-Fungsional (`NFR-01` s.d. `NFR-08`).

### Epic 1: Analisis Berita & Validasi Input (URL & Teks Manual)

#### `US-01`: Analisis Artikel Berita dari URL dengan Validasi 8 Lapis & Anti-SSRF
> **As a** pengguna Web (B2C) atau developer mitra (B2B),
> **I want to** mengirimkan URL artikel berita online berbahasa Indonesia untuk dianalisis sentimennya secara otomatis,
> **So that** saya memperoleh hasil analisis sentimen artikel yang akurat tanpa harus menyalin teks secara manual dan tanpa risiko kegagalan sistem atau celah keamanan.

**Acceptance Criteria:**
- Sistem menerapkan **validasi URL 8 lapis**: (L1) sintaks & panjang ≤ 2.048 karakter + auto-prefix `https://`, (L2) skema `http`/`https` & port `80`/`443` tanpa kredensial `user:pass@`, (L3) normalisasi host lowercase & penghapusan parameter pelacak (`utm_*`, `fbclid`, `gclid`, `_ga`, `ref`) + fragmen `#`, (L4) penolakan daftar blokir domain non-berita (media sosial, marketplace, situs video), (L5) resolusi DNS + pemblokiran IP privat/loopback/link-local/metadata cloud (`127.0.0.1`, `10.x`, `192.168.x`, `169.254.169.254`, dll.) yang **diulang pada setiap redirect (maks. 5 hop)**, (L6) status HTTP 2xx, `Content-Type` HTML, ukuran respons ≤ 5 MB, connect timeout 5 dtk & read timeout 10 dtk, (L7) skor deteksi artikel berita (JSON-LD `NewsArticle`, `og:type`, tanggal terbit, panjang teks, kepadatan tautan, pola path bukan `/video/`/`/foto/`/`/tag/`/`/indeks/`/`/live/`), dan (L8) kualitas konten minimal **≥ 100 kata**, terdeteksi Bahasa Indonesia (`lingua-py`/`fastText lid`), bukan paywall/anti-bot/JS-only.
- Ekstraksi teks artikel dan metadata (judul, tanggal terbit, domain portal) menggunakan `trafilatura` disertai pembersihan *boilerplate* (caption foto, "Baca juga", iklan, kredit editor).
- Apabila validasi atau pengambilan halaman gagal pada lapis mana pun (termasuk halaman CAPTCHA/403 anti-bot yang tidak boleh diakali), sistem mengembalikan error terstruktur sesuai **RFC 7807** (`application/problem+json`) dengan salah satu dari 17 kode error standar (Bagian 8.4), flag `"credit_charged": false`, dan **tidak memotong kredit pengguna**.
- Apabila URL kanonik yang sama dianalisis kembali oleh akun yang sama dalam rentang **24 jam**, hasil diambil dari cache tanpa memotong kredit baru.

#### `US-02`: Fallback Analisis via Input Teks Manual
> **As a** pengguna Web atau developer mitra yang menghadapi portal terblokir, berbayar (*paywall*), atau berbasis JavaScript penuh,
> **I want to** menempelkan judul dan isi teks berita secara manual untuk dianalisis melalui alur NLP dan model SVM yang sama,
> **So that** proses analisis berita saya tetap dapat diselesaikan tanpa jalan buntu.

**Acceptance Criteria:**
- Tersedia tab/mode **"Input Teks Manual"** secara permanen pada antarmuka Web serta tombol pintas **"Gunakan Input Teks Manual"** pada setiap pesan error scraping (`SOURCE_BLOCKED`, `PAYWALLED`, `JS_REQUIRED`, `SOURCE_TIMEOUT`, `SOURCE_UNREACHABLE`, `NOT_AN_ARTICLE`).
- Tersedia endpoint `POST /v1/analyses/text` yang menerima field wajib `title` (judul) dan `content` (isi berita), serta `portal` atau `source_url` (opsional).
- Input teks manual divalidasi panjangnya (batas 200–10.000 kata sesuai revisi v3 §5; lihat `OQ-05` untuk penyelarasan ambang bawah) dan dideteksi berbahasa Indonesia (`NOT_INDONESIAN` jika bukan Bahasa Indonesia).
- Judul tetap dipisahkan dari isi saat segmentasi kalimat agar pembobotan judul (`w_judul`) pada rumus agregasi artikel berjalan konsisten dengan analisis berbasis URL.
- Analisis teks manual yang berhasil memotong 1 kredit (atau 1 kuota API) dan menghasilkan ke-8 konten analisis inti (K1–K8) secara penuh.

---

### Epic 2: Delapan Konten Hasil Analisis Sentimen Berbasis SVM (K1–K8)

#### `US-03`: Label Sentimen Artikel, Skor Keyakinan, Lencana Keyakinan Rendah & Lencana Campuran (K1)
> **As a** pengguna Web atau mitra API,
> **I want to** melihat label sentimen utama artikel (Positif, Netral, atau Negatif) beserta skor keyakinan terkalibrasi, indikator keyakinan rendah, dan lencana campuran,
> **So that** saya dapat memahami kesimpulan polaritas peristiwa berita secara cepat sekaligus mengetahui tingkat kepastiannya secara jujur.

**Acceptance Criteria:**
- Setiap kalimat diklasifikasikan oleh model **Linear SVM terkalibrasi (`CalibratedClassifierCV`)** menjadi probabilitas terkalibrasi `[p_neg, p_neu, p_pos]` berdasar definisi **Polaritas Peristiwa yang Diberitakan**.
- Agregasi tingkat artikel menggunakan **rumus Net Tone Tertimbang dengan Bobot Muatan Sentimen (v2 §8.3)**:
  - Skor kalimat: $s_i = p_i(\text{pos}) - p_i(\text{neg}) \in [-1, 1]$
  - Bobot muatan sentimen: $o_i = 1 - p_i(\text{neu})$, bobot gabungan $v_i = w_i \cdot o_i$ dengan bobot posisi awal $w_{\text{judul}} = 2{,}0$, $w_{\text{lead}} = 1{,}5$ (2–3 kalimat pertama), $w_{\text{body}} = 1{,}0$ (nilai final dituning pada set validasi artikel).
  - Net tone artikel $S = \frac{\sum v_i s_i}{\sum v_i}$ dan intensitas $I = \frac{\sum v_i}{\sum w_i}$.
  - Aturan label: jika $I < \iota$ (awal `0,15`) → **Netral**; jika $S \ge \tau$ (awal `0,20`) → **Positif**; jika $S \le -\tau$ → **Negatif**; selain itu → **Netral**.
- Menampilkan **Lencana "Campuran"** (`"mixed": true`) apabila porsi bobot kalimat positif ≥ 30% **dan** porsi bobot kalimat negatif ≥ 30% (bukan kelas ke-4, melainkan indikator tambahan).
- Menampilkan **Lencana "Keyakinan Rendah"** (`"low_confidence": true`) apabila $|S|$ berada dekat batas ambang $\tau$, margin *decision function* mendekati nol, atau rata-rata probabilitas maksimum kalimat di bawah ambang (misal `< 0,60`).
- Halaman Web menampilkan kartu label utama, skor keyakinan (%) beserta indikator visual, dan lencana status; API mengembalikan objek `sentiment` lengkap (`label`, `confidence`, `net_tone`, `intensity`, `mixed`, `low_confidence`, `probabilities`).

#### `US-04`: Distribusi Sentimen Kalimat & Alur Sentimen (K2 & K3)
> **As a** pengguna yang ingin mengevaluasi keberimbangan sebuah artikel berita,
> **I want to** melihat proporsi jumlah/persentase kalimat Positif, Netral, dan Negatif serta grafik alur perubahan sentimen dari judul hingga kalimat terakhir,
> **So that** saya tahu apakah keseluruhan artikel konsisten bernada negatif/positif atau hanya bagian tertentu saja.

**Acceptance Criteria:**
- **K2 (Distribusi Kalimat)**: Menghitung jumlah absolut dan persentase kalimat pada masing-masing kelas (`positive`, `neutral`, `negative`) sehingga total persentase = 100% (±0,1% pembulatan), divisualisasikan dengan *donut chart* atau *stacked bar chart* interaktif.
- **K3 (Alur Sentimen / *Sentiment Flow*)**: Menampilkan *line chart* interaktif berurutan dari indeks kalimat `0` (judul, ditandai `is_title: true`) hingga kalimat terakhir dengan sumbu vertikal skor kontinu $s_i \in [-1, +1]$ dan garis referensi nol (`y = 0`).
- Mengarahkan kursor (*hover*) atau mengetuk titik pada grafik alur sentimen menampilkan nomor kalimat, label, skor polaritas, dan cuplikan singkat kalimat tersebut.

#### `US-05`: Explainability Kata/Frasa Pemicu & Kalimat Paling Mewakili Sentimen (K5 & K6)
> **As a** pembaca kritis atau staf humas yang perlu mempertanggungjawabkan hasil analisis,
> **I want to** melihat daftar kata/frasa yang paling kuat mendorong prediksi Positif dan Negatif serta kutipan kalimat yang paling mewakili kedua kelas tersebut,
> **So that** saya dapat memverifikasi alasan di balik keputusan model secara transparan dan tidak menganggap model sebagai kotak hitam.

**Acceptance Criteria:**
- **K5 (Explainability Linear SVM)**: Kontribusi setiap kata/bigram pada fitur `word_tfidf` terhadap kelas $c$ dihitung secara deterministik dari matriks bobot rata-rata `LinearSVC`: $\text{contrib}(j, c) = x_j \cdot W_{c, j}$.
- Menampilkan daftar top kata/frasa pemicu untuk sisi Positif dan sisi Negatif (maks. 10 fitur per sisi di tingkat artikel dengan skor kontribusi positif terbesar) dalam bentuk *horizontal bar chart* serta sorotan kata pemicu di dalam masing-masing kalimat (`top_terms`).
- **K6 (Top Kalimat Paling Mewakili)**: Mengambil **2–3 kalimat** dengan nilai `decision_function` (jarak terhadap *hyperplane*) tertinggi untuk kelas Positif dan 2–3 kalimat tertinggi untuk kelas Negatif (bila tersedia pada artikel), ditampilkan dalam kartu kutipan "Kalimat Paling Positif" dan "Kalimat Paling Negatif".
- Jika salah satu kelas tidak memiliki kalimat yang diprediksi masuk kelas tersebut, panel menampilkan keterangan informatif (misal *"Tidak ditemukan kalimat berpolaritas positif pada artikel ini"*).

#### `US-06`: Visualisasi Leksikal Per Kelas Kalimat — Wordcloud, Top 15 Kata, Bigram & Trigram (K7)
> **As a** peneliti atau pengguna umum,
> **I want to** melihat Wordcloud, Top 15 kata, Bigram, dan Trigram secara terpisah untuk kelompok kalimat Positif dan kelompok kalimat Negatif,
> **So that** saya dapat mengidentifikasi topik dan pola frasa utama yang muncul pada bagian berita bernilai positif maupun negatif.

**Acceptance Criteria:**
- Pemrosesan teks untuk visualisasi menggunakan **Jalur 2 (`preprocess_for_viz`)**: *case folding*, penghapusan stopword umum **tanpa menghapus kata negasi** (`tidak`, `bukan`, `belum`, `jangan`, `tanpa`, `tak`, `kurang`), penghapusan **stopword domain berita** (`kata`, `ujar`, `ujarnya`, `jelasnya`, `menurut`, `detikcom`, `kompas.com`, `baca juga`, `advertisement`, `halaman`, dll.), serta pengelompokan frekuensi berdasarkan stem Sastrawi namun **menampilkan bentuk kata asli yang paling sering muncul di artikel** (bukan hasil stemming mentah).
- Perhitungan Top 15 kata, Bigram, dan Trigram menggunakan `Counter` + *min-heap* (`heapq.nlargest`) dengan kompleksitas $O(V \log k)$.
- **Ambang Minimum Wajib**: Wordcloud, Top 15 kata, Bigram, dan Trigram untuk suatu kelas (Positif atau Negatif) **hanya dirender jika kelas tersebut memiliki minimal ≥ 3 kalimat** (`min_sentences_threshold: 3`). Jika `< 3` kalimat, UI menampilkan pesan informatif *"Tidak cukup kalimat [Positif/Negatif] untuk dianalisis (ditemukan N kalimat, minimal 3)"* dan API tetap mengembalikan flag/array kosong sesuai skema.
- API mengembalikan data frekuensi dalam bentuk JSON (bukan file gambar), sedangkan frontend Next.js merender Wordcloud dan *bar chart* interaktif dengan tab **Top 15 Kata | Bigram | Trigram** dalam tata letak 2 kolom (Positif vs Negatif).

#### `US-07`: Statistik Teks, Rasio Muatan Sentimen & Highlight Kalimat Berwarna Privat (K8 & K4)
> **As a** pengguna Web yang ingin meninjau konteks artikel secara cepat,
> **I want to** melihat metrik statistik teks artikel beserta panel cuplikan kalimat ber-highlight warna sesuai kelas sentimen dan filter kelas,
> **So that** saya dapat membaca bagian-bagian kunci artikel secara terarah tanpa melanggar hak cipta portal berita.

**Acceptance Criteria:**
- **K8 (Statistik Teks & Rasio Muatan)**: Menampilkan jumlah kata (`word_count`), jumlah kalimat (`sentence_count`), estimasi waktu baca (`ceil(word_count / 200)` menit), dan rasio muatan sentimen / `sentiment_density` = `(jumlah kalimat positif + negatif) / total kalimat` dalam persentase pada bar metrik ringkas di bagian atas halaman hasil.
- **K4 (Highlight Kalimat Berwarna Privat)**: Menampilkan daftar **cuplikan kalimat** artikel dengan warna latar pembeda disertai lencana teks/ikon (hijau + `[+]` untuk Positif, merah + `[-]` untuk Negatif, abu-abu + `[=]` untuk Netral), skor per kalimat, sorotan kata pemicu, filter kelas (`Semua | Positif | Netral | Negatif`), serta tautan langsung menuju artikel asli di portal sumber.
- **Kepatuhan Hak Cipta & Retensi Data**: Panel cuplikan kalimat hanya dapat diakses secara privat oleh pemilik akun/API key (tidak ada halaman publik untuk indeks arsip teks berita). Cache teks penuh hasil ekstraksi otomatis dihapus dari penyimpanan setelah TTL **24 jam hingga maksimal 7 hari**; data permanen di database hanya menyimpan metadata, hasil analisis terstruktur, dan cuplikan kalimat terbatas (*snippet*).

---

### Epic 3: Akun Pengguna, Kuota Kredit Atomik & Riwayat Analisis (P3 & P8)

#### `US-08`: Registrasi, Autentikasi & Pemberian 3 Kredit Gratis
> **As a** calon pengguna baru di Web,
> **I want to** mendaftar dan masuk menggunakan akun Google atau email terverifikasi dan langsung menerima 3 kredit analisis gratis,
> **So that** saya dapat menguji kualitas analisis Kabarindong sebelum memutuskan membeli paket kredit.

**Acceptance Criteria:**
- Autentikasi Web menggunakan **Supabase Auth** mendukung **Google OAuth** dan **Email + Password dengan verifikasi email**.
- Setiap akun baru yang terverifikasi secara otomatis menerima tepat **3 kredit gratis sekali seumur akun** yang tercatat sebagai baris transaksi awal di buku besar `credit_transactions` (`reason = 'SIGNUP_BONUS'`, `amount = +3`).
- Pengguna yang belum login tidak dapat menjalankan analisis URL/teks (`401 Unauthorized` di backend, diarahkan ke halaman login di Web).
- Sistem menerapkan proteksi anti-penyalahgunaan dasar: 1 akun per alamat email, blokir domain email sekali pakai (*disposable email*), dan rate limit per IP pada endpoint autentikasi/analisis.

#### `US-09`: Mekanisme Kredit Atomik (*Reserve → Commit / Release*)
> **As a** pengguna Web yang memiliki sisa kredit terbatas,
> **I want to** jaminan bahwa kredit saya hanya terpotong saat analisis benar-benar berhasil dan tidak terpotong ganda meski saya menekan tombol dua kali bersamaan,
> **So that** saldo kredit saya selalu akurat dan adil.

**Acceptance Criteria:**
- Saat permintaan analisis baru diterima (dan bukan *cache hit* 24 jam akun yang sama), sistem menahan 1 kredit secara atomik di PostgreSQL (`UPDATE users SET credit_balance = credit_balance - 1, credit_reserved = credit_reserved + 1 WHERE id = :uid AND credit_balance >= 1 RETURNING credit_balance`).
- Jika `credit_balance < 1`, sistem menolak dengan HTTP `402 Payment Required` (`INSUFFICIENT_CREDIT`) dan di Web mengarahkan pengguna ke halaman pembelian paket kredit QRIS.
- Jika dua permintaan bersamaan dikirim saat saldo = 1, tepat 1 permintaan lolos dan 1 permintaan menerima `402` (0 *race condition*).
- Jika analisis **sukses**: kredit yang ditahan diubah menjadi terpotong permanen (`COMMITTED`), `credit_reserved` dikurangi 1, dan 1 entri `credit_transactions` (`amount = -1`, `reason = 'ANALYSIS_USAGE'`) dicatat secara atomik.
- Jika analisis **gagal** (validasi URL gagal, scraping gagal/timeout, atau error internal 5xx): kredit yang ditahan langsung dikembalikan ke `credit_balance` (`RELEASED`), termasuk mekanisme pembersihan otomatis untuk penahanan menggantung yang melewati batas waktu 5 menit.

#### `US-10`: Halaman Riwayat Analisis per Akun (P8)
> **As a** pengguna Web atau mitra API,
> **I want to** melihat daftar seluruh analisis berita yang pernah saya lakukan dan membuka kembali detail hasilnya kapan saja,
> **So that** saya dapat meninjau ulang hasil riset atau pekerjaan saya tanpa harus menganalisis ulang dan tanpa memotong kredit kembali.

**Acceptance Criteria:**
- Tersedia halaman **Riwayat Analisis** pada navigasi utama Web (khusus pengguna yang sudah login) yang memanggil endpoint `GET /v1/analyses` berpaginasi (default 10–20 item per halaman, terurut terbaru).
- Setiap baris riwayat menampilkan minimal: judul artikel, nama portal (atau label `"Teks Manual"`), label sentimen akhir + skor keyakinan (termasuk lencana Campuran / Keyakinan Rendah bila ada), waktu analisis, dan tombol **"Lihat Detail"**.
- Tersedia filter dasar berdasarkan label sentimen (`Semua | Positif | Netral | Negatif`) dan pencarian sederhana berdasarkan judul/portal.
- Mengklik **"Lihat Detail"** memanggil `GET /v1/analyses/{id}` dan menampilkan kembali seluruh **8 konten analisis inti (K1–K8)** dari `analyses.result` (JSONB) **dengan 0 kredit terpotong**.
- Kontrol akses ketat (*object-level authorization*): pengguna A atau API key organisasi A tidak dapat mengakses detail analisis milik pengguna/organisasi B (`403 Forbidden` atau `404 Not Found`).

---

### Epic 4: Pembayaran Manual QRIS + WhatsApp & Dashboard Admin (P4)

#### `US-11`: Pembuatan Pesanan Paket Kredit Sekali Beli & Instruksi QRIS
> **As a** pengguna Web yang kredit gratisnya habis,
> **I want to** memilih paket kredit sekali beli dan melihat instruksi pembayaran QRIS lengkap dengan nominal unik dan nomor pesanan,
> **So that** saya dapat melakukan pembayaran dengan mudah menggunakan aplikasi bank atau dompet digital apa pun.

**Acceptance Criteria:**
- Halaman Paket & Harga menampilkan paket kredit **sekali beli (*pay-as-you-go*)** yang seluruh fitur di dalamnya selaras 100% dengan kapabilitas Tahap 0 (tidak mencantumkan fitur Upgrade seperti ekspor PDF atau perbandingan multi-URL).
- Saat pengguna memilih paket dan menekan **"Buat Pesanan"** (`POST /orders`), backend melalui antarmuka `PaymentProvider` (`ManualQrisProvider`) membuat pesanan dengan:
  - Nomor pesanan unik berformat `ORD-YYYYMMDD-XXXX`
  - Nominal bayar = `harga_paket - kode_unik` (kode unik `1–99` yang dijamin **tidak bentrok** dengan pesanan aktif lain berstatus `MENUNGGU_PEMBAYARAN` atau `MENUNGGU_VERIFIKASI`)
  - Status awal `MENUNGGU_PEMBAYARAN` dan batas waktu `expires_at` = **24 jam** sejak dibuat.
- Harga selalu diambil dari tabel `plans` di database server, tidak pernah mempercayai nominal dari payload frontend.
- Halaman pembayaran menampilkan gambar **QRIS statis merchant usaha mikro**, **nama resmi merchant** (*"Pastikan nama penerima di aplikasi Anda: [NAMA MERCHANT]"*), nomor pesanan, nominal persis dengan tombol **Salin Nominal**, hitung mundur 24 jam, dan informasi jam operasional verifikasi admin.

#### `US-12`: Konfirmasi Pembayaran via WhatsApp & Unggah Bukti Opsional
> **As a** pengguna yang telah menyelesaikan transfer QRIS,
> **I want to** menandai pesanan telah dibayar, mengunggah bukti transfer secara opsional, dan langsung mengirim pesan konfirmasi otomatis ke WhatsApp admin,
> **So that** pembayaran saya segera diverifikasi oleh admin tanpa risiko salah ketik nomor pesanan atau nominal.

**Acceptance Criteria:**
- Pengguna dapat mengunggah gambar bukti pembayaran secara opsional (validasi tipe JPG/PNG/WebP, ukuran ≤ 2 MB, disimpan di **Supabase Storage** privat) lalu menekan tombol **"Saya Sudah Bayar"**.
- Status pesanan berubah dari `MENUNGGU_PEMBAYARAN` menjadi `MENUNGGU_VERIFIKASI`.
- **Tidak ada pemberian kredit otomatis maupun kredit bonus sementara** pada tahap ini; sistem menampilkan pesan jujur bahwa kredit akan masuk setelah admin memverifikasi mutasi masuk.
- Tersedia tombol **"Konfirmasi via WhatsApp"** berupa tautan *click-to-chat* resmi `https://wa.me/<NOMOR_ADMIN>?text=<PESAN_ENCODED>` berisi nomor pesanan, nominal persis, nama paket, dan email akun pengguna (tanpa menggunakan bot/pustaka otomatisasi WA tidak resmi).
- Pesanan yang melewati `expires_at` (24 jam) dalam status `MENUNGGU_PEMBAYARAN` otomatis beralih menjadi `KEDALUWARSA` dan tidak dapat dikonfirmasi lagi.

#### `US-13`: Verifikasi Mutasi, Persetujuan Admin & Audit Log di Dashboard Admin
> **As a** Admin Sistem (Sari),
> **I want to** meninjau antrean pesanan berstatus `MENUNGGU_VERIFIKASI`, mencocokkannya dengan mutasi masuk pada aplikasi merchant QRIS, lalu menyetujui atau menolak pesanan dengan catatan,
> **So that** kredit pelanggan bertambah secara akurat dan setiap transaksi tercatat dalam jejak audit tim yang akuntabel.

**Acceptance Criteria:**
- Dashboard Admin hanya dapat diakses oleh akun dengan peran `admin` (otorisasi diverifikasi di backend pada setiap endpoint `/admin/*`).
- Menampilkan antrean pesanan berstatus `MENUNGGU_VERIFIKASI` terurut dari yang paling lama menunggu (*FIFO*), berisi: nomor pesanan, email pengguna, paket, nominal persis (termasuk kode unik), waktu pembuatan, dan tautan bukti pembayaran (jika diunggah).
- Saat admin menekan **"Setujui"**: dalam **satu transaksi database atomik + row-level lock (`SELECT ... FOR UPDATE`)**, sistem memverifikasi status masih `MENUNGGU_VERIFIKASI` (idempoten: klik ganda tidak menggandakan kredit), mengubah status pesanan menjadi `DISETUJUI`, menambahkan kredit ke `users.credit_balance` (atau kuota paket API ke `organizations`), mencatat baris baru di `credit_transactions` (*append-only*, tidak pernah dihapus/diedit), dan mencatat entri di `audit_logs` (`actor_id`, `action`, `order_id`, `timestamp`, `note`).
- Saat admin menekan **"Tolak"**: admin wajib mengisi alasan penolakan (misal *"Dana belum ditemukan di mutasi"*), status pesanan berubah menjadi `DITOLAK`, dicatat di `audit_logs`, dan status penolakan beserta alasannya tampil pada riwayat pesanan pengguna di Web.

---

### Epic 5: Partner API B2B, Onboarding *By Approval* & Manajemen API Key (P5)

#### `US-14`: Pendaftaran Mitra API (*By Approval* Admin) & Penetapan Kuota
> **As a** perwakilan calon mitra (humas/agensi/peneliti/developer),
> **I want to** mengajukan permohonan akses Partner API untuk organisasi saya dan menunggu persetujuan admin,
> **So that** organisasi saya mendapatkan akses resmi dengan kuota serta rate limit sesuai kebutuhan atau paket yang disepakati.

**Acceptance Criteria:**
- Tersedia halaman **"Akses Partner API"** di Web tempat pengguna yang sudah login dapat mengisi formulir pengajuan organisasi: nama organisasi, jenis organisasi (Humas/Kampus/Media/Riset/Swasta/Lainnya), deskripsi kebutuhan, dan kontak PIC.
- Pengajuan tersimpan di tabel `organizations` dengan status `PENDING`.
- Admin meninjau daftar pengajuan di Dashboard Admin dan dapat **Menyetujui** (memilih paket kuota awal, misalnya tier Sandbox gratis untuk uji coba / Mitra Strategis UAT, atau mengaktifkan paket kuota berbayar setelah pesanan QRIS disetujui) atau **Menolak** dengan catatan alasan.
- Status persetujuan langsung terlihat pada panel Partner API milik pemohon.

#### `US-15`: Manajemen API Key & Pemantauan Pemakaian Kuota
> **As a** developer mitra yang organisasinya telah disetujui,
> **I want to** membuat, melihat daftar, mencabut (*revoke*) API key milik organisasi saya, serta memantau sisa kuota periode berjalan,
> **So that** saya dapat mengintegrasikan Kabarindong ke sistem internal secara aman dan mengontrol pemakaian kuota.

**Acceptance Criteria:**
- Pemilik/developer organisasi yang berstatus `APPROVED` dapat membuat API key baru dengan prefix identifikasi (`sk_test_` untuk environment uji atau `sk_live_` untuk produksi) serta label/deskripsi.
- API key mentah **hanya ditampilkan tepat satu kali** pada saat pembuatan (dengan tombol salin dan peringatan keamanan); database **hanya menyimpan hash SHA-256** (`key_hash`), `key_prefix`, `environment`, dan `scopes` (default Tahap 0: `analyses:write,analyses:read,usage:read`).
- Pengguna dapat mencabut (*revoke*) API key kapan saja; API key yang dicabut langsung ditolak (`401 Unauthorized`) pada permintaan berikutnya.
- Endpoint `GET /v1/usage` (dan panel Partner API di Web) menampilkan kuota total periode berjalan, kuota terpakai, sisa kuota, tanggal akhir periode, dan batas rate limit per menit.

#### `US-16`: Konsumsi REST API `/v1`, Rate Limiting, OpenAPI & Postman Collection
> **As a** developer mitra (Dimas),
> **I want to** memanggil endpoint analisis berita RESTful `/v1` menggunakan header `X-API-Key` dengan dokumentasi interaktif, format error standar, dan koleksi Postman,
> **So that** saya dapat mengintegrasikan layanan dalam hitungan menit tanpa kebingungan teknis.

**Acceptance Criteria:**
- Menyediakan 6 endpoint inti `/v1`: `GET /v1/health`, `POST /v1/analyses`, `POST /v1/analyses/text`, `GET /v1/analyses` (riwayat terpaginasi), `GET /v1/analyses/{id}`, dan `GET /v1/usage`.
- Autentikasi API memakai header `X-API-Key`. Permintaan tanpa kunci atau kunci tidak valid/dicabut mengembalikan `401 Unauthorized`; kuota habis mengembalikan `402 Payment Required`; melebihi rate limit mengembalikan `429 Too Many Requests` + header `Retry-After`.
- Rate limiting per API key (dan per akun/IP di Web) diterapkan menggunakan algoritma *token bucket* atau *sliding window counter* berbasis tabel PostgreSQL (tanpa Redis di Tahap 0), dan setiap respons API menyertakan header `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`, serta `X-Quota-Remaining`.
- Seluruh respons mematuhi spesifikasi **OpenAPI 3 (`openapi.yaml`)** yang dipublikasikan otomatis melalui **Swagger UI (`/docs`)** dan **ReDoc (`/redoc`)**, disertai **Postman Collection** dan minimal **1 contoh skrip klien (Python/JavaScript)** di repositori.
- Setiap respons error mengikuti format standar **RFC 7807 (`application/problem+json`)**.

---

### Epic 6: Kepatuhan Legal & Artefak Akademik 6 Mata Kuliah (P6 & P7)

#### `US-17`: Halaman Informasi Produk, Harga & Legal Transparan
> **As a** pengguna Web atau calon mitra yang akan mendaftar atau membayar,
> **I want to** membaca informasi produk, rincian paket harga, Syarat & Ketentuan, Kebijakan Privasi, dan Kebijakan Refund secara jelas,
> **So that** saya memahami hak, kewajiban, keterbatasan proyek akademik, dan perlindungan data pribadi saya.

**Acceptance Criteria:**
- Tersedia halaman publik tanpa login: **Beranda + Penjelasan Layanan**, **Harga (B2C & B2B)**, **Syarat & Ketentuan**, **Kebijakan Privasi**, dan **Kebijakan Refund**.
- **Syarat & Ketentuan** secara eksplisit mencantumkan: (a) Kabarindong adalah produk proyek akademik tanpa jaminan SLA 99,9%, (b) aturan pemotongan dan pengembalian kredit (gagal/error tidak dipotong, URL sama 24 jam dari cache tidak dipotong), (c) definisi sentimen adalah polaritas peristiwa (bukan penilaian kebenaran fakta atau opini hukum), serta (d) larangan penyalahgunaan API untuk disinformasi atau *scraping* berlebihan.
- **Kebijakan Privasi** mengacu prinsip **UU No. 27 Tahun 2022 (UU PDP)**: menjelaskan data apa yang disimpan (email/nama akun, riwayat URL & hasil analisis, data pesanan), kebijakan penghapusan otomatis cache teks berita penuh (TTL 24 jam–7 hari), serta kontak dukungan admin.
- **Kebijakan Refund** menjelaskan mekanisme pengembalian kredit otomatis saat kegagalan sistem dan prosedur pengajuan pengembalian dana untuk kredit yang belum terpakai.

#### `US-18`: Keterlacakan Model & Kelengkapan Artefak Evaluasi Ilmiah
> **As a** dosen pengampu dan anggota tim PjBL,
> **I want to** menelusuri versi model dan versi skema pada setiap hasil analisis serta memverifikasi eksperimen SVM, kompleksitas algoritma, dan pengujian otomatis secara reproduksibel,
> **So that** kualitas ilmiah dan rekayasa perangkat lunak proyek dapat diaudit dan dinilai secara objektif pada seluruh 6 mata kuliah.

**Acceptance Criteria:**
- Setiap respons API dan baris di tabel `analyses` wajib mencatat `model_version` (misal `"svm-linear-tfidf-v1.0"`) dan `schema_version` (`"1.0"`).
- Endpoint `GET /v1/health` mengembalikan status layanan, `model_backend` (`"svm"`), `model_version`, dan status koneksi database.
- Repositori menyediakan artefak reproduksibel: `openapi.yaml`, Postman Collection + contoh klien, Panduan Anotasi Tugas 1, Datasheet for Dataset & Model Card, notebook eksperimen SVM E1–E5 + baseline + McNemar test, laporan kompleksitas & benchmark empiris (200–5.000 kata), serta suite `pytest` + workflow CI GitHub Actions yang berstatus hijau.

---

### Kebutuhan Non-Fungsional (Non-Functional Requirements)

| Kode | Kategori | Spesifikasi Terukur |
|---|---|---|
| **NFR-01** | **Performa & Latensi** | Inferensi model SVM murni `< 100 ms` per artikel (20–30 kalimat) di CPU; total latensi `POST /v1/analyses` (*warm*) **p95 < 3 detik** (termasuk fetch & ekstraksi HTML); `GET /v1/analyses` (riwayat) **p95 < 500 ms**. |
| **NFR-02** | **Jejak Memori & Portabilitas** | Ukuran artefak model `.joblib` ≤ 25 MB; konsumsi RAM backend + model saat idle/aktif **< 250 MB** sehingga nyaman berjalan di Hugging Face Spaces (16 GB RAM) maupun *fallback* Render/Koyeb (512 MB RAM). |
| **NFR-03** | **Keamanan & Anti-SSRF** | 100% alamat IP privat/loopback/metadata cloud diblokir termasuk via redirect (maks. 5 hop); seluruh API key disimpan dalam SHA-256 hash; seluruh rahasia (*secrets*) disimpan di environment variables (tidak di kode/repo); CORS dibatasi ke origin frontend resmi; *object-level authorization* ketat pada `/v1/analyses/{id}`. |
| **NFR-04** | **Integritas Transaksi & Konkurensi** | Pengurangan kredit (`reserve/commit/release`) dan persetujuan pesanan QRIS bersifat **atomik (ACID)** dengan row-level locking (`FOR UPDATE`); 0 *race condition* pada uji konkurensi paralel. |
| **NFR-05** | **Privasi & Hak Cipta** | Mematuhi prinsip UU PDP No. 27/2022; tidak memublikasikan teks berita penuh secara terbuka; cache teks mentah otomatis kedaluwarsa (TTL 24 jam–7 hari); tidak mengakali paywall atau CAPTCHA portal berita. |
| **NFR-06** | **Ketersediaan & Penanganan *Cold Start*** | Transparan atas sifat hosting gratis (HF Spaces tidur saat idle, *cold start* 30–60 dtk); frontend melakukan *health check* awal dan menampilkan indikator pemanasan server yang jelas; target *error rate* 5xx pada kondisi *warm* **< 1%**. |
| **NFR-07** | **Modularitas & Kemudahan Upgrade** | Mematuhi seluruh **7 Fondasi Arsitektur Modular** (Bagian 8.2) dengan kode teruji otomatis (`pytest-cov` ≥ 75%) dan CI berjalan pada setiap *push/pull request*. |
| **NFR-08** | **Usabilitas & Aksesibilitas** | Antarmuka Web responsif (lebar layar 360px hingga 1440px+), berbahasa Indonesia yang jelas, memenuhi target kontras warna WCAG 2.1 AA (≥ 4,5:1), serta tidak hanya bergantung pada warna untuk indikator sentimen (wajib label teks/ikon). |

---

## 6. Success Metrics

### 6.1 North Star Metric

> **Jumlah Analisis Berita Valid yang Selesai Akurat & Terjelaskan (*Completed Actionable Analyses*)** — jumlah total permintaan analisis (URL maupun teks manual via Web & API) yang berhasil menghasilkan 8 konten inti K1–K8 tanpa error sistem, tanpa kegagalan kredit, dan memenuhi standar akurasi model teruji.

### 6.2 Objectives and Key Results (OKRs)

| Objective | Key Results (Target Rilis v1.0 — Akhir Hari ke-21) |
|---|---|
| **O1: Menghadirkan Model SVM Berita Indonesia yang Andal & Terkalibrasi** | • **KR1.1**: **F1-macro ≥ 0,72** pada test set berita murni manusia (500–600 kalimat) dengan 95% bootstrap CI.<br>• **KR1.2**: Kesepakatan antar-anotator dataset berita mencapai **Cohen's Kappa ≥ 0,61** (*substantial*).<br>• **KR1.3**: Metode agregasi Net Tone (AG-3) mengungguli *majority vote* (AG-1) pada set evaluasi artikel (100–200 artikel), dan ECE menurun pasca kalibrasi (`ECE ≤ 0,10`). |
| **O2: Mencapai Keandalan, Kecepatan & Keamanan Produksi pada Hosting Rp0** | • **KR2.1**: Latensi `POST /v1/analyses` (*warm*, 20–30 kalimat) mencapai **p95 < 3 detik** (inferensi SVM `< 100 ms`).<br>• **KR2.2**: **100%** test case validasi URL 8 lapis, anti-SSRF, dan anti-*race condition* kredit lulus otomatis.<br>• **KR2.3**: Code coverage unit & integration test (`pytest-cov`) **≥ 75%** dan Postman/Newman API contract test **100% pass**. |
| **O3: Memvalidasi Nilai Produk & Alur Bisnis pada Pengguna Nyata** | • **KR3.1**: Skor kepuasan UAT menggunakan *System Usability Scale* (**SUS**) mencapai **≥ 70** (kategori *Good*).<br>• **KR3.2**: Minimal **15 pengguna uji coba Web** dan **≥ 1 calon mitra B2B** (atau skenario UAT representatif bila mitra masih dalam proses) menyelesaikan skenario analisis, riwayat, dan simulasi/uji nyata top-up QRIS → approval admin tanpa *blocker*. |
| **O4: Memenuhi Seluruh Gerbang Teknis & Artefak 6 Mata Kuliah Tepat Waktu** | • **KR4.1**: Seluruh **7 checklist Gerbang Upgrade** hijau pada akhir **Hari ke-14**.<br>• **KR4.2**: **100%** artefak wajib 6 mata kuliah (OpenAPI, Postman, Panduan Anotasi + Datasheet, Notebook E1–E5 + Model Card, Laporan Kompleksitas, Test Plan + UAT) selesai sebelum **Hari ke-21**. |

### 6.3 Matriks HEART Framework (Produk Web & API)

| Dimensi | Metrik Spesifik | Target Awal | Cara Pengukuran |
|---|---|---|---|
| **Happiness** | Skor *System Usability Scale* (SUS) & kejelasan *explainability* | **SUS ≥ 70**; ≥ 80% responden menilai kata pemicu & kalimat bukti membantu | Kuesioner UAT pasca uji coba pengguna & mitra |
| **Engagement** | Kedalaman interaksi pada halaman hasil & riwayat | Rata-rata **≥ 2 analisis** per akun aktif; **≥ 40%** membuka kembali halaman Riwayat Analisis atau tab Bigram/Trigram | Query tabel `analyses` & analitik interaksi frontend |
| **Adoption** | Jumlah akun terverifikasi & aktivasi Partner API | **≥ 15 akun Web** terverifikasi + **≥ 1 organisasi Partner API** aktif selama periode evaluasi | Tabel `users`, `organizations`, dan `api_keys` |
| **Retention / Reuse** | Pemanfaatan ulang riwayat & konversi alur pembayaran uji | **100%** skenario uji *3 kredit gratis → habis → pesan QRIS → WA → approve admin → kredit masuk* sukses tanpa error | Log `orders`, `credit_transactions`, `audit_logs` |
| **Task Success** | Tingkat keberhasilan analisis URL valid + *fallback* teks | **≥ 90%** URL artikel valid (non-paywall) berhasil diekstrak & dianalisis; **100%** kegagalan scraping menyediakan jalur *fallback* teks manual tanpa potong kredit | Tabel `usage_logs` & laporan pengujian integrasi |

> [!NOTE]
> Angka target KPI di atas (seperti F1-macro ≥ 0,72 dan p95 < 3 detik) ditetapkan sebagai *benchmark* realistis awal untuk arsitektur Linear SVM pada domain berita Indonesia, dan dapat dikalibrasi secara transparan bersama dosen pengampu setelah hasil eksperimen baseline E1–E5 tersedia.

---

## 7. Scope

### 7.1 In-Scope (Rilis v1.0 / Tahap 0 — SVM-Only Selesai 100%)

| Kategori | Kode | Fitur / Kapabilitas | Referensi User Story |
|---|---|---|---|
| **Konten Inti Analisis (Berbasis 1 Model SVM)** | **K1** | Label sentimen artikel (Positif/Netral/Negatif) + skor keyakinan terkalibrasi + skor *net tone* & intensitas (v2 §8.3) + lencana **"Keyakinan Rendah"** + lencana **"Campuran"** | `US-03` |
| | **K2** | Distribusi sentimen kalimat (jumlah & persentase Positif/Netral/Negatif; donut/stacked bar chart) | `US-04` |
| | **K3** | Alur sentimen (*Sentiment Flow* — line chart skor kontinu per kalimat dengan garis nol) | `US-04` |
| | **K4** | Cuplikan highlight kalimat berwarna privat (hijau/merah/abu + ikon/label aksesibel + filter kelas + tautan sumber) dengan TTL cache teks penuh 24 jam–7 hari | `US-07` |
| | **K5** | *Explainability*: kata/frasa pemicu sentimen berbasis kontribusi koefisien Linear SVM (`x_j * W_{c,j}`) di tingkat artikel & per kalimat | `US-05` |
| | **K6** | Top 2–3 kalimat paling mewakili sentimen Positif & Negatif berbasis jarak *hyperplane* (`decision_function`) | `US-05` |
| | **K7** | Wordcloud, Top 15 kata, Bigram & Trigram per kelas kalimat (Positif vs Negatif) dengan `Counter` + min-heap, stopword domain berita, tampilan bentuk kata asli, dan **ambang wajib ≥ 3 kalimat per kelas** | `US-06` |
| | **K8** | Rasio subjektivitas / muatan sentimen (`sentiment_density`) & statistik teks (kata, kalimat, estimasi waktu baca) | `US-07` |
| **Platform & Pendukung Wajib** | **P1** | Scraping artikel generik (`trafilatura`) + pembersihan boilerplate + *fallback* input teks manual (judul + isi) | `US-01`, `US-02` |
| | **P2** | Validasi URL 8 lapis + perlindungan anti-SSRF (termasuk setiap redirect) + deteksi Bahasa Indonesia + 17 kode error RFC 7807 | `US-01` |
| | **P3** | Autentikasi Supabase Auth (Google OAuth / email terverifikasi) + 3 kredit gratis sekali seumur akun + kredit atomik (*reserve → commit/release*) + cache 24 jam akun sama | `US-08`, `US-09` |
| | **P4** | Pembayaran manual paket kredit sekali beli via QRIS statis UMI (kode unik pengurang 1–99, batas 24 jam) + tombol `wa.me` otomatis + unggah bukti opsional + persetujuan admin berdasarkan mutasi (tanpa bonus kredit sementara) + ledger `credit_transactions` + `audit_logs` + adapter `PaymentProvider` | `US-11`, `US-12`, `US-13` |
| | **P5** | Partner API `/v1` (`health`, `analyses`, `analyses/text`, `analyses` list, `analyses/{id}`, `usage`), onboarding *by approval* admin, `X-API-Key` SHA-256 (`sk_test_`/`sk_live_`), kuota & rate limit berbasis Postgres, Swagger UI/ReDoc | `US-14`, `US-15`, `US-16` |
| | **P6** | Halaman Beranda + Harga (disesuaikan Tahap 0), Syarat & Ketentuan (akademik tanpa SLA), Kebijakan Privasi (UU PDP), dan Kebijakan Refund | `US-17` |
| | **P7** | Artefak wajib 6 mata kuliah: `openapi.yaml`, Postman Collection + contoh klien, Panduan Anotasi & Datasheet, Notebook Eksperimen SVM E1–E5 + Model Card, Laporan Kompleksitas & Benchmark, Test Plan + `pytest` + Newman + CheckList + CI GitHub Actions | `US-18` |
| **Fitur Tambahan Disepakati untuk Tahap 0** | **P8** | **Halaman Riwayat Analisis per akun** (`GET /v1/analyses` terpaginasi + filter/pencarian + buka ulang detail tanpa memotong kredit) | `US-10` |

### 7.2 Out-of-Scope — Peta Jalan Upgrade Bertahap (Pasca Gerbang Hari ke-14)

Fitur-fitur berikut **secara eksplisit berada di luar lingkup Tahap 0 (v1.0)** agar rilis inti selesai tepat waktu, namun seluruh fondasi arsitekturnya telah disiapkan sejak Hari ke-1:

| Tahap Upgrade | Kelompok Fitur | Rincian Fitur (Dari Dokumen v1–v3) |
|---|---|---|
| **Upgrade 1** *(Tetap SVM, Rp0 — Kandidat Hari 15–18 jika Gerbang H14 Hijau)* | **Konten Tambahan** | Perbandingan Judul vs Isi (indikasi *clickbait*), perbandingan *framing* multi-URL (2–3 portal), klasifikasi kategori/topik berita (model SVM ke-2), ringkasan ekstraktif TextRank, ekstraksi kata kunci YAKE, sentimen entitas & aspek versi klasik (kamus + regex + `OneVsRestClassifier`), deteksi emosi 5 kelas (opsional), dan Dashboard Global / Tren (*log-odds*). |
| | **UX & Keandalan Ekstraksi** | Parser khusus 5–10 portal besar (Tier A + *fixture* HTML & *smoke test* RSS mingguan), pratinjau ekstraksi di zona ragu, proses asinkron + progres (`202 Accepted` + polling `jobs`), demo tanpa login (2–3 artikel ter-cache), tombol umpan balik *"Hasil kurang tepat?"*, peringatan jenis konten (opini/advertorial/hiburan), status verifikasi Dewan Pers, ekspor laporan PDF (sisi browser), dan tautan berbagi hasil (*shareable link* cuplikan). |
| | **Layanan B2B & QA Lanjutan** | Dashboard Mitra tanpa coding (unggah CSV/daftar URL, rekap periode, entitas pantauan, ekspor CSV/Excel), Batch API (maks. 20 URL) + Webhook bertanda tangan HMAC-SHA256, Developer Portal lengkap (Scalar/ReDoc + *quick start* + PHP/JS/Python), SDK Python tipis, integrasi Google Sheets (`=SENTIMEN(A2)`), dashboard monitoring model & status page, monitoring isu RSS mini (GitHub Actions cron harian), serta load test (Locust/k6) & E2E Playwright. |
| **Upgrade 2** *(Otomatisasi & Skala)* | **Monetisasi & Infrastruktur** | Pembayaran otomatis **Midtrans** via `MidtransProvider` + webhook verifikasi SHA-512 + rekonsiliasi harian, migrasi cache & rate limit ke Upstash Redis gratis, migrasi backend ke VM gratis mahasiswa (Azure for Students) + domain `.my.id` untuk menghilangkan *cold start*. |
| **Upgrade 3** *(Naik Kelas Deep Learning)* | **Model Kontekstual & F3 Penuh** | Fine-tuning **IndoBERT-base / IndoBERT-lite** (ekspor ONNX INT8 via Kaggle GPU gratis menggunakan **dataset kalimat teks mentah dari Tahap 0**) dibungkus `IndoBertPredictor`, NER IndoBERT + sentimen entitas *sentence-pair* + klasifikasi aspek multi-label (taksonomi A0–A10). Model SVM Tahap 0 tetap aktif sebagai *fallback*, tier API Sandbox/Basic, dan baseline ilmiah. |

### 7.3 Explicit Won't Have (Di Luar Lingkup Proyek Ini — W1–W10)

| Kode | Item yang Tidak Dikerjakan | Alasan |
|---|---|---|
| **W1** | Ekstraksi frasa aspek bebas (ASTE / L3) | Biaya anotasi span & triplet terlalu tinggi untuk durasi proyek. |
| **W2** | *Crawling* massal otomatis ke seluruh portal berita Indonesia | Risiko hukum (hak cipta, ToS), etika beban server portal, dan pemeliharaan ribuan HTML. |
| **W3** | Monitoring isu real-time 24/7 lintas ratusan portal | Membutuhkan infrastruktur worker dan penyimpanan berbayar. |
| **W4** | Pipeline MLOps *retraining* otomatis penuh | Kompleksitas tinggi & membutuhkan GPU terjadwal. |
| **W5** | Ekstensi browser (Chrome/Edge) | Di luar kanal Web & REST API inti (*future work*). |
| **W6** | Aplikasi mobile *native* (Android/iOS) | Web responsif sudah memadai untuk akses seluler. |
| **W7** | Dukungan multi-bahasa (Inggris, bahasa daerah) | Fokus penuh pada kualitas berita berbahasa Indonesia. |
| **W8** | Pembayaran kartu kredit / langganan *auto-debit* | Membutuhkan verifikasi ketat dan pengelolaan *chargeback*. |
| **W9** | Bot otomatisasi WhatsApp tidak resmi | Melanggar ToS WhatsApp dan berisiko pemblokiran nomor admin. |
| **W10** | Arsip publik teks berita lengkap permanen | Melanggar etika/hak cipta media dan cepat menghabiskan batas DB 500 MB. |

---

## 8. Technical Considerations

### 8.1 Arsitektur Sistem & Hosting Rp0 (Terkunci)

```mermaid
flowchart LR
    U["Pengguna Web B2C"] --> FE["Frontend Next.js (Cloudflare Pages)"]
    P["Mitra API B2B"] -->|"X-API-Key"| API
    FE -->|"JWT Supabase"| API["Backend FastAPI + scikit-learn SVM (Hugging Face Spaces Docker)"]
    FE --> AUTH["Supabase Auth (Google OAuth / Email)"]
    API --> DB[("Supabase PostgreSQL 500 MB (Data, JSONB, Cache, Rate Limit, Jobs)")]
    API --> ST["Supabase Storage (QRIS & Bukti Bayar Privat)"]
    API --> NEWS["Portal Berita Online (Anti-SSRF + trafilatura)"]
    GH["GitHub + GitHub Actions"] -->|"pytest + Newman CI"| API
    GH --> FE
```

| Lapisan | Teknologi & Platform Terkunci | Biaya | Catatan Operasional & Kontingensi |
|---|---|---|---|
| **Frontend Web** | **Next.js** (React, TypeScript, Tailwind CSS, Recharts/ECharts, `wordcloud2.js`/`react-wordcloud`) di **Cloudflare Pages** | Rp0 | Paket gratis Cloudflare Pages mengizinkan penggunaan komersial (hindari Vercel Hobby). |
| **Backend + ML** | **FastAPI** (Python 3.11+, Pydantic v2, SQLAlchemy 2, Alembic, `scikit-learn`, `trafilatura`, `Sastrawi`, `lingua-py`) via Docker di **Hugging Face Spaces (CPU Basic: 2 vCPU, 16 GB RAM)** | Rp0 | Uji buat Docker Space wajib dilakukan pada **Hari ke-1**. Jika dibatasi akun gratis, aktifkan **Plan B**: Render / Koyeb gratis (512 MB RAM — muat untuk SVM < 200 MB) atau Azure for Students VM. |
| **Database, Auth & Storage** | **Supabase** (PostgreSQL 500 MB, Supabase Auth, Supabase Storage) | Rp0 | Rate limit, cache URL (TTL 24 jam), cache teks (TTL ≤ 7 hari), dan tabel `jobs` disimpan di Postgres (tanpa Redis). Waspadai kebijakan *auto-pause* 7 hari inaktif. |
| **Training & Eksperimen** | CPU Laptop Lokal / Kaggle CPU | Rp0 | Training + GridSearchCV Linear SVM selesai dalam detik–menit tanpa antrean GPU. |
| **CI/CD & QA** | GitHub + GitHub Actions (`pytest`, `pytest-cov`, Newman CLI) | Rp0 | Berjalan otomatis di setiap *push* dan *pull request*. |

### 8.2 Tujuh Fondasi Arsitektur Modular (Wajib Sejak Hari ke-1)

Untuk menjamin transisi mulus ke Upgrade 1–3 tanpa bongkar ulang (*zero-rewrite*):

1. **Abstraksi `SentimentPredictor`**: Interface `predict_sentences(sentences: list[str]) -> list[SentencePrediction]` di paket `ml/`. Tahap 0 mengimplementasikan `SvmSentimentPredictor`; Upgrade 3 cukup menambah `IndoBertPredictor` (ONNX) dan mengubah env `MODEL_BACKEND`.
2. **Pemisahan Paket Domain**: Backend disusun modular (`api/`, `scraper/`, `nlp/`, `ml/`, `analysis/`, `billing/`, `db/`). Tidak ada logika ML atau SQL langsung di dalam router FastAPI.
3. **Penyimpanan `JSONB` Berversi**: Kolom `analyses.result` bertipe `JSONB` disertai `schema_version` (`"1.0"`) dan `model_version` (`"svm-linear-tfidf-v1.0"`). Fitur baru tinggal menambah kunci root JSON tanpa migrasi struktural besar.
4. **Kontrak API `/v1` Aditif Saja**: Field yang sudah dirilis pada `/v1` tidak boleh dihapus atau diubah tipe datanya; fitur Upgrade hanya menambahkan field baru di tingkat root atau sub-objek.
5. **Adapter `PaymentProvider`**: Abstraksi `create_order()`, `get_payment_instructions()`, dan `confirm()` dengan tabel `orders` yang sudah memiliki kolom `provider`, `provider_reference`, dan `expires_at`.

```mermaid
classDiagram
    class PaymentProvider {
        <<interface>>
        +create_order(user, plan) Order
        +get_payment_instructions(order) Instructions
        +confirm(order, actor, note) Result
    }
    class ManualQrisProvider {
        +create_order(user, plan) Order
        +get_payment_instructions(order) Instructions
        +confirm(order, actor, note) Result
    }
    class MidtransProvider {
        +create_order(user, plan) Order
        +get_payment_instructions(order) Instructions
        +confirm(order, actor, note) Result
    }
    PaymentProvider <|.. ManualQrisProvider
    PaymentProvider <|.. MidtransProvider
```

6. **Skema Siap B2B & Asinkron**: Tabel `organizations`, `org_members`, dan `jobs`, serta kolom `scopes` dan `environment` (`test`/`live`) pada `api_keys` sudah dibuat sejak Tahap 0.
7. ***Feature Flags* & Automated Testing + CI**: Pengaturan fitur lanjutan via variabel `.env` (misal `ENABLE_ENTITIES=false`, `ENABLE_BATCH=false`, `ENABLE_TITLE_VS_BODY=false`) dan eksekusi otomatis `pytest` + Newman di GitHub Actions untuk mencegah regresi.

### 8.3 Pipeline NLP 3 Jalur, Model Linear SVM & Rumus Resmi

```mermaid
flowchart TD
    A["HTML URL atau Teks Manual"] --> B["Ekstraksi trafilatura + Hapus Boilerplate"]
    B --> C["clean_sentences(): Segmentasi Kalimat Bahasa Indonesia"]
    C --> D["Jalur 1: preprocess_for_svm()"]
    C --> E["Jalur 2: preprocess_for_viz()"]
    C --> F["Jalur 3: Teks Kalimat Mentah (Hanya untuk Dataset/Upgrade IndoBERT)"]
    D --> D1["Case folding, hapus URL/angka/tanda baca, normalisasi baku"]
    D1 --> D2["Stopword removal (PERTAHANKAN negasi + uji negation tagging di E3)"]
    D2 --> D3["Stemming Sastrawi dengan lru_cache"]
    D3 --> G["FeatureUnion: Word TF-IDF (1-2) + Char TF-IDF (3-5) + Opsional InSet"]
    G --> H["LinearSVC (class_weight=balanced) + CalibratedClassifierCV (sigmoid, cv=5)"]
    E --> E1["Case folding, hapus stopword + stopword domain berita (pertahankan negasi)"]
    E1 --> E2["Kelompokkan via stem, tampilkan bentuk kata asli tersering"]
    H --> I["Agregasi Net Tone v2 §8.3 + Explainability Koefisien + Top Kalimat"]
    E2 --> J["Counter + Min-Heap (K7, ambang >= 3 kalimat per kelas)"]
    I --> K["8 Konten Analisis Inti (K1-K8) -> JSONB & Web UI"]
    J --> K
```

**Konfigurasi & Rumus Inti yang Dikunci di Tahap 0:**

1. **Fitur & Classifier**: `FeatureUnion` menggabungkan `word_tfidf` (`ngram_range=(1, 2)`, `min_df=2`, `max_df=0.95`, `sublinear_tf=True`, `max_features=30000`) dan `char_tfidf` (`analyzer="char_wb"`, `ngram_range=(3, 5)`, `min_df=5`, `sublinear_tf=True`, `max_features=30000`), ditambah fitur leksikon InSet secara opsional berdasarkan hasil eksperimen E2. Classifier: `LinearSVC(class_weight="balanced")` dibungkus `CalibratedClassifierCV(method="sigmoid", cv=5)`.
2. **Skor Kalimat & *Sentiment Flow* (K3)**: Dari `predict_proba` diperoleh `[p_neg, p_neu, p_pos]`; skor polaritas kontinu per kalimat:

   $$
   s_i = p_i(\text{pos}) - p_i(\text{neg}) \in [-1, 1]
   $$

3. **Agregasi Artikel Resmi (K1 — Resolusi Konflik v4 §3.3 vs v2 §8.3)**:
   Tahap 0 secara resmi mengadopsi rumus **Net Tone Tertimbang + Bobot Muatan Sentimen (AG-3, v2 §8.3)** agar artikel berita yang didominasi kalimat faktual/netral tidak tenggelam menjadi label "Netral":

   $$
   o_i = 1 - p_i(\text{neu}), \qquad v_i = w_i \cdot o_i
   $$

   $$
   S = \frac{\sum_{i=1}^{s} v_i \cdot s_i}{\sum_{i=1}^{s} v_i}, \qquad I = \frac{\sum_{i=1}^{s} v_i}{\sum_{i=1}^{s} w_i}
   $$

   - Nilai awal bobot posisi: $w_{\text{judul}} = 2{,}0$, $w_{\text{lead}} = 1{,}5$ (2–3 kalimat pertama), $w_{\text{body}} = 1{,}0$; ambang intensitas awal $\iota = 0{,}15$; ambang polaritas awal $\tau = 0{,}20$ (seluruh hyperparameter ini dituning via *grid search* pada set validasi artikel).
   - Keputusan label: jika $I < \iota$ → **Netral**; jika $S \ge \tau$ → **Positif**; jika $S \le -\tau$ → **Negatif**; selain itu → **Netral**.
   - **Lencana "Campuran"**: aktif (`mixed = true`) jika porsi bobot kalimat positif $\ge 30\%$ dan porsi bobot kalimat negatif $\ge 30\%$.
   - **Lencana "Keyakinan Rendah"**: aktif (`low_confidence = true`) jika $|S|$ dekat batas ambang $\tau$ (misal $\lvert |S| - \tau \rvert < 0{,}05$) atau rata-rata probabilitas maksimum kalimat $< 0{,}60$.
   - *(Catatan eksperimen E5: varian agregator AG-1 s.d. AG-5 tetap dibandingkan secara empiris pada set evaluasi artikel.)*
4. **Explainability Kata/Frasa Pemicu (K5)**: Menggunakan rata-rata matriks bobot koefisien `LinearSVC` ($W$) pada bagian `word_tfidf` (agar fitur terbaca manusia):

   $$
   \text{contrib}(j, c) = x_j \cdot W_{c, j}
   $$
5. **Kalimat Paling Mewakili (K6)**: Mengambil 2–3 kalimat dengan rata-rata skor `decision_function` tertinggi (jarak terjauh dari *hyperplane*) untuk masing-masing kelas Positif dan Negatif.

### 8.4 Validasi URL 8 Lapis, Anti-SSRF & Katalog Error RFC 7807

**Delapan Lapis Pemeriksaan:**
1. **L1 – Sintaks**: Format URL valid, panjang ≤ 2.048 karakter, auto-prepend `https://`.
2. **L2 – Skema & Port**: Hanya `http`/`https`, port `80`/`443`, tanpa `user:pass@`.
3. **L3 – Normalisasi**: Host *lowercase* + IDNA, buang parameter pelacak (`utm_*`, `fbclid`, `gclid`, `_ga`, `ref`) & fragmen `#`, gunakan `<link rel="canonical">` bila ada.
4. **L4 – Daftar Blokir Domain**: Tolak media sosial (`facebook.com`, `instagram.com`, `x.com`, `twitter.com`, `tiktok.com`), video (`youtube.com`, `youtu.be`), dan marketplace (`shopee.co.id`, `tokopedia.com`).
5. **L5 – Anti-SSRF**: Resolusi DNS dan pastikan seluruh IP bersifat global/publik (tolak privat, loopback, link-local, multicast, reserved, unspecified); **wajib diulang pada setiap redirect (maks. 5 hop)** dengan `follow_redirects=False`.
6. **L6 – Respons HTTP**: Status 2xx, `Content-Type` HTML, ukuran ≤ 5 MB, connect timeout 5 detik, read timeout 10 detik.
7. **L7 – Deteksi Artikel**: Skoring sinyal (JSON-LD `NewsArticle` `+3`, `og:type=article` `+2`, tanggal terbit `+2`, teks ≥ 150 kata `+2`, kalimat ≥ 5 `+1`, pola slug/ID artikel `+1`; penalti kepadatan tautan > 0,5 `-3`, path `/video/`, `/foto/`, `/galeri/`, `/tag/`, `/indeks/`, `/live/` `-3`). Skor ≤ 2 ditolak (`NOT_AN_ARTICLE`).
8. **L8 – Kualitas Konten & Bahasa**: Teks ≥ 100 kata (untuk URL), terdeteksi Bahasa Indonesia (`lingua-py`/`fastText lid`), bukan *paywall*/anti-bot/JS-only.

**Katalog Error Standar RFC 7807 (`application/problem+json`):**

| Kode Error | HTTP | Pesan Ringkas untuk Pengguna | Potong Kredit? |
|---|---|---|---|
| `INVALID_URL_FORMAT` | 422 | Format URL tidak valid. Periksa kembali tautan yang Anda tempel. | Tidak |
| `UNSUPPORTED_SCHEME` | 422 | Hanya tautan http/https pada port standar yang didukung. | Tidak |
| `BLOCKED_DOMAIN` | 422 | Situs ini bukan portal berita (media sosial/marketplace/video). | Tidak |
| `PRIVATE_ADDRESS` | 422 | Alamat tujuan tidak diizinkan demi keamanan sistem. | Tidak |
| `DNS_FAILED` | 422 | Domain tidak ditemukan. | Tidak |
| `SOURCE_NOT_FOUND` | 422 | Halaman tidak ditemukan di portal sumber (404). | Tidak |
| `SOURCE_UNREACHABLE` | 502 | Portal sumber sedang tidak dapat dihubungi. Coba lagi atau tempel teks manual. | Tidak |
| `SOURCE_TIMEOUT` | 504 | Portal sumber terlalu lama merespons. Silakan coba lagi atau tempel teks manual. | Tidak |
| `SOURCE_BLOCKED` | 502 | Portal membatasi akses otomatis. Silakan gunakan tab Input Teks Manual. | Tidak |
| `NOT_HTML` | 422 | Tautan bukan halaman artikel web (misal PDF atau gambar). | Tidak |
| `NOT_AN_ARTICLE` | 422 | Halaman ini bukan artikel berita (misal beranda, indeks, video, atau galeri). | Tidak |
| `CONTENT_TOO_SHORT` | 422 | Isi artikel terlalu pendek untuk dianalisis secara akurat. | Tidak |
| `PAYWALLED` | 422 | Artikel berbayar/premium tidak dapat diambil otomatis. Gunakan Input Teks Manual. | Tidak |
| `NOT_INDONESIAN` | 422 | Saat ini Kabarindong hanya mendukung berita berbahasa Indonesia. | Tidak |
| `JS_REQUIRED` | 422 | Konten portal dimuat dengan JavaScript. Silakan gunakan Input Teks Manual. | Tidak |
| `INSUFFICIENT_CREDIT` | 402 | Kredit atau kuota analisis Anda habis. Silakan beli paket kredit. | Tidak |
| `RATE_LIMITED` | 429 | Terlalu banyak permintaan. Coba lagi sesuai waktu pada `Retry-After`. | Tidak |

### 8.5 Kontrak REST API `/v1` & Contoh Respons JSON

**Endpoint Publik & Partner API (`/v1`):**

| Method | Endpoint | Autentikasi | Deskripsi |
|---|---|---|---|
| `GET` | `/v1/health` | Publik | Status layanan, koneksi DB, `model_backend`, `model_version` |
| `POST` | `/v1/analyses` | JWT Web / `X-API-Key` | Analisis sentimen artikel berita dari URL |
| `POST` | `/v1/analyses/text` | JWT Web / `X-API-Key` | Analisis sentimen dari judul + teks berita manual |
| `GET` | `/v1/analyses` | JWT Web / `X-API-Key` | Daftar riwayat analisis milik akun/organisasi (paginasi, filter label, pencarian) |
| `GET` | `/v1/analyses/{id}` | JWT Web / `X-API-Key` | Detail lengkap hasil analisis (0 kredit) |
| `GET` | `/v1/usage` | JWT Web / `X-API-Key` | Saldo kredit (Web) atau sisa kuota & rate limit periode berjalan (API) |

**Endpoint Internal Web & Admin:**
- `/me` — profil akun, peran, dan saldo kredit terkini
- `/plans` — daftar paket kredit sekali beli & paket kuota API
- `/orders` (`POST`, `GET`), `/orders/{id}/confirm-payment` (`POST`) — pembuatan pesanan QRIS, unggah bukti, ubah status ke `MENUNGGU_VERIFIKASI`
- `/partner/applications` (`POST`, `GET`), `/partner/keys` (`POST`, `GET`, `DELETE /{key_id}`) — pengajuan mitra *by approval* & manajemen API key
- `/admin/orders` (`GET`, `POST /{id}/approve`, `POST /{id}/reject`) — verifikasi mutasi QRIS & log audit
- `/admin/partners` (`GET`, `POST /{org_id}/approve`, `POST /{org_id}/reject`) — persetujuan mitra API & penetapan kuota

**Contoh Respons `POST /v1/analyses` (Diselaraskan dengan Rumus v2 §8.3 & Kebijakan Cuplikan Privat):**

```json
{
  "id": "anl_01JSVM8X2K9M",
  "schema_version": "1.0",
  "model_version": "svm-linear-tfidf-v1.0",
  "cached": false,
  "article": {
    "url": "https://news.detik.com/berita/d-7654321/contoh",
    "portal": "detik.com",
    "title": "Harga Beras Naik, Pedagang Mengeluh",
    "published_at": "2026-12-08T08:15:00+07:00",
    "input_type": "url",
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
    "intensity": 0.56,
    "mixed": false,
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
      { "index": 18, "text_snippet": "Pemerintah menyiapkan operasi pasar murah di lima titik...", "margin": 1.12 }
    ],
    "negative": [
      { "index": 4, "text_snippet": "Lonjakan harga beras membuat omzet pedagang anjlok drastis...", "margin": 1.68 }
    ]
  },
  "sentences": [
    {
      "index": 0,
      "is_title": true,
      "text_snippet": "Harga Beras Naik, Pedagang Mengeluh.",
      "label": "negative",
      "confidence": 0.86,
      "score": -0.82,
      "top_terms": [{ "term": "naik", "contribution": 0.41 }]
    }
  ],
  "lexical": {
    "min_sentences_threshold": 3,
    "sufficient_sentences": { "positive": true, "negative": true },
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
  "created_at": "2026-12-09T09:00:00+07:00"
}
```

### 8.6 Rancangan Basis Data (Supabase PostgreSQL)

```mermaid
erDiagram
    USERS ||--o{ ANALYSES : membuat
    USERS ||--o{ CREDIT_TRANSACTIONS : memiliki
    USERS ||--o{ ORDERS : membuat
    USERS ||--o{ ORG_MEMBERS : tergabung
    USERS ||--o{ AUDIT_LOGS : melakukan
    ORGANIZATIONS ||--o{ ORG_MEMBERS : memiliki
    ORGANIZATIONS ||--o{ API_KEYS : menerbitkan
    ORGANIZATIONS ||--o{ ORDERS : memesan
    ORGANIZATIONS }o--o| PLANS : memakai
    ORDERS }o--|| PLANS : merujuk
    API_KEYS ||--o{ ANALYSES : membuat
    API_KEYS ||--o{ USAGE_LOGS : mencatat
    USERS ||--o{ JOBS : memicu

    USERS {
        uuid id PK
        string email
        string name
        string auth_provider
        string role
        int credit_balance
        int credit_reserved
        datetime created_at
    }
    ORGANIZATIONS {
        uuid id PK
        string name
        string org_type
        string status
        uuid plan_id FK
        int api_quota_total
        int api_quota_used
        datetime quota_expires_at
        datetime created_at
    }
    ORG_MEMBERS {
        uuid user_id FK
        uuid org_id FK
        string role
    }
    PLANS {
        uuid id PK
        string code
        string name
        string channel
        int price_idr
        int credits_or_quota
        int rate_limit_per_min
        boolean is_active
    }
    API_KEYS {
        uuid id PK
        uuid org_id FK
        string environment
        string key_prefix
        string key_hash
        string scopes
        datetime revoked_at
        datetime last_used_at
    }
    ORDERS {
        uuid id PK
        string order_code
        uuid user_id FK
        uuid org_id FK
        uuid plan_id FK
        string provider
        string provider_reference
        int base_amount
        int unique_code
        int payable_amount
        string status
        string proof_storage_path
        datetime expires_at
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
    AUDIT_LOGS {
        uuid id PK
        uuid actor_id FK
        string action
        string target_type
        uuid target_id
        string note
        datetime created_at
    }
    ANALYSES {
        uuid id PK
        uuid user_id FK
        uuid org_id FK
        uuid api_key_id FK
        string input_type
        string canonical_url
        string url_hash
        string portal
        string title
        string label
        float confidence
        float net_tone
        float intensity
        boolean is_mixed
        boolean low_confidence
        jsonb result
        string schema_version
        string model_version
        datetime created_at
    }
    ANALYSIS_CACHE {
        string url_hash PK
        jsonb result_snapshot
        string model_version
        datetime expires_at
    }
    JOBS {
        uuid id PK
        uuid user_id FK
        string status
        string payload_ref
        uuid analysis_id FK
        datetime created_at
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

**Kebijakan Retensi & Kapasitas Database (500 MB Supabase):**
- Tabel `analysis_cache` memiliki kolom `expires_at` (TTL **24 jam** untuk cache analisis; cache teks penuh sementara jika disimpan dibersihkan otomatis dalam **24 jam hingga maksimal 7 hari**).
- Tabel `analyses.result` menyimpan struktur JSONB ringkas berisi hasil analisis & **cuplikan kalimat terbatas (*snippet*)** khusus untuk tampilan privat pemilik akun/riwayat, sehingga pemakaian ruang per artikel kecil (±15–30 KB) dan aman terhadap batas 500 MB maupun hak cipta.
- Rate limit berbasis Postgres disimpan pada tabel ringkas `rate_limit_buckets` dengan pembersihan periodik entri kedaluwarsa.

### 8.7 Strategi Dataset, Anotasi & Lisensi (Siap SVM Sekarang, Siap IndoBERT Nanti)

| Komponen Dataset | Target Jumlah | Sumber & Prosedur | Fungsi |
|---|---|---|---|
| **Data publik dasar** | ±12.000 kalimat | SmSA (IndoNLU) + NusaX-ID | Fondasi kosakata sentimen umum Indonesia |
| **Dataset berita latih + validasi** | **2.000–3.000 kalimat** (lintas kategori & portal) | Korpus `id_newspapers_2018` / `indonesian_news_datasets` + RSS terbaru → deduplikasi MinHash LSH → *pre-labeling* otomatis → **verifikasi manusia** (Label Studio / Google Sheets) | Mengatasi *domain mismatch* berita formal |
| **Test set berita (murni manusia)** | **500–600 kalimat** | Dianotasi **2 orang independen tanpa melihat pre-label**, hitung **Cohen's Kappa (target ≥ 0,61)**, adjudikasi oleh anotator ke-3 | Evaluasi resmi performa nyata di berita (**dilarang masuk train**) |
| **Set evaluasi tingkat artikel** | **100–200 artikel** (50% dev, 50% test) | Pelabelan polaritas peristiwa utama tingkat artikel oleh 2 anotator | Tuning hyperparameter agregator ($w_{\text{judul}}, w_{\text{lead}}, \tau, \iota$) & perbandingan AG-1..AG-5 |

**Aturan Emas Dataset:**
1. **Selalu simpan teks kalimat mentah asli** (belum di-stem dan belum dihapus stopword) beserta metadata (`article_id`, `url`, `portal`, `category`, `position`, `sentence_index`, `gold_label`, `annotator_agreement`, `guideline_version`) agar langsung siap untuk *fine-tuning* IndoBERT di Upgrade 3 tanpa anotasi ulang.
2. **Split `train/val/test` wajib berbasis `article_id`** setelah deduplikasi MinHash LSH guna mencegah kebocoran data (*data leakage*) dari berita sindikasi Antara.
3. Gunakan **`sample_weight` lebih tinggi** (misal `2,0–3,0`) untuk kalimat berita dibanding SmSA (`1,0`) saat melatih SVM (diuji pada Eksperimen E4).
4. Ikuti **Panduan Anotasi v1.0 Tugas 1 (aturan R1–R20, 40 contoh referensi, pohon keputusan)** pada [jawaban-analisis-lanjutan-pjbl.md](jawaban-analisis-lanjutan-pjbl.md#L1040-L1211).

### 8.8 Keamanan, Privasi & Kepatuhan

- **Anti-SSRF**: Wajib validasi IP publik pasca resolusi DNS pada request awal dan **setiap hop redirect** (maks. 5), batas ukuran respons 5 MB, timeout ketat, serta blokir skema non-HTTP(S).
- **Integritas Pembayaran & Kredit**: Harga hanya dibaca dari DB server; pengurangan kredit dan persetujuan pesanan memakai transaksi atomik + `SELECT ... FOR UPDATE`; tabel `credit_transactions` dan `audit_logs` bersifat *append-only*.
- **Kepatuhan QRIS BI**: Memakai QRIS Merchant Usaha Mikro (MDR 0% s.d. Rp500.000), kode unik **mengurangi** harga (tidak membebankan biaya tambahan ke pembeli), verifikasi wajib pada mutasi masuk (bukan hanya tangkapan layar).
- **Hak Cipta & UU PDP No. 27/2022**: Tidak memublikasikan teks berita lengkap secara terbuka; tampilkan cuplikan privat + tautan sumber asli; hapus otomatis cache teks penuh (TTL 24 jam–7 hari); simpan data akun minimal, API key di-hash SHA-256, dan rahasia hanya di *environment secrets*.

---

## 9. Design & UX Requirements

### 9.1 Prinsip Desain, Responsivitas & Aksesibilitas

- **Bahasa Antarmuka**: Bahasa Indonesia penuh yang lugas, bebas jargon ML mentah tanpa penjelasan (misal tambahkan *tooltip* singkat untuk istilah *Net Tone*, *Bigram/Trigram*, dan *Keyakinan Rendah*).
- **Aksesibilitas (Target WCAG 2.1 AA)**: Rasio kontras teks ≥ 4,5:1; navigasi keyboard untuk form dan tab utama; **jangan hanya mengandalkan warna** untuk status sentimen—selalu pasangkan warna dengan label teks dan ikon (Hijau + ikon `+` / *Positif*, Merah + ikon `-` / *Negatif*, Abu-abu + ikon `=` / *Netral*).
- **Responsif**: Mendukung layar *desktop* (1280px–1440px, tata letak multi-kolom untuk grafik) hingga *mobile* (360px+, tata letak 1 kolom bertumpuk tanpa *horizontal scroll* pada kartu utama).

### 9.2 Arsitektur Informasi (Daftar Halaman Web Tahap 0)

| Halaman | Akses | Fungsi Utama |
|---|---|---|
| **Beranda & Form Analisis** (`/`) | Publik (Submit butuh login) | Penjelasan singkat Kabarindong, tab **Analisis URL** & tab **Input Teks Manual**, info sisa kredit |
| **Hasil Analisis** (`/analyses/[id]`) | Pemilik akun | Menampilkan seluruh **8 konten analisis inti (K1–K8)** + tombol kembali ke Riwayat & tautan artikel sumber |
| **Riwayat Analisis** (`/history`) | Pengguna login | Daftar analisis milik akun (paginasi, filter label, cari judul/portal), buka ulang detail tanpa potong kredit |
| **Paket Kredit & Checkout QRIS** (`/pricing`, `/orders/[id]`) | Publik (`/pricing`), Login (`/orders`) | Pilihan paket kredit sekali beli, instruksi QRIS + nominal unik + countdown 24 jam + unggah bukti + tombol `wa.me` + status pesanan |
| **Partner API Portal** (`/developer`) | Pengguna login | Form pengajuan mitra *by approval*, status persetujuan, manajemen `X-API-Key` (buat sekali tampil, cabut), pemakaian kuota, tautan Swagger UI/ReDoc |
| **Dashboard Admin** (`/admin`) | Role `admin` | Antrean verifikasi QRIS (`MENUNGGU_VERIFIKASI`) + setujui/tolak, persetujuan pengajuan mitra API & kuota, riwayat `audit_logs` |
| **Halaman Legal** (`/terms`, `/privacy`, `/refund`) | Publik | Syarat & Ketentuan (termasuk keterangan proyek akademik tanpa SLA), Kebijakan Privasi (UU PDP), Kebijakan Refund |

### 9.3 Wireframe Halaman Hasil Analisis (Tahap 0)

```text
┌────────────────────────────────────────────────────────────────────────┐
│ [Kabarindong]  Analisis | Riwayat | Harga | Partner API | [Saldo: 2]   │
├────────────────────────────────────────────────────────────────────────┤
│ Judul: "Harga Beras Naik, Pedagang Mengeluh..." [Buka Artikel Asli ↗]  │
│ [K8] detik.com | 620 kata | 28 kalimat | 3 mnt baca | Muatan: 61%      │
├─────────────────────────┬──────────────────────────────────────────────┤
│ [K1] SENTIMEN ARTIKEL   │ [K2] Distribusi Kalimat   [K3] Alur Sentimen │
│ NEGATIF (78% yakin)     │  ● Negatif 50% (14)        /\   /\           │
│ Net Tone: -0.42         │  ● Netral  39% (11)       /  \_/  \___ (0.0) │
│ Intensitas: 56%         │  ● Positif 11% (3)                           │
│ [Keyakinan: Tinggi]     │                                              │
│ (Opsional: [Campuran])  │                                              │
├─────────────────────────┴──────────────────────────────────────────────┤
│ [K5] Kata/Frasa Pemicu Sentimen (Koefisien Linear SVM)                 │
│ [-] Negatif: "naik" (+0.44), "keluh" (+0.38), "tidak stabil" (+0.31)   │
│ [+] Positif: "operasi pasar" (+0.29), "stok aman" (+0.25)              │
├────────────────────────────────────────────────────────────────────────┤
│ [K6] Kalimat Paling Mewakili Sentimen                                  │
│ • [-] Paling Negatif: "Lonjakan harga beras membuat omzet anjlok..."   │
│ • [+] Paling Positif: "Pemerintah menyiapkan operasi pasar murah..."   │
├───────────────────────────────────┬────────────────────────────────────┤
│ [K7] Kelas Positif (3 kalimat)    │ [K7] Kelas Negatif (14 kalimat)    │
│ • Wordcloud Positif               │ • Wordcloud Negatif                │
│ • [Top 15 Kata | Bigram | Trigram]│ • [Top 15 Kata | Bigram | Trigram] │
│ (Jika < 3 kalimat: info ambang)   │                                    │
├───────────────────────────────────┴────────────────────────────────────┤
│ [K4] Cuplikan Kalimat Ber-Highlight (Privat) & Sorotan Kata Pemicu     │
│ Filter: [Semua (28)] [Positif (3)] [Netral (11)] [Negatif (14)]        │
└────────────────────────────────────────────────────────────────────────┘
```

### 9.4 Alur Pengguna Utama (*User Flows*)

**Alur 1 — Analisis URL/Teks, Penahanan Kredit & Fallback Error:**

```mermaid
flowchart TD
    A["Pengguna menempel URL di Web"] --> B["Validasi sintaks di browser"]
    B -->|"Tidak valid"| B1["Tampilkan pesan error instan tanpa request"]
    B -->|"Valid"| C["Kirim ke POST /v1/analyses (JWT)"]
    C --> D{"Cache 24 jam akun sama ada?"}
    D -->|"Ya"| R["Tampilkan hasil K1-K8 (0 kredit dipotong)"]
    D -->|"Tidak"| E["Tahan 1 kredit atomik (RESERVED)"]
    E -->|"Kredit habis"| E1["Tampilkan 402 + tombol ke Halaman Paket QRIS"]
    E -->|"Berhasil tahan"| F["Validasi 8 lapis + anti-SSRF + ekstrak trafilatura"]
    F -->|"Gagal / Terblokir / Bukan Artikel"| X["Lepas kredit (RELEASED) + error RFC 7807 + CTA Input Teks Manual"]
    F -->|"Lolos"| G["Pipeline NLP + Linear SVM + Agregasi Net Tone + K1-K8"]
    G -->|"Error internal"| X
    G -->|"Sukses"| H["Potong kredit (COMMITTED) + simpan JSONB + cache 24 jam"]
    H --> R
    R --> I["Tersedia kapan saja di Halaman Riwayat (0 kredit)"]
```

**Alur 2 — Siklus Status Pesanan Pembayaran Manual QRIS:**

```mermaid
stateDiagram-v2
    [*] --> MENUNGGU_PEMBAYARAN: Pengguna pilih paket (kode unik 1-99, batas 24 jam)
    MENUNGGU_PEMBAYARAN --> MENUNGGU_VERIFIKASI: Pengguna klik Sudah Bayar (+ bukti opsional & kirim WA)
    MENUNGGU_PEMBAYARAN --> KEDALUWARSA: Melewati 24 jam tanpa konfirmasi
    MENUNGGU_VERIFIKASI --> DISETUJUI: Admin cek mutasi QRIS lalu Setujui (tambah kredit atomik + audit log)
    MENUNGGU_VERIFIKASI --> DITOLAK: Dana tidak ditemukan di mutasi (+ alasan penolakan & audit log)
    DISETUJUI --> [*]
    DITOLAK --> [*]
    KEDALUWARSA --> [*]
```

### 9.5 Pola Interaksi & Penanganan *Edge Cases* UX

1. ***Cold Start* Hosting Gratis**: Saat halaman utama dibuka, frontend memanggil `GET /v1/health` di latar belakang. Jika backend HF Spaces sedang tidur (*cold start* 30–60 detik), tampilkan banner informatif *"Server analisis sedang dinyalakan, mohon tunggu sebentar..."* agar pengguna tidak mengira sistem rusak.
2. **Error Scraping Tidak Memutus Alur**: Setiap pesan error scraping menampilkan badge **"Kredit Anda tidak dipotong"** disertai tombol langsung menuju tab **Input Teks Manual**.
3. **Ambang Minimal Visualisasi K7**: Jika jumlah kalimat Positif atau Negatif `< 3`, tampilkan *empty state* yang menjelaskan alasannya secara jelas alih-alih menampilkan wordcloud kosong atau 1 kata yang menyesatkan.
4. **Kejelasan Pembayaran Manual QRIS**: Tampilkan pengingat tegas bahwa nominal harus ditransfer persis sampai digit terakhir (sudah dikurangi kode unik), tampilkan nama merchant resmi, dan cantumkan jam operasional verifikasi admin serta keterangan bahwa kredit baru masuk setelah mutasi diverifikasi.

---

## 10. Timeline, Milestones & Team Plan

### 10.1 Pembagian Peran Tim (7 Orang — 21 Hari)

Dengan tim **7 orang** selama **21 hari**, seluruh anggota berkolaborasi lintas jalur dan **seluruh 7 anggota ikut berpartisipasi pada putaran kalibrasi & anotasi data berita di Hari ke-3 s.d. ke-5** agar target dataset tercapai tepat waktu.

| No | Peran | Tanggung Jawab Utama | Mata Kuliah Dominan |
|---|---|---|---|
| **1** | **Product Lead, Anotasi & Kemitraan** | Manajemen backlog & Gerbang H14, koordinasi konfirmasi dosen, penyusunan Panduan Anotasi Tugas 1 + adjudikasi konflik anotasi, halaman legal (S&K/Privasi/Refund), pendekatan calon mitra & koordinasi UAT (LoI + SUS) | Semua MK (integrasi), NLP |
| **2** | **ML/NLP Engineer 1 (Data & Preprocessing)** | Pengumpulan korpus berita + deduplikasi MinHash LSH, *pre-labeling* otomatis, penghitungan Cohen's Kappa, implementasi modul `nlp/` (segmentasi kalimat Indonesia, `preprocess_for_svm`, `preprocess_for_viz`, deteksi bahasa), EDA & Datasheet | Pemrosesan Bahasa Alami |
| **3** | **ML/NLP Engineer 2 (Modeling, Evaluasi & Algoritma)** | Eksekusi eksperimen SVM E1–E5 + 3 baseline (InSet, MNB, LR) + McNemar test, kalibrasi `CalibratedClassifierCV`, tuning agregator Net Tone (AG-1..AG-5), modul `ml/svm_predictor.py` & `analysis/` (K1–K8), Model Card, serta laporan kompleksitas & benchmark empiris (200–5.000 kata) | Pengenalan Pola, Analisis Algoritma |
| **4** | **Backend Engineer 1 (Core API & Scraping)** | Desain & pemeliharaan `openapi.yaml` (API-first), implementasi FastAPI `/v1/analyses`, `/v1/analyses/text`, `/v1/analyses` (riwayat), `/v1/analyses/{id}`, `/v1/health`, validasi URL 8 lapis + anti-SSRF, ekstraksi `trafilatura`, serta katalog error RFC 7807 | Desain & Praktikum Penggunaan API |
| **5** | **Backend Engineer 2 (DB, Auth, Billing & B2B)** | Skema PostgreSQL Supabase & migrasi Alembic (7 fondasi arsitektur), integrasi Supabase Auth, mekanisme kredit atomik (*reserve/commit/release*), `ManualQrisProvider` + order/expiry/audit log, alur Partner API *by approval*, API key SHA-256, rate limit & kuota Postgres, `/v1/usage`, dan endpoint `/admin/*` | Desain & Praktikum Penggunaan API |
| **6** | **Frontend Engineer (Web B2C, Visualisasi & Admin UI)** | Implementasi Next.js + Tailwind (Cloudflare Pages): Beranda & Form URL/Teks, Halaman Hasil 8 Konten Inti (K1–K8) beserta chart/wordcloud interaktif, **Halaman Riwayat Analisis**, Checkout QRIS + tombol WA, Panel Partner API, Dashboard Admin minimal, Halaman Legal, dan *cold-start UX* | Praktikum Penggunaan API (konsumsi API) |
| **7** | **QA & DevOps Engineer** | Penyusunan Test Plan (ISO 29119-3), otomasi `pytest` (unit, integration, anti-SSRF, *race condition* kredit, CheckList behavioral test), Postman Collection + Newman + contoh klien, pipeline CI/CD GitHub Actions, deployment Docker HF Spaces & Cloudflare Pages, serta dokumentasi laporan pengujian & rekap UAT | Pengujian Perangkat Lunak |

### 10.2 Jadwal Kerja 21 Hari & Milestone

```mermaid
flowchart LR
    M1["Hari 1-2: Fondasi, Konfirmasi Dosen, OpenAPI, DB, Smoke-Test HF"] --> M2["Hari 3-5: Dataset Berita, Scraper 8 Lapis, Skeleton API & Auth"]
    M2 --> M3["Hari 6-9: Eksperimen SVM E1-E5, K1-K8, Riwayat, QRIS & Admin"]
    M3 --> M4["Hari 10-12: Deploy Rp0, Uji Lengkap & Artefak 6 MK"]
    M4 --> G{"Hari 13-14: Stabilisasi & GERBANG UPGRADE"}
    G -->|"Lulus 100%"| M5["Hari 15-18: Upgrade 1 Terpilih / Pendalaman Kualitas & Benchmark"]
    G -->|"Ada item belum hijau"| M5B["Hari 15-18: Tuntaskan Bug Kritis & Artefak 6 MK"]
    M5 --> M6["Hari 19-21: UAT Nyata (SUS), Laporan Akhir 6 MK, Video Demo"]
    M5B --> M6
```

| Fase | Hari | Aktivitas Utama (Paralel Lintas 7 Peran) | Luaran / Milestone |
|---|---|---|---|
| **Fase 0 — Fondasi & Kontrak** | **1–2** | Konfirmasi dosen (SVM-First + QRIS manual + Rp0); *smoke-test* Docker HF Spaces; kunci `openapi.yaml`, ERD 7 fondasi & repo + CI; finalisasi Panduan Anotasi Tugas 1; siapkan akun Supabase/Cloudflare/HF + QRIS UMI & WA admin; kirim proposal ke calon mitra UAT | `openapi.yaml`, ERD/Alembic, CI aktif, Panduan Anotasi, hasil *smoke-test* hosting |
| **Fase 1 — Dataset & Kerangka** | **3–5** | Kumpulkan korpus + deduplikasi MinHash → pre-labeling → putaran kalibrasi (Kappa ≥ 0,61) → verifikasi 2.000–3.000 kalimat latih/val + 500–600 test set murni manusia (simpan teks mentah!) + 100–200 artikel evaluasi; bangun validasi URL 8 lapis + anti-SSRF + `trafilatura` + input teks; bangun skeleton FastAPI (Supabase Auth, kredit atomik, API key, rate limit, QRIS + admin) & wireframe Next.js | Dataset berita v1 + laporan Kappa, scraper 8 lapis, API & DB skeleton berjalan lokal |
| **Fase 2 — Model SVM & Integrasi Penuh** | **6–9** | Jalankan eksperimen E1–E5 + 3 baseline + McNemar test + kalibrasi ECE + tuning agregator Net Tone v2 §8.3; ekspor `.joblib` terbaik ke `SvmSentimentPredictor`; selesaikan 8 konten inti (K1–K8), **Halaman Riwayat Analisis (P8)**, halaman QRIS + WA, Panel Partner API, Dashboard Admin, dan Halaman Legal | Model SVM terkalibrasi + notebook E1–E5, integrasi end-to-end Web & API lokal |
| **Fase 3 — Deploy Rp0 & Pengujian Lengkap** | **10–12** | Deploy backend Docker ke HF Spaces (atau Plan B) dan frontend Next.js ke Cloudflare Pages; jalankan unit test, integration test (`pytest-cov` ≥ 75%), Newman contract test, uji SSRF, uji *race condition* kredit, CheckList behavioral test, dan uji nyata alur 3 kredit → QRIS → approval admin; jalankan benchmark kompleksitas Big-O (200–5.000 kata) | **Tahap 0 live publik (Rp0), teruji, artefak minimum 6 MK siap** |
| **Fase 4 — Stabilisasi & Gerbang Upgrade** | **13–14** | Perbaikan bug temuan pengujian, uji coba internal 7 orang, evaluasi formal seluruh checklist **Gerbang Upgrade (10.3)**, dan keputusan tertulis tim untuk Hari 15–18 | **Tahap 0 selesai 100%** + Keputusan Gerbang Upgrade |
| **Fase 5 — Peningkatan Terkendali / Pendalaman** | **15–18** | Jika Gerbang H14 hijau 100%: pilih paket Upgrade 1 bernilai tertinggi bagi mitra & 6 MK (kandidat prioritas: Parser Tier A, Demo tanpa login, Judul vs Isi, atau Dashboard Mitra tanpa coding) dengan perlindungan *feature flags* & CI. Jika belum hijau: fokus penuh menutup celah Tahap 0 | Fitur Upgrade 1 terpilih (opsional) & sistem stabil siap UAT |
| **Fase 6 — UAT, Dokumentasi & Rilis Final** | **19–21** | Jalankan UAT nyata dengan ≥ 15 pengguna B2C & mitra (kuesioner SUS + wawancara), perbaikan minor, finalisasi seluruh dokumen 6 MK (PRD/SRS, OpenAPI + Postman, Datasheet + Model Card, Laporan Eksperimen, Laporan Kompleksitas, Test Summary & UAT Report), video demo, dan slide presentasi | **Rilis Final v1.0, Laporan 6 MK lengkap, Hasil UAT (SUS ≥ 70)** |

### 10.3 Checklist Gerbang Upgrade (Akhir Hari ke-14)

Tim **hanya boleh** mengambil fitur dari Upgrade 1 pada Hari 15–18 apabila **seluruh 7 syarat berikut 100% hijau**:

- [ ] Seluruh **8 konten sentimen inti (K1–K8)** tampil akurat di halaman hasil Web dan respons JSON `/v1/analyses` menggunakan rumus Net Tone v2 §8.3 (termasuk lencana *Campuran* & *Keyakinan Rendah* serta ambang ≥ 3 kalimat pada K7).
- [ ] **Halaman Riwayat Analisis (P8)** menampilkan daftar riwayat terpaginasi dan membuka ulang detail hasil tanpa memotong kredit, dengan isolasi akses antar-akun.
- [ ] Validasi URL 8 lapis + anti-SSRF + `trafilatura` + fallback input teks manual lulus 100% test case (dengan TTL cache teks penuh aktif).
- [ ] Alur 3 kredit gratis → habis → pesan QRIS (kode unik) → konfirmasi WA → admin setujui mutasi → kredit bertambah (tanpa bonus sementara) telah diuji nyata dengan **0 *race condition***.
- [ ] Partner API (*by approval*, `X-API-Key` SHA-256, rate limit, kuota, Swagger UI/ReDoc, Postman Collection) berjalan di URL publik.
- [ ] Eksperimen SVM (E1–E5) + 3 baseline pada test set berita & evaluasi agregasi artikel sudah menghasilkan angka lengkap, terkalibrasi, dan uji McNemar.
- [ ] Seluruh **7 fondasi arsitektur modular** terpasang (`SentimentPredictor`, paket terpisah, dataset teks mentah tersimpan, `JSONB` berversi, adapter `PaymentProvider`, tabel `organizations`/`jobs`, dan CI GitHub Actions hijau).

### 10.4 Pemetaan Artefak 6 Mata Kuliah & Matriks Eksperimen SVM

**Artefak Minimum 6 Mata Kuliah (Terpenuhi Penuh di Tahap 0):**

| Mata Kuliah | Artefak yang Dihasilkan |
|---|---|
| **Desain dan Penggunaan API** | `openapi.yaml` (OpenAPI 3), dokumen kebijakan versioning `/v1`, autentikasi API key, rate limiting, kuota, error RFC 7807, dan desain adapter `PaymentProvider` |
| **Praktikum Desain dan Penggunaan API** | Backend FastAPI publik, Swagger UI/ReDoc, **Postman Collection**, contoh klien (Python/JS), konsumsi Supabase Auth & Cloudflare Pages frontend |
| **Pemrosesan Bahasa Alami** | Ekstraksi & pembersihan boilerplate, segmentasi kalimat Indonesia, pipeline preprocessing 3 jalur (negasi dipertahankan), n-gram, TF-IDF, Panduan Anotasi Tugas 1, Dataset Berita + EDA + **Datasheet for Dataset** |
| **Pengenalan Pola** | Notebook **eksperimen E1–E5** + 3 baseline (InSet, Multinomial NB, Logistic Regression), evaluasi pada SmSA & test set berita (F1-macro + 95% bootstrap CI), confusion matrix, **McNemar's test**, kalibrasi ECE/Brier, *explainability* koefisien SVM, dan **Model Card** |
| **Analisis Algoritma** | Analisis kompleksitas Big-O + **benchmark empiris (200–5.000 kata)**: Linear SVM $O(\text{nnz})$ vs RBF SVM $O(n_{\text{sv}} \cdot d)$, Sastrawi tanpa vs dengan `lru_cache`, `Counter` + min-heap $O(V \log k)$ vs full sort $O(V \log V)$, agregator AG-1..AG-5 $O(s)$, token bucket $O(1)$, SHA-256 cache $O(1)$ |
| **Pengujian Perangkat Lunak** | **Test Plan & Test Summary Report** (ISO/IEC/IEEE 29119-3), unit & integration test (`pytest`, coverage ≥ 75%), contract test (Newman), uji keamanan anti-SSRF, *behavioral test* model (CheckList: MFT, Invariance, Directional), CI GitHub Actions, dan laporan UAT (SUS) |

**Matriks 5 Eksperimen Ilmiah SVM (Evaluasi di Test Set SmSA & Test Set Berita):**

| Kode | Fokus Eksperimen | Variasi yang Dibandingkan |
|---|---|---|
| **E1** | Kernel SVM | Linear SVM vs RBF SVM vs Polynomial SVM (F1-macro & latensi inferensi) |
| **E2** | Representasi Fitur | Word Unigram vs Word (1–2) vs Word (1–2) + Char (3–5) vs + Fitur Leksikon InSet |
| **E3** | Ablasi Preprocessing | Dengan vs tanpa stemming Sastrawi; stopword standar vs pertahankan negasi vs *negation tagging* |
| **E4** | Penanganan *Domain Mismatch* | Latih SmSA saja vs Berita saja vs Gabungan vs Gabungan + `sample_weight` berita (2,0–3,0) |
| **E5** | Kalibrasi & Agregasi Artikel | Tanpa kalibrasi vs Platt scaling (`sigmoid`) vs `isotonic` (ukur ECE & Brier); agregasi AG-1 (*majority vote*), AG-2 (*weighted avg prob*), **AG-3 (Net Tone v2 §8.3)**, AG-4 (judul saja), AG-5 (agregator LR) |

---

## 11. Risks & Mitigation

| No | Risiko | Kategori | Dampak | Probabilitas | Strategi Mitigasi & Kontingensi |
|---|---|---|---|---|---|
| **R1** | Dosen Pengenalan Pola / NLP mewajibkan Deep Learning (IndoBERT) alih-alih SVM-Only | Akademik | Tinggi | Sedang | Lakukan konfirmasi tertulis pada **Hari ke-1–2** dengan memaparkan kedalaman eksperimen E1–E5 + baseline + McNemar + 7 fondasi siap IndoBERT. **Kontingensi**: jika wajib, latih 1 model IndoBERT-lite/base di Kaggle GPU gratis dan pasang lewat `IndoBertPredictor` di minggu ke-2/3 tanpa bongkar backend. |
| **R2** | Mitra UAT eksternal belum siap hingga akhir minggu ke-2 | Bisnis / Akademik | Sedang | Sedang | Kirim proposal ringkas 2 halaman pada Hari ke-2 ke 3 kandidat paralel (Humas kampus, Prodi Ilmu Komunikasi, LPM/Diskominfo). Tawarkan akses gratis *design partner*. Jika mitra eksternal tertunda, jalankan UAT terstruktur bersama dosen/peneliti komunikasi & mahasiswa sambil mendokumentasikan progres kemitraan. |
| **R3** | Akun gratis Hugging Face Spaces membatasi Docker SDK atau sering mengalami *cold start* saat demo | Infrastruktur | Tinggi | Sedang | Lakukan *smoke-test* pembuatan Docker Space pada **Hari ke-1**. **Kontingensi**: karena RAM SVM < 200 MB, backend dapat berpindah instan ke **Render / Koyeb** gratis atau **Azure for Students** VM (tanpa *cold start*). Lakukan ping `/v1/health` sebelum sesi demo. |
| **R4** | Portal berita memblokir IP pusat data HF Spaces (403 / CAPTCHA) | Teknis | Tinggi | Tinggi | Jangan mengakali anti-bot; kembalikan `SOURCE_BLOCKED` tanpa memotong kredit dan arahkan langsung ke **Input Teks Manual**. Catat tingkat keberhasilan ekstraksi per portal sebagai bahan evaluasi laporan. |
| **R5** | Anotasi dataset berita lambat atau tidak konsisten (Kappa < 0,61) | Data / ML | Tinggi | Sedang | Mulai Hari ke-3 dengan seluruh 7 anggota tim, gunakan *pre-labeling* otomatis (bukan untuk test set), jalankan putaran kalibrasi 100 kalimat + rapat adjudikasi sebelum anotasi massal, dan batasi sesi anotasi maks. 60–90 menit. |
| **R6** | *Domain mismatch* lintas kategori berita (misal hiburan/opini akurasinya rendah) | ML | Sedang | Sedang | Terapkan sampling bertingkat lintas 7 kelompok kategori berita, gunakan `sample_weight` berita (E4), laporkan F1 per kategori secara jujur di Model Card, dan tampilkan lencana **"Keyakinan Rendah"** di UI. |
| **R7** | Serangan SSRF lewat URL internal atau redirect berantai | Keamanan | Tinggi | Rendah | Terapkan validasi L2 + L4 + L5 (resolusi DNS & cek IP global) pada setiap hop redirect (maks. 5), uji otomatis dengan suite unit & security test SSRF di CI. |
| **R8** | *Race condition* saldo kredit atau kecurangan bukti transfer QRIS palsu | Bisnis / Keamanan | Tinggi | Sedang | Gunakan SQL atomik `credit_balance`/`credit_reserved` dan `SELECT ... FOR UPDATE`; SOP ketat admin hanya menyetujui berdasar **mutasi masuk di aplikasi merchant** (bukan tangkapan layar) + kode unik anti-bentrok + `audit_logs`. |
| **R9** | Isu hak cipta berita atau kuota DB Supabase 500 MB penuh | Hukum / Infra | Sedang | Rendah | Simpan hanya cuplikan kalimat privat & hasil JSONB ringkas (bukan arsip publik teks penuh); jalankan penghapusan otomatis cache teks setelah TTL 24 jam–7 hari. |
| **R10** | Supabase gratis jeda otomatis (*auto-pause*) setelah 7 hari inaktif | Infrastruktur | Sedang | Rendah | Jaga aktivitas ringan selama masa evaluasi (CI/health check berkala) dan dokumentasikan prosedur *unpause* cepat dari dashboard Supabase. |
| **R11** | *Scope creep* karena tim berjumlah 7 orang tergoda menambah fitur Upgrade sebelum Tahap 0 stabil | Manajemen | Tinggi | Sedang | Tegakkan disiplin **Gerbang Upgrade Hari ke-14** dan wajibkan *feature flags* untuk seluruh pengembangan eksperimental. |

---

## 12. Dependencies & Assumptions

### 12.1 Dependencies (Ketergantungan Eksternal & Internal)

1. **Persetujuan Dosen Pengampu (Blocker Awal — Target Hari ke-2)**: Diperlukan konfirmasi dosen (khususnya Pengenalan Pola, NLP, dan Desain API) terkait penggunaan algoritma klasik Linear SVM tanpa kewajiban Deep Learning di Tahap 0, mekanisme pembayaran QRIS manual, serta standar format dokumentasi 6 MK.
2. **Kesediaan Mitra UAT (Target LoI Hari ke-7)**: Pelaksanaan UAT B2B nyata bergantung pada kesediaan minimal satu unit mitra (kandidat utama: Humas kampus, Prodi Ilmu Komunikasi, LPM, atau Diskominfo).
3. **Ketersediaan Layanan Cloud Rp0**: Bergantung pada kebijakan paket gratis aktif dari Cloudflare Pages, Hugging Face Spaces (Docker SDK), Supabase (Postgres/Auth/Storage), GitHub Actions, dan Kaggle CPU.
4. **Ketersediaan QRIS Usaha Mikro & Nomor WA Admin**: Membutuhkan pendaftaran 1 akun QRIS merchant usaha mikro atas nama anggota tim yang disepakati beserta nomor WhatsApp operasional admin.
5. **Ketersediaan & Lisensi Dataset Publik**: Bergantung pada akses publik dataset SmSA (IndoNLU), NusaX-ID, `id_newspapers_2018`, dan `indonesian_news_datasets` di Hugging Face beserta kepatuhan terhadap ketentuan lisensi masing-masing.

### 12.2 Assumptions (Asumsi Kerja Terbuka)

1. Seluruh **7 anggota tim** tersedia bekerja paralel sesuai alokasi peran selama 21 hari dan ikut serta dalam putaran kalibrasi/anotasi pada Hari ke-3 s.d. ke-5.
2. Seluruh anggota tim memiliki akses perangkat laptop lokal atau Kaggle CPU yang memadai untuk menjalankan eksperimen `scikit-learn` dan pengujian `pytest`.
3. Tim menyepakati jadwal piket bergiliran untuk memverifikasi pesanan QRIS manual selama jam operasional yang tercantum di halaman pembayaran.
4. Target KPI pada Bagian 6 (F1-macro ≥ 0,72, p95 < 3 dtk, SUS ≥ 70) diasumsikan realistis untuk Linear SVM pada berita Bahasa Indonesia dan akan ditinjau ulang bila ada masukan dari dosen atau temuan baseline eksperimen E1–E5.

---

## 13. Open Questions

Berikut daftar pertanyaan terbuka yang **belum diputuskan** dan wajib diselesaikan oleh tim/dosen sebelum atau pada fase awal implementasi (tanpa membuat asumsi sepihak):

| ID | Pertanyaan Terbuka | PIC | Target Selesai | Dampak Jika Belum Terjawab |
|---|---|---|---|---|
| **OQ-01** | Apakah dosen pengampu (khususnya Pengenalan Pola & NLP) menyetujui strategi **SVM-First** (tanpa IndoBERT di Tahap 0), pembayaran **QRIS manual**, dan hosting **Rp0**? | Product Lead + Seluruh Tim | Hari ke-2 | Menentukan apakah perlu mengaktifkan rencana kontingensi fine-tuning IndoBERT di minggu ke-2. |
| **OQ-02** | Siapa **mitra UAT konkret** yang berhasil digandeng (Humas kampus, Prodi Ilmu Komunikasi, LPM, atau Diskominfo) dan bagaimana skenario tugas UAT-nya? | Product Lead | Hari ke-7 | Memengaruhi desain skenario UAT dan prioritas fitur Upgrade 1 pada Hari 15–18. |
| **OQ-03** | Kapan **tanggal mulai (*kickoff*) dan tenggat kalender pasti** dari 21 hari PjBL, serta siapa nama 7 anggota tim untuk masing-masing peran di Bagian 10.1? | Product Lead | Hari ke-1 | Diperlukan untuk mengunci tanggal kalender milestone dan penugasan *issue* GitHub. |
| **OQ-04** | Berapa **daftar nominal harga dan jumlah kredit final** untuk paket kredit sekali beli (Web B2C) serta paket kuota Partner API (B2B) Tahap 0, dan siapa 1 anggota tim penanggung jawab rekening/QRIS UMI? | Product Lead + Backend Eng 2 | Hari ke-2 | Diperlukan untuk mengisi tabel `plans`, halaman Harga, dan kesepakatan tertulis pengelolaan dana tim. |
| **OQ-05** | Apakah **batas minimum kata input teks manual** tetap `200–10.000 kata` (v3 §5) sementara URL `≥ 100 kata` (v2 §4.5.1), atau disamakan menjadi `≥ 100 kata` untuk keduanya? | Backend Eng 1 + ML Eng 1 | Hari ke-2 | Memengaruhi aturan validasi Pydantic pada `POST /v1/analyses/text` dan pesan error `CONTENT_TOO_SHORT`. |
| **OQ-06** | Apakah fitur **Leksikon InSet** dan ***negation tagging*** akan diaktifkan pada model produksi final Tahap 0? | ML Eng 2 | Hari ke-8 | Diputuskan berbasis data hasil Eksperimen E2 & E3 (hanya diaktifkan jika menaikkan F1-macro validasi secara nyata). |
| **OQ-07** | Apakah akun gratis **Hugging Face Spaces** tim diizinkan membuat Docker Space tanpa kendala saat *smoke-test* Hari ke-1? | QA & DevOps Eng | Hari ke-1 | Jika dibatasi, langsung beralih ke Plan B (Render/Koyeb gratis atau Azure for Students VM). |
| **OQ-08** | Bagaimana status **lisensi komersial/akademik** setiap dataset publik (SmSA, NusaX, korpus HF) dan apakah layanan monetisasi QRIS hanya beroperasi selama masa proyek kuliah atau berlanjut setelah PjBL? | Product Lead + ML Eng 1 | Hari ke-3 | Menentukan redaksi Model Card, Datasheet, dan klausa penutupan layanan di Syarat & Ketentuan. |
| **OQ-09** | Berapa **jam operasional resmi verifikasi admin QRIS** (misal 08.00–21.00 WIB, maks. 1×24 jam) dan kontak WhatsApp/email dukungan resmi yang akan dipasang di halaman legal? | Product Lead + Frontend Eng | Hari ke-5 | Diperlukan agar ekspektasi pengguna pada halaman Checkout QRIS dan S&K transparan. |
| **OQ-10** | Fitur **Upgrade 1** mana yang menjadi prioritas untuk Hari 15–18 bila Gerbang Hari ke-14 lulus 100% (misal: Parser Tier A, Demo Tanpa Login, Judul vs Isi, atau Dashboard Mitra)? | Seluruh Tim | Hari ke-14 | Menentukan ruang lingkup kerja 4 hari pasca-gerbang sebelum masuk fase UAT Hari 19–21. |

---

## 14. Stakeholder Sign-Off & Quality Checklist

### 14.1 Self-Review Checklist PRD

- [x] **Masalah jelas**: Akar masalah B2C, B2B, ML/domain berita, keamanan URL, dan anggaran Rp0 terartikulasi jelas.
- [x] **Pengguna teridentifikasi**: 4 persona konkret (B2C, B2B Non-Teknis, Developer Mitra, Admin) tercakup lengkap.
- [x] **Keberhasilan terukur**: North Star Metric, OKRs, HEART, dan KPI teknis/ML/akademik memiliki angka target & metode pengukuran.
- [x] **Scope terbatasi ketat**: In-Scope Tahap 0 (K1–K8 + P1–P8) terhubung ke User Stories; Upgrade 1–3 dan Won't Have (W1–W10) dipisahkan tegas.
- [x] **Persyaratan dapat diuji**: Seluruh 18 User Stories memiliki *Acceptance Criteria* spesifik yang dapat diverifikasi QA.
- [x] **Konflik dokumen v1–v4 terselesaikan**: Rumus agregasi v2 §8.3, penyimpanan cuplikan privat + TTL cache, paket kredit sekali beli tanpa bonus sementara, Partner API *by approval*, dan Riwayat Analisis telah dikunci eksplisit.
- [x] **Timeline & tim realistis**: Jadwal 21 hari untuk 7 orang lengkap dengan Gerbang Upgrade Hari ke-14 dan pemetaan 6 MK.
- [x] **Risiko, dependensi & pertanyaan terbuka jujur**: Tidak ada asumsi tersembunyi atas persetujuan dosen, mitra UAT, maupun keputusan bisnis yang belum dikunci.

### 14.2 Persetujuan Pemangku Kepentingan (*Distribution & Sign-Off Checklist*)

- [ ] **Product Lead & Tim (7 Orang)**: Menyetujui ruang lingkup Tahap 0, pembagian peran, dan Gerbang Upgrade Hari ke-14.
- [ ] **Tim ML/NLP**: Menyetujui spesifikasi pipeline 3 jalur, rumus agregasi v2 §8.3, strategi dataset, dan eksperimen E1–E5.
- [ ] **Tim Backend & Frontend**: Menyetujui 7 fondasi arsitektur modular, kontrak `/v1`, skema Supabase, dan wireframe K1–K8 + Riwayat.
- [ ] **QA & DevOps**: Menyetujui target coverage ≥ 75%, standar pengujian keamanan SSRF/konkurensi, dan arsitektur hosting Rp0.
- [ ] **Dosen Pengampu (6 Mata Kuliah)**: Mengonfirmasi persetujuan strategi SVM-First, QRIS manual, dan paket artefak penilaian.

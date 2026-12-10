# Revisi Rencana Proyek PjBL — Versi Tanpa Anggaran (v3)

## Sistem Analisis Sentimen Pemberitaan pada Portal Berita Online Indonesia

> Dokumen ini menyesuaikan rencana di [analisis-ide-proyek-pjbl.md](analisis-ide-proyek-pjbl.md) dan [jawaban-analisis-lanjutan-pjbl.md](jawaban-analisis-lanjutan-pjbl.md) dengan kondisi baru: **proyek tanpa anggaran** (semua layanan gratis atau sangat murah), **pembayaran manual via QRIS + konfirmasi WhatsApp**, serta **implementasi bertahap** (10 fitur inti dulu, fitur lain menyusul). Jika ada perbedaan dengan dua dokumen sebelumnya, **keputusan di dokumen ini yang berlaku**.

---

## Daftar Isi

0. [Ringkasan Jawaban Cepat](#0-ringkasan-jawaban-cepat)
1. [Apa yang Berubah dari Rencana Sebelumnya](#1-apa-yang-berubah-dari-rencana-sebelumnya)
2. [Ruang Lingkup Fase 1: 10 Fitur Inti + Pendukung Wajib](#2-ruang-lingkup-fase-1-10-fitur-inti--pendukung-wajib)
3. [Nomor 1 dan 2: Apakah Sama?](#3-nomor-1-dan-2-apakah-sama)
4. [Nomor 3: Sentimen Entitas dan Aspek](#4-nomor-3-sentimen-entitas-dan-aspek)
5. [Nomor 4 dan 5: Scraping dan Input Teks](#5-nomor-4-dan-5-scraping-dan-input-teks)
6. [Nomor 6: Pembayaran Manual QRIS + WhatsApp](#6-nomor-6-pembayaran-manual-qris--whatsapp)
7. [Nomor 7: Web + API, dan "Inference Bayar Sendiri"](#7-nomor-7-web--api-dan-inference-bayar-sendiri)
8. [Nomor 8: Hosting dan Inference Gratis](#8-nomor-8-hosting-dan-inference-gratis)
9. [Training dengan Data Besar Secara Gratis](#9-training-dengan-data-besar-secara-gratis)
10. [Nomor 9 dan 10: Kuota 3 Kali Gratis dan Validasi URL](#10-nomor-9-dan-10-kuota-3-kali-gratis-dan-validasi-url)
11. [Peran IndoBERT dan Daftar Seluruh Model/Algoritma](#11-peran-indobert-dan-daftar-seluruh-modelalgoritma)
12. [Mengapa Preprocessing Berbeda untuk Model dan Visualisasi?](#12-mengapa-preprocessing-berbeda-untuk-model-dan-visualisasi)
13. [Top 15 Kata, N-gram, dan Wordcloud per Kelas: Masuk Akal atau Tidak?](#13-top-15-kata-n-gram-dan-wordcloud-per-kelas-masuk-akal-atau-tidak)
14. [Domain Berita dan Domain Mismatch](#14-domain-berita-dan-domain-mismatch)
15. [Implementasi Bertahap: Bisa dan Aman?](#15-implementasi-bertahap-bisa-dan-aman)
16. [Backlog MoSCoW (Selain 10 Fitur Inti)](#16-backlog-moscow-selain-10-fitur-inti)
17. [Rencana Waktu Fase 1 dan Gerbang Keputusan](#17-rencana-waktu-fase-1-dan-gerbang-keputusan)
18. [Referensi Tambahan](#18-referensi-tambahan)
19. [Langkah Berikutnya](#19-langkah-berikutnya)

---

## 0. Ringkasan Jawaban Cepat

| Pertanyaan | Jawaban Singkat |
|---|---|
| Nomor 1 dan 2 sama? | **Tidak sama, tetapi saling melengkapi.** Nomor 1 adalah **apa yang dikeluarkan sistem** (label artikel + skor keyakinan). Nomor 2 adalah **arti dari label itu** (definisinya: polaritas peristiwa yang diberitakan). Nomor 2 menentukan cara data dilabeli dan cara label nomor 1 dihasilkan. |
| Sentimen entitas + aspek positif/negatif? | **Bisa.** Direkomendasikan menampilkan **aspek positif dan aspek negatif secara bersamaan** untuk setiap entitas, terlepas dari label akhirnya. Entitas berlabel netral tetap bisa menampilkan aspek yang "disebut tanpa penilaian" atau berlabel **campuran**. Ini termasuk tugas *targeted aspect-based sentiment analysis* dan paling realistis dikerjakan dengan **taksonomi aspek tetap** (±10 aspek). |
| Scraping + input teks | Tetap seperti rencana sebelumnya, keduanya masuk Fase 1. |
| QRIS manual + WhatsApp | **Bisa dan gratis.** Perlu: nomor pesanan, kode unik nominal, status pesanan, tautan `wa.me` berisi pesan otomatis, dan **persetujuan admin di dashboard** setelah mengecek mutasi (bukan hanya tangkapan layar). Desain dibuat dengan *adapter* agar Midtrans bisa ditambahkan nanti tanpa bongkar ulang. |
| Web + API? Inference bayar sendiri? | **Bisa keduanya.** Untuk "bayar sendiri" ada dua arti: (a) pengguna membayar **Anda** per kuota (API Anda), atau (b) pengguna menjalankan model di **komputer/akun cloud mereka sendiri** (model dipublikasikan di Hugging Face, atau mereka menduplikasi Space Anda ke akun mereka). |
| IndoBERT base/lite + SVM gratis? | **Bisa**, dengan batasan. SVM sangat ringan (bisa di mana saja). IndoBERT-lite (11,7 juta parameter) dan IndoBERT-base (124,5 juta parameter) bisa berjalan di **Hugging Face Spaces CPU Basic gratis** (2 vCPU, 16 GB RAM) setelah diekspor ke ONNX. Kelemahannya: Space tidur saat tidak aktif (cold start), CPU dipakai bersama, tanpa SLA. |
| Vercel untuk model? | **Tidak direkomendasikan.** Paket Hobby Vercel hanya untuk penggunaan **non-komersial** (proyek Anda memungut bayaran), dan fungsi *serverless* tidak cocok untuk memuat model ratusan MB. Untuk frontend, gunakan **Cloudflare Pages** atau **Netlify** (paket gratis mengizinkan penggunaan komersial). |
| Model terlalu besar untuk hosting? | **Tidak**, jika memakai ONNX + kuantisasi INT8: IndoBERT-base ±125 MB, IndoBERT-lite ±15 MB, SVM beberapa MB. Total semua model jauh di bawah 16 GB RAM Space gratis. |
| Training data besar? | **Bisa gratis** di Kaggle (sekitar 30 jam GPU/minggu, 2× T4) atau Colab. Hambatan utama **bukan komputasi**, melainkan **jumlah data berlabel**. |
| Top 15 kata & n-gram per kelas? | **Masuk akal jika berbasis kelas kalimat**, bukan kelas akhir artikel. Di halaman satu artikel tampilkan dengan ambang minimum (misal ≥ 3 kalimat di kelas itu). Paling bermakna di **dashboard agregat** dengan skor kata pembeda (*log-odds*), bukan sekadar frekuensi. |
| Wordcloud per kelas padahal label akhir satu? | **Bisa**, karena yang diklasifikasikan adalah **setiap kalimat**. Satu artikel negatif tetap bisa punya beberapa kalimat positif. Jika suatu kelas tidak punya cukup kalimat, tampilkan pesan "tidak cukup data". |
| Domain berita perlu dibatasi? | **Tidak perlu membatasi input.** Atasi domain mismatch dengan data berita berlabel dari banyak kategori, *domain-adaptive pretraining*, *self-training*, evaluasi per kategori, dan peringatan keyakinan rendah. |
| Fitur lain dikerjakan belakangan? | **Bisa**, asalkan 10 prinsip desain di [Bagian 15](#15-implementasi-bertahap-bisa-dan-aman) diterapkan sejak awal (skema data yang bisa diperluas, API berversi, *adapter* pembayaran, dll.). Beberapa artefak **wajib akademik** (pengujian, laporan kompleksitas, perbandingan model) tidak boleh ditunda melewati tenggat mata kuliah. |

---

## 1. Apa yang Berubah dari Rencana Sebelumnya

| Aspek | Rencana Sebelumnya | **Rencana Sekarang** | Dampak |
|---|---|---|---|
| Anggaran | VPS + domain berbayar | **Rp0** (opsional domain murah) | Hosting di layanan gratis; arsitektur disederhanakan |
| Pembayaran | Midtrans Production | **QRIS statis milik admin + konfirmasi WhatsApp + persetujuan admin** | Tidak perlu aktivasi Midtrans, domain sendiri, atau halaman legal khusus Midtrans; perlu alur verifikasi manual |
| Backend + model | VPS + Docker Compose | **Hugging Face Spaces (Docker, CPU Basic gratis)** | Ada cold start; penyimpanan Space tidak permanen sehingga database harus eksternal |
| Database | PostgreSQL di VPS | **Supabase gratis** (Postgres + Auth + Storage) atau **Neon gratis** | Batas ukuran 500 MB–1 GB, cukup untuk proyek kuliah |
| Redis & antrean | Redis + Celery/RQ | **Dihapus dari Fase 1**: rate limit & job disimpan di Postgres, proses latar belakang memakai `BackgroundTasks` FastAPI | Lebih sedikit layanan yang harus dikelola |
| Frontend | Vercel | **Cloudflare Pages** atau **Netlify** | Paket gratis keduanya mengizinkan penggunaan komersial |
| Entitas | PER & ORG | **Orang, lembaga/instansi, perusahaan, produk, layanan, kebijakan** + **aspek** positif/negatif | Tambahan anotasi aspek dan model aspek |
| Urutan kerja | Semua fitur dalam 21 hari | **Fase 1 = 10 fitur inti**, lalu gerbang keputusan untuk fase berikutnya | Lihat [Bagian 15](#15-implementasi-bertahap-bisa-dan-aman) dan [17](#17-rencana-waktu-fase-1-dan-gerbang-keputusan) |

---

## 2. Ruang Lingkup Fase 1: 10 Fitur Inti + Pendukung Wajib

### 2.1 Sepuluh fitur yang Anda tetapkan

| No | Fitur Inti | Catatan |
|---|---|---|
| F1 | Prediksi **label sentimen berita** (positif/netral/negatif) + **skor keyakinan** | Tingkat artikel, hasil agregasi kalimat |
| F2 | Definisi sentimen = **polaritas peristiwa yang diberitakan** | Panduan Anotasi (Tugas 1) |
| F3 | **Sentimen terhadap entitas** (orang, lembaga/instansi, perusahaan, produk, layanan, kebijakan, dll.) + **aspek positif/negatif** | Tugas 2 + Tugas 3 (aspek) |
| F4 | **Scraping artikel** dari URL pengguna | trafilatura + parser portal Tier A |
| F5 | **Input teks manual** jika scraping gagal | Fallback |
| F6 | **Pembayaran manual**: tampilkan QRIS admin, konfirmasi via WhatsApp | Admin menyetujui di dashboard |
| F7 | Dapat dipakai lewat **web** dan **API** | API key + kuota |
| F8 | **Deploy dan inference gratis** | HF Spaces + Supabase/Neon + Cloudflare Pages |
| F9 | Web: **3 kali analisis gratis**, selanjutnya berbayar | Wajib login |
| F10 | **Validasi URL berlapis** | 8 lapis seperti dokumen sebelumnya |

### 2.2 Pendukung yang otomatis wajib ikut (agar 10 fitur di atas bisa berjalan)

Fitur-fitur berikut **bukan tambahan**, melainkan **prasyarat teknis** dari 10 fitur inti. Tanpa ini, fitur inti tidak dapat berfungsi.

| Kode | Pendukung Wajib | Dibutuhkan oleh | Biaya |
|---|---|---|---|
| P1 | **Akun & login** (Google OAuth/email via Supabase Auth) | F9 (kuota per akun), F6 (pesanan milik siapa), F7 (pemilik API key) | Gratis |
| P2 | **Buku besar kredit** (`credit_transactions`) + mekanisme **tahan → potong/lepas** kredit | F6, F7, F9 | Gratis |
| P3 | **Dashboard admin minimal**: daftar pesanan, setujui/tolak pembayaran, kelola API key & kuota | F6, F7 | Gratis |
| P4 | **Manajemen API key** (dibuat sekali tampil, disimpan dalam bentuk hash, bisa dicabut) + **kuota** + **rate limit** | F7 | Gratis |
| P5 | **Dokumentasi API otomatis** (Swagger UI/ReDoc bawaan FastAPI) | F7 | Gratis |
| P6 | **Pipeline NLP**: segmentasi kalimat, preprocessing, deteksi bahasa | F1, F3 | Gratis |
| P7 | **Model**: klasifikasi kalimat, agregator artikel, kalibrasi, NER + normalisasi alias, sentimen entitas, klasifikasi aspek | F1, F2, F3 | Gratis (training di Kaggle/Colab) |
| P8 | **Dataset berlabel**: kalimat berita (Tugas 1), pasangan kalimat–entitas + aspek (Tugas 2 & 3), set evaluasi tingkat artikel | F1–F3 | Gratis (waktu tim) |
| P9 | **Halaman hasil minimal**: label + keyakinan + distribusi kalimat + tabel entitas beserta aspek | F1, F3 | Gratis |
| P10 | **Halaman S&K, Privasi, dan Refund** sederhana | F6 (karena menerima uang sungguhan) | Gratis |
| P11 | **Keamanan dasar**: anti-SSRF, CORS, rahasia di *environment secrets*, validasi input | F4, F7, F10 | Gratis |
| P12 | **Penyimpanan bukti pembayaran** (opsional unggah gambar) | F6 | Gratis (Supabase Storage) |

---

## 3. Nomor 1 dan 2: Apakah Sama?

### 3.1 Jawaban

**Tidak sama, tetapi keduanya adalah dua sisi dari hal yang sama.**

| | Nomor 1 | Nomor 2 |
|---|---|---|
| Menjawab pertanyaan | **"Apa keluaran sistem?"** | **"Apa arti label positif/negatif/netral?"** |
| Jenis | Spesifikasi **output/fitur** | **Definisi operasional** (aturan pelabelan) |
| Wujud | `{"label": "negative", "confidence": 0.82}` | Panduan Anotasi: "Positif = peristiwa yang diberitakan baik bagi pihak terdampak/publik" |
| Tanpa yang lain | Label ada, tetapi maknanya tidak jelas dan anotator tidak konsisten | Definisi ada, tetapi sistem tidak menghasilkan apa-apa |

Hubungannya: **Nomor 2 menentukan bagaimana dataset dilabeli → model belajar dari dataset itu → model menghasilkan Nomor 1.** Jadi label "negatif" pada hasil sistem berarti "peristiwa utama yang diberitakan artikel ini bersifat buruk", bukan "penulisnya bernada sinis" dan bukan "artikel ini menyerang tokoh tertentu".

### 3.2 Penyelarasan istilah

Dokumen sebelumnya memakai istilah **"(b) polaritas isi kalimat"**, sedangkan Anda memakai **"polaritas peristiwa yang diberitakan"**. Keduanya konsep yang sama pada dua tingkat:

- **Tingkat kalimat**: polaritas peristiwa/keadaan yang disampaikan satu kalimat (yang dianotasi dan diprediksi model).
- **Tingkat artikel**: polaritas **peristiwa utama** artikel, diperoleh dengan agregasi kalimat (judul dan lead diberi bobot lebih besar karena di situlah peristiwa utama biasanya disampaikan).

Panduan Anotasi v1.0 (Bagian 9 dokumen sebelumnya) tetap berlaku; cukup ganti judul definisinya menjadi **"Polaritas Peristiwa yang Diberitakan"**.

### 3.3 Contoh perbedaan tiga jenis "sentimen"

Kalimat: *"KPK menetapkan Bupati X sebagai tersangka suap perizinan."*

| Jenis | Hasil | Dipakai di Sistem? |
|---|---|---|
| Polaritas peristiwa (F2) | **Negatif** (peristiwanya dugaan korupsi) | ✅ Label utama |
| Sentimen terhadap entitas (F3) | KPK: **Positif** (penindakan) · Bupati X: **Negatif** | ✅ Fitur entitas |
| Aspek entitas (F3) | Bupati X → aspek **Hukum & Integritas** (negatif) · KPK → aspek **Kinerja** (positif) | ✅ Fitur aspek |
| Nada penulis | Tidak dinilai | ❌ |

### 3.4 Skor keyakinan artikel

Skor keyakinan tingkat artikel sebaiknya **dikalibrasi**, bukan sekadar angka mentah:

1. Probabilitas kalimat dikalibrasi dengan *temperature scaling*.
2. Agregasi artikel menghasilkan skor net tone S dan intensitas I (lihat dokumen sebelumnya, Bagian 8.3).
3. Untuk mengubahnya menjadi **probabilitas tiga kelas yang bermakna**, latih agregator **Logistic Regression** kecil (fitur: S, I, skor judul, skor lead, porsi kalimat positif/negatif) pada set artikel berlabel, atau kalibrasi |S| dengan *isotonic regression*. Hasilnya: "keyakinan 82%" berarti dari artikel-artikel dengan skor serupa, sekitar 82% memang berlabel benar.

---

## 4. Nomor 3: Sentimen Entitas dan Aspek

### 4.1 Jawaban singkat

| Pertanyaan | Jawaban |
|---|---|
| Bisa menganalisis entitas orang, lembaga/instansi, perusahaan, produk, layanan, kebijakan? | **Bisa**, dengan kombinasi NER + daftar entitas pantauan + aturan khusus kebijakan (lihat 4.3). |
| Bisa menampilkan **aspek apa** yang membuat entitas positif/negatif? | **Bisa.** Ini disebut *targeted aspect-based sentiment analysis* (sentimen berbasis target dan aspek), misalnya pada SentiHood (Saeidi dkk., 2016). |
| Jika label entitas netral? | Tampilkan aspek yang **disebut tanpa penilaian**. Jika ada aspek positif dan negatif yang seimbang, tampilkan lencana **"Campuran"**. |
| Bisa menampilkan aspek positif dan negatif **bersamaan**? | **Bisa, dan ini yang direkomendasikan.** Label entitas hanya ringkasan; rincian aspek positif dan negatif selalu ditampilkan berdampingan karena satu entitas sering dipuji di satu hal dan dikritik di hal lain. |

### 4.2 Tiga tingkat kedalaman (pilih sesuai waktu)

| Tingkat | Apa yang Ditampilkan | Cara | Kesulitan | Rekomendasi |
|---|---|---|---|---|
| **L1 – Sentimen entitas + kalimat bukti** | "PT A: Negatif (3 dari 4 sebutan)" + kalimat-kalimat buktinya | NER + model sentimen entitas | 🟡 | **Wajib (Fase 1)** |
| **L2 – Aspek dari taksonomi tetap** | "PT A — Negatif pada: *Lingkungan*, *Hukum*. Positif pada: *Ketenagakerjaan*" | Klasifikasi multi-label aspek pada pasangan (kalimat, entitas) | 🟠 | **Fase 1 (sesuai permintaan Anda)** |
| **L3 – Frasa aspek bebas** | "PT A — negatif: *'limbah pabrik mencemari sungai'*" | Ekstraksi frasa/span (*aspect term extraction*, ASTE) | 🔴 | Fase berikutnya; untuk Fase 1 cukup tampilkan **cuplikan klausa** di sekitar entitas sebagai pengganti |

> [!IMPORTANT]
> L3 (aspek bebas) adalah topik riset aktif dan membutuhkan anotasi span yang mahal. Dengan L1 + L2 + cuplikan kalimat bukti, pengguna sudah mendapatkan jawaban "aspek apa yang positif/negatif" dengan akurasi yang lebih bisa diandalkan.

### 4.3 Cara mendeteksi berbagai jenis entitas

Tidak ada satu model NER bahasa Indonesia yang langsung mengenali semua jenis yang Anda inginkan. Solusinya adalah pendekatan **hibrida**:

| Jenis Entitas | Sumber Deteksi | Catatan |
|---|---|---|
| **Orang** (PER) | Model NER IndoBERT (dilatih pada NERGrit dan NERP dari IndoNLU) | Sudah tersedia label orang |
| **Lembaga/instansi & perusahaan** (ORG) | Model NER (NERGrit punya label organisasi) + aturan subtipe: nama diawali "Kementerian", "Dinas", "Badan", "Pemkot/Pemkab/Pemprov", "DPR/DPRD" → instansi; "PT", "Tbk", "CV" → perusahaan | Subtipe membantu taksonomi aspek |
| **Produk/merek** (PRODUCT) | Model NER (NERP punya label produk/merek `IND`) + anotasi tambahan | Perlu sampel berita ekonomi/teknologi |
| **Layanan** (SERVICE) | Daftar entitas pantauan + pola ("layanan X", "aplikasi X", "program X", nama layanan publik seperti BPJS Kesehatan, KRL) + anotasi tambahan | Sering tumpang tindih dengan ORG/PRODUCT |
| **Kebijakan/regulasi/program** (POLICY) | **Aturan regex** untuk regulasi ("UU Nomor …", "Perpres", "Permen…", "PP Nomor …", "Perda", "Perppu", "Inpres", "SE …") + pola ("kebijakan X", "program X") + daftar pantauan | Bukan jenis NER standar, jadi aturan + anotasi tambahan lebih andal |
| **Entitas pantauan mitra** (semua jenis) | **Pencocokan nama + alias** yang didaftarkan pengguna/mitra | Paling akurat untuk kebutuhan B2B; tidak bergantung NER |

Setelah dideteksi, semua sebutan dinormalisasi ke **nama kanonik** (misal "Kemendag" → "Kementerian Perdagangan") memakai kamus alias + kemiripan string.

### 4.4 Taksonomi aspek yang diusulkan

Gunakan **±10 aspek umum** agar anotasi tetap realistis. Tidak semua aspek berlaku untuk semua jenis entitas.

| Kode | Aspek | Contoh Positif | Contoh Negatif | Berlaku untuk |
|---|---|---|---|---|
| A1 | **Kinerja & hasil** | "berhasil menurunkan angka stunting" | "gagal mencapai target" | Semua |
| A2 | **Pelayanan & layanan** | "pelayanan makin cepat" | "antrean mengular, pelayanan lambat" | Instansi, perusahaan, layanan |
| A3 | **Hukum, integritas & etika** | "berhasil mengungkap kasus" | "diduga korupsi", "melanggar etik" | Orang, instansi, perusahaan |
| A4 | **Keuangan, anggaran & harga** | "harga terjangkau", "laba naik" | "anggaran membengkak", "harga mahal" | Semua |
| A5 | **Kebijakan & keputusan** | "kebijakan disambut positif" | "aturan dinilai memberatkan" | Instansi, orang, kebijakan |
| A6 | **Kualitas & keamanan** | "produk lolos uji" | "produk ditarik karena berbahaya" | Produk, layanan |
| A7 | **Komunikasi & transparansi** | "terbuka memberi informasi" | "tidak transparan", "pernyataan blunder" | Orang, instansi, perusahaan |
| A8 | **Sosial & ketenagakerjaan** | "menyerap 1.000 tenaga kerja" | "PHK massal", "upah tidak dibayar" | Perusahaan, instansi, kebijakan |
| A9 | **Lingkungan** | "program penghijauan" | "mencemari sungai" | Perusahaan, instansi, kebijakan |
| A10 | **Dampak bagi masyarakat** | "warga terbantu" | "warga dirugikan" | Kebijakan, layanan, program |
| A0 | **Lainnya / tidak jelas** | – | – | Semua |

### 4.5 Arsitektur model entitas + aspek

```mermaid
flowchart LR
    A["Kalimat artikel"] --> B["Deteksi entitas: NER + regex kebijakan + daftar pantauan"]
    B --> C["Normalisasi alias ke nama kanonik"]
    C --> D["Pasangan kalimat dan entitas"]
    D --> E["Model sentimen entitas: positif, negatif, netral"]
    D --> F["Model aspek multi-label: A0 sampai A10"]
    E --> G["Gabungkan: polaritas per aspek per sebutan"]
    F --> G
    G --> H["Agregasi per entitas: label, skor, aspek positif, aspek negatif, aspek netral, kalimat bukti"]
```

**Desain yang dipilih: dua model ringan, bukan satu model per aspek.**

| Desain | Cara | Jumlah Inferensi per Sebutan Entitas | Kelebihan | Kekurangan |
|---|---|---|---|---|
| **D1 (rekomendasi)** | Model sentimen entitas (3 kelas) + model aspek multi-label (sigmoid, 11 keluaran) | **2** | Hemat komputasi, cocok untuk hosting gratis | Mengasumsikan satu polaritas per pasangan kalimat–entitas (kasus campuran dalam satu kalimat jarang) |
| D2 | Satu model "kalimat tambahan" per aspek: input `kalimat [SEP] sentimen terhadap {entitas} pada aspek {aspek}` → {positif, negatif, netral, tidak dibahas} (Sun dkk., 2019) | **11** | Menangani polaritas berbeda per aspek dalam satu kalimat | 5–6× lebih mahal |

D2 bisa dijadikan **eksperimen pembanding** di laporan Analisis Algoritma dan Pengenalan Pola (perbandingan akurasi vs biaya komputasi).

### 4.6 Aturan agregasi dan tampilan per entitas

Untuk setiap entitas di artikel:

1. Hitung skor sentimen entitas dengan net tone (seperti agregasi artikel, tanpa bobot judul/lead atau dengan bobot kecil).
2. Untuk setiap aspek: jumlahkan sebutan positif, negatif, dan netral yang terdeteksi pada aspek itu.
3. Tentukan label entitas:

| Kondisi | Label Entitas |
|---|---|
| Hanya disebut tanpa penilaian (semua sebutan netral) | **Netral** |
| Skor ≥ τ | **Positif** |
| Skor ≤ −τ | **Negatif** |
| Ada aspek positif **dan** aspek negatif dengan porsi masing-masing ≥ 30% | **Campuran** (lencana tambahan, label tetap berdasarkan skor) |

**Contoh tampilan:**

```text
┌──────────────────────────────────────────────────────────────────────┐
│ PT Semen Maju (Perusahaan)          Label: NEGATIF  (skor -0,46)     │
│ Disebut 6 kali · 1 positif · 2 netral · 3 negatif · [Campuran]       │
├───────────────────────────────┬──────────────────────────────────────┤
│ Aspek yang disorot NEGATIF    │ Aspek yang disorot POSITIF           │
│ • Lingkungan (2)              │ • Sosial & ketenagakerjaan (1)       │
│   "limbah pabrik mencemari…"  │   "menyerap 500 pekerja lokal…"      │
│ • Hukum & integritas (1)      │                                      │
│   "dilaporkan ke KLHK…"       │                                      │
├───────────────────────────────┴──────────────────────────────────────┤
│ Disebut tanpa penilaian: Kebijakan & keputusan (2)                   │
└──────────────────────────────────────────────────────────────────────┘
```

**Contoh keluaran API:**

```json
"entities": [
  {
    "name": "PT Semen Maju",
    "type": "COMPANY",
    "mentions": 6,
    "sentiment": { "label": "negative", "score": -0.46, "mixed": true },
    "distribution": { "positive": 1, "neutral": 2, "negative": 3 },
    "aspects": {
      "negative": [
        { "aspect": "environment", "count": 2, "evidence": ["limbah pabrik mencemari sungai ..."] },
        { "aspect": "legal_integrity", "count": 1, "evidence": ["dilaporkan ke KLHK ..."] }
      ],
      "positive": [
        { "aspect": "social_labor", "count": 1, "evidence": ["menyerap 500 pekerja lokal ..."] }
      ],
      "neutral": [
        { "aspect": "policy_decision", "count": 2 }
      ]
    }
  }
]
```

### 4.7 Tambahan Panduan Anotasi: Tugas 3 (Aspek)

Anotasi aspek dilakukan **pada pasangan (kalimat, entitas) yang sama** dengan Tugas 2, sehingga hanya menambah sekitar 30–40% waktu anotasi entitas.

| Aturan | Isi |
|---|---|
| T3-1 | Pilih **1–2 aspek** yang paling sesuai untuk bagaimana entitas digambarkan di kalimat itu. |
| T3-2 | Jika entitas hanya disebut tanpa konteks aspek ("Menurut Kepala Dinas …"), pilih **A0**. |
| T3-3 | Aspek mengikuti **apa yang dinilai dari entitas**, bukan topik artikel. Contoh: artikel bencana, kalimat "BPBD lamban mengirim bantuan" → BPBD: **A2 Pelayanan** (negatif), bukan "bencana". |
| T3-4 | Jika ragu antara A1 (kinerja) dan aspek spesifik lain, **pilih aspek yang lebih spesifik**. |
| T3-5 | Label sentimen tetap mengikuti aturan Tugas 2 (`E1`–`E9`); aspek hanya menjelaskan "pada hal apa". |

| Kalimat | Entitas | Sentimen | Aspek |
|---|---|---|---|
| "Pelayanan Disdukcapil kini selesai dalam satu hari." | Disdukcapil | Positif | A2 Pelayanan |
| "Kemenkeu dikritik karena anggaran proyek membengkak." | Kemenkeu | Negatif | A4 Keuangan |
| "Produk minuman X ditarik BPOM karena mengandung zat berbahaya." | Produk X · BPOM | Negatif · Positif | A6 Kualitas · A1 Kinerja |
| "Perda parkir baru dinilai memberatkan pedagang kecil." | Perda parkir | Negatif | A10 Dampak bagi masyarakat |
| "Bupati Y menghadiri peresmian pasar." | Bupati Y | Netral | A0 |

**Target data aspek:** 1.000–1.500 pasangan (sama dengan Tugas 2), minimal 300 pasangan untuk test set yang dianotasi 2 orang. Evaluasi dengan **micro-F1 dan macro-F1** multi-label. Aspek yang sangat jarang (misal < 30 contoh) bisa digabung ke A0 pada versi pertama.

**Baseline aspek** untuk laporan: aturan kata kunci per aspek (misal "anggaran", "biaya", "harga" → A4), dibandingkan dengan IndoBERT multi-label.

---

## 5. Nomor 4 dan 5: Scraping dan Input Teks

Tidak ada perubahan dari rencana sebelumnya:

- **Scraping (F4)**: trafilatura sebagai ekstraktor generik + parser khusus portal Tier A, dengan dukungan bertingkat A/B/C (dokumen sebelumnya, Bagian 6).
- **Input teks (F5)**: tersedia sebagai tombol di setiap pesan error ekstraksi dan sebagai tab terpisah. Batasi panjang (misal 200–10.000 kata) dan minta pengguna mengisi **judul** secara terpisah agar bobot judul tetap bisa dipakai pada agregasi.

Satu catatan terkait hosting gratis: Hugging Face Spaces memakai alamat IP pusat data. Beberapa portal mungkin lebih sering membalas dengan 403 atau tantangan anti-bot untuk IP pusat data. Sistem **tidak boleh mencoba mengakalinya**. Kembalikan `SOURCE_BLOCKED` dan arahkan ke input teks. Catat portal mana yang sering memblokir sebagai bahan evaluasi.

---

## 6. Nomor 6: Pembayaran Manual QRIS + WhatsApp

### 6.1 Jawaban: bisa, gratis, dan cepat diimplementasikan

Alur ini cocok untuk proyek tanpa anggaran. Agar tetap rapi dan aman, ada beberapa hal yang **wajib** ada.

### 6.2 Alur yang direkomendasikan

```mermaid
sequenceDiagram
    participant U as Pengguna
    participant W as Web
    participant B as Backend
    participant A as Admin
    participant Q as Aplikasi Merchant QRIS Admin

    U->>W: Pilih paket kredit
    W->>B: POST /orders {plan_id}
    B->>B: Buat pesanan: nomor ORD-xxxx, nominal + kode unik, status MENUNGGU_PEMBAYARAN, batas 24 jam
    B-->>W: Nomor pesanan, nominal persis, gambar QRIS admin
    U->>Q: Scan atau simpan QRIS, bayar nominal persis
    U->>W: Klik Saya sudah bayar, unggah bukti opsional
    W->>B: Status MENUNGGU_VERIFIKASI
    W-->>U: Tombol Konfirmasi via WhatsApp, pesan sudah terisi otomatis
    U->>A: Pesan WhatsApp: nomor pesanan + nominal
    A->>Q: Cek mutasi masuk dengan nominal persis
    A->>B: Setujui di dashboard admin
    B->>B: Transaksi atomik: tambah kredit + catat ledger + log audit
    B-->>U: Notifikasi di web: kredit bertambah
```

### 6.3 Komponen wajib

| Komponen | Alasan | Implementasi |
|---|---|---|
| **Nomor pesanan unik** | Admin harus tahu pembayaran mana milik siapa | Format `ORD-20261130-0042` |
| **Nominal dengan kode unik** | QRIS statis umumnya tidak membawa catatan pesanan, sehingga nominal dipakai sebagai penanda | **Kurangi** harga dengan kode unik 1–99 (misal paket Rp10.000 → bayar **Rp9.958**). Menguranginya, bukan menambah, menghindari kesan biaya tambahan kepada pembeli |
| **Status pesanan** | Jejak yang jelas | `MENUNGGU_PEMBAYARAN` → `MENUNGGU_VERIFIKASI` → `DISETUJUI` / `DITOLAK` / `KEDALUWARSA` |
| **Batas waktu** | Mencegah kode unik bentrok dan pesanan menggantung | Kedaluwarsa otomatis 24 jam |
| **Tautan WhatsApp otomatis** | Memudahkan konfirmasi tanpa salah ketik | `https://wa.me/62xxxxxxxxxx?text=` + pesan ter-*encode*: "Halo Admin, saya sudah membayar pesanan ORD-20261130-0042 sebesar Rp9.958 untuk Paket Hemat. Email akun: ..." |
| **Persetujuan admin di dashboard** | Kredit **tidak boleh** bertambah otomatis dari klaim pengguna | Tombol "Setujui"/"Tolak" + alasan penolakan |
| **Verifikasi di mutasi, bukan tangkapan layar** | Tangkapan layar mudah dipalsukan | SOP admin: cocokkan nominal persis + waktu di aplikasi merchant |
| **Log audit** | Akuntabilitas, apalagi uang masuk ke rekening satu anggota tim | Simpan siapa yang menyetujui, kapan, dan catatan |

```mermaid
stateDiagram-v2
    [*] --> MENUNGGU_PEMBAYARAN
    MENUNGGU_PEMBAYARAN --> MENUNGGU_VERIFIKASI: pengguna klik sudah bayar
    MENUNGGU_PEMBAYARAN --> KEDALUWARSA: lewat 24 jam
    MENUNGGU_VERIFIKASI --> DISETUJUI: admin cek mutasi lalu setujui
    MENUNGGU_VERIFIKASI --> DITOLAK: dana tidak ditemukan
    DISETUJUI --> [*]
    DITOLAK --> [*]
    KEDALUWARSA --> [*]
```

### 6.4 Tentang QRIS dan WhatsApp

- **QRIS milik admin**: gunakan QRIS **merchant usaha mikro** yang bisa didaftarkan gratis lewat aplikasi bank atau dompet digital. Sesuai ketentuan Bank Indonesia, MDR QRIS untuk usaha mikro adalah **0% untuk transaksi sampai Rp500.000**, dan biaya MDR **tidak boleh dibebankan ke pembeli**. Cek ketentuan terbaru di penyedia QRIS yang dipilih.
- **Tampilkan nama merchant** di halaman pembayaran ("Pastikan nama penerima di aplikasi Anda: *NAMA MERCHANT*") agar pengguna yakin QRIS tidak dipalsukan.
- **WhatsApp**: gunakan tautan *click-to-chat* `wa.me` biasa (gratis). **Jangan memakai pustaka otomatisasi WhatsApp tidak resmi**, karena melanggar ketentuan layanan WhatsApp dan berisiko nomor diblokir.
- Pertimbangkan **nomor khusus admin** (kartu perdana murah) agar nomor pribadi anggota tim tidak tersebar.

### 6.5 Pembayaran untuk pengguna API

Alurnya sama. Bedanya, yang disetujui admin adalah **paket kuota API** (misal 2.000 request selama 30 hari) yang ditautkan ke akun/organisasi pemilik API key.

### 6.6 Kelemahan dan mitigasi

| Kelemahan | Mitigasi |
|---|---|
| Tidak instan (menunggu admin) | Tulis jam operasional verifikasi (misal 08.00–21.00 WIB, maksimal 1×24 jam); berikan **1 kredit bonus sementara** setelah pengguna klik "sudah bayar" (opsional, dicabut jika ditolak) |
| Beban kerja admin | Dashboard menampilkan antrean `MENUNGGU_VERIFIKASI` terurut waktu; satu anggota tim bertugas bergiliran |
| Bukti palsu | Hanya mutasi yang menjadi acuan |
| Dua pesanan dengan nominal sama | Kode unik dan batas 24 jam; sistem menolak membuat kode unik yang sedang aktif |
| Tidak bisa skala besar | Sudah disiapkan *adapter* `PaymentProvider`; Midtrans/Xendit bisa ditambahkan nanti |

### 6.7 Agar Midtrans mudah ditambahkan nanti

```mermaid
classDiagram
    class PaymentProvider {
        <<interface>>
        +create_order(user, plan) Order
        +get_payment_instructions(order) Instructions
        +confirm(order, actor) Result
    }
    class ManualQrisProvider {
        +create_order()
        +get_payment_instructions()
        +confirm()
    }
    class MidtransProvider {
        +create_order()
        +get_payment_instructions()
        +confirm()
    }
    PaymentProvider <|.. ManualQrisProvider
    PaymentProvider <|.. MidtransProvider
```

Tabel `orders` dan `credit_transactions` dirancang **sama** untuk kedua penyedia (ada kolom `provider` dan `provider_reference`). Saat Midtrans ditambahkan, yang berubah hanya *provider* dan endpoint webhook; logika kredit tetap.

---

## 7. Nomor 7: Web + API, dan "Inference Bayar Sendiri"

### 7.1 Web dan API dari satu backend

**Bisa.** Web dan API memakai **backend yang sama**. Perbedaannya hanya cara autentikasi dan cara kuota dihitung:

| | Web | API |
|---|---|---|
| Autentikasi | Login (token sesi/JWT dari Supabase Auth) | Header `X-API-Key` |
| Kuota | Kredit akun (3 gratis, lalu beli paket) | Paket kuota per API key/organisasi |
| Rate limit | Per akun + per IP | Per API key |
| Antarmuka | Halaman hasil dengan visualisasi | JSON + dokumentasi Swagger |

```mermaid
flowchart LR
    W["Web di Cloudflare Pages"] -->|"JWT pengguna"| API["FastAPI di Hugging Face Space"]
    P["Aplikasi pihak ketiga"] -->|"X-API-Key"| API
    API --> M["Model ONNX di memori"]
    API --> DB[("Supabase / Neon Postgres")]
```

### 7.2 "Deploy model, tapi yang mau inference bayar sendiri" — dua makna

| Opsi | Arti | Siapa Menanggung Biaya Komputasi | Anda Mendapat Uang? | Cocok untuk |
|---|---|---|---|---|
| **A. API berbayar milik Anda** | Model berjalan di server Anda; pengguna membayar **Anda** per kuota (QRIS manual) | Anda (di hosting gratis) | ✅ Ya | **Produk utama proyek** |
| **B. Model dipublikasikan di Hugging Face Hub** | Pengguna mengunduh model dan menjalankannya di laptop/server/cloud **mereka sendiri** | Pengguna | ❌ Tidak (kecuali lisensi dan model bisnis khusus) | Kontribusi akademik/open source |
| **C. Duplikasi Space** | Pengguna menekan "Duplicate this Space" lalu memilih hardware di **akun Hugging Face mereka** | Pengguna (membayar ke Hugging Face jika memilih hardware berbayar) | ❌ Tidak | Pengguna teknis yang ingin kapasitas sendiri |
| **D. Inference Endpoint milik pengguna** | Pengguna men-*deploy* model publik Anda di layanan endpoint berbayar atas akun mereka | Pengguna | ❌ Tidak | Perusahaan |

**Rekomendasi:** gunakan **Opsi A** sebagai produk (sesuai fitur F6, F7, F9). Opsi B/C bisa dipakai untuk **model versi ringan** (misal IndoBERT-lite atau baseline SVM) sebagai kontribusi terbuka, sementara model terbaik tetap dilayani lewat API Anda. Ini pola *open-core* yang umum.

> [!WARNING]
> Sebelum mempublikasikan atau mengomersialkan model, periksa **lisensi model dasar** (lihat model card IndoBERT di Hugging Face) dan **lisensi setiap dataset** yang dipakai untuk melatih (SmSA, NusaX, korpus berita). Beberapa dataset hanya untuk penggunaan riset/non-komersial. Cantumkan semua sitasi dan lisensi di model card.

---

## 8. Nomor 8: Hosting dan Inference Gratis

### 8.1 Apakah IndoBERT-base, IndoBERT-lite, dan SVM bisa di-deploy dan inference secara gratis?

**Bisa.** Kuncinya adalah **tidak membawa PyTorch ke server produksi**. Model diekspor ke **ONNX** dan dikuantisasi **INT8**, lalu dijalankan dengan `onnxruntime` (jauh lebih kecil dan hemat RAM).

| Model | Parameter | Perkiraan Ukuran FP32 | Perkiraan Ukuran ONNX INT8 | RAM Saat Jalan (perkiraan) | Bisa di Hosting Gratis? |
|---|---|---|---|---|---|
| TF-IDF + Linear SVM | – | 2–20 MB (tergantung kosakata) | – | < 200 MB | ✅ Di mana saja (bahkan bisa diekspor ke JSON dan dijalankan di JavaScript) |
| IndoBERT-lite-base-p1 | 11,7 juta | ±47 MB | ±12–20 MB | ±200–400 MB | ✅ HF Spaces, Render/Koyeb (512 MB) masih mungkin, bahkan di browser |
| IndoBERT-base-p1 | 124,5 juta | ±500 MB | ±125 MB | ±400–800 MB per model | ✅ HF Spaces (16 GB RAM); ❌ terlalu besar untuk Render/Koyeb gratis (512 MB) |
| Total Fase 1 (sentimen + NER + entitas + aspek, semua base) | – | ±2 GB | ±0,5 GB | ±2–3 GB | ✅ Muat di HF Spaces CPU Basic |

> [!NOTE]
> **IndoBERT-lite hemat memori, tetapi tidak jauh lebih cepat.** Lite memakai teknik berbagi parameter antar-layer (gaya ALBERT), sehingga ukurannya ±10× lebih kecil. Namun jumlah layer dan ukuran tersembunyinya mirip base, sehingga **waktu komputasi per kalimat relatif mirip**. Pilih lite jika masalahnya **RAM/ukuran**, bukan kecepatan. Ini temuan yang bagus untuk laporan Analisis Algoritma (ukuran vs kompleksitas waktu).

**Perkiraan latensi** (wajib dibenchmark sendiri, karena CPU gratis dipakai bersama): IndoBERT INT8 di 2 vCPU dengan batching sekitar puluhan milidetik per kalimat. Artikel 30 kalimat × beberapa model (sentimen, NER, entitas, aspek) ≈ **2–6 detik**, ditambah waktu scraping 1–3 detik. Cukup untuk lalu lintas proyek kuliah (ratusan analisis per hari), tetapi tidak untuk ribuan pengguna bersamaan.

### 8.2 Apakah bisa di Vercel?

| Pertimbangan | Penjelasan |
|---|---|
| **Ketentuan layanan** | Paket **Hobby** Vercel dibatasi untuk penggunaan **pribadi dan non-komersial**. Karena sistem Anda menjual kredit/kuota, proyek ini termasuk komersial. |
| **Sifat serverless** | Model harus dimuat ulang setiap *cold start* (ratusan MB), ada batas ukuran bundel dan durasi eksekusi. Pola ini tidak efisien untuk model NLP. |
| **Kesimpulan** | **Jangan** menaruh model di Vercel. Untuk frontend pun, pilih **Cloudflare Pages** atau **Netlify** yang paket gratisnya mengizinkan penggunaan komersial. |

### 8.3 Perbandingan opsi hosting gratis

| Layanan | Spesifikasi Gratis (cek ulang, dapat berubah) | Kartu Kredit? | Tidur Saat Tidak Aktif? | Cocok untuk |
|---|---|---|---|---|
| **Hugging Face Spaces (CPU Basic)** | 2 vCPU, 16 GB RAM, disk sementara | Tidak | Ya (setelah periode tidak aktif; cold start ±30–60 detik + memuat model) | ✅ **Backend FastAPI + semua model** |
| Render (free web service) | 512 MB RAM, 0,1 vCPU | Tidak | Ya (setelah 15 menit) | ⚠️ Hanya SVM / IndoBERT-lite |
| Koyeb (free instance) | 512 MB RAM, 0,1 vCPU | Tidak | Ya (setelah ±1 jam) | ⚠️ Hanya SVM / IndoBERT-lite |
| Google Cloud Run | Kuota bulanan gratis (vCPU-detik, GiB-detik, request) | **Ya** (akun penagihan wajib) | Skala ke nol | ⚠️ Bagus secara teknis, tetapi butuh kartu dan berisiko tagihan jika salah konfigurasi |
| Oracle Cloud Always Free (ARM) | VM ARM gratis (spesifikasi Always Free pernah diubah, cek terbaru) | **Ya** (verifikasi) | Tidak | ⚠️ Kuat, tetapi pendaftaran sering gagal/kapasitas penuh |
| **Azure for Students** | Kredit USD 100 selama 12 bulan, verifikasi email kampus | **Tidak** | Tidak (VM) | ✅ **Rencana B**: VM kecil selama beberapa bulan |
| GitHub Student Developer Pack | Berbagai kredit/benefit cloud & domain untuk mahasiswa | Tergantung benefit | – | ✅ Cek benefit terbaru (sering ada domain gratis 1 tahun & kredit cloud) |
| Vercel Hobby | – | Tidak | – | ❌ Non-komersial |

> [!IMPORTANT]
> **Cek syarat akun Hugging Face Spaces di hari pertama:** kebijakan pembuatan *compute-backed Space* (seperti Docker SDK) pada akun gratis dapat berubah sewaktu-waktu. Segera uji membuat 1 Docker Space kosong di hari pertama. Jika akun gratis tidak diizinkan membuat Docker Space, langsung beralih ke **Rencana B: Azure for Students** (kredit USD 100 tanpa kartu kredit, verifikasi email `.ac.id`) untuk menjalankan 1 VM Docker kecil, atau kombinasikan **Render/Koyeb gratis** dengan model ringan (**IndoBERT-lite** / **TF-IDF + SVM**).

### 8.4 Arsitektur Rp0 yang direkomendasikan

```mermaid
flowchart LR
    U["Pengguna web"] --> FE["Frontend Next.js atau React: Cloudflare Pages / Netlify"]
    P["Pengguna API"] --> API
    FE -->|"JWT"| API["Backend FastAPI + ONNX Runtime: Hugging Face Space Docker, CPU Basic"]
    FE --> AUTH["Supabase Auth: login Google atau email"]
    API --> DB[("Supabase Postgres atau Neon")]
    API --> ST["Supabase Storage: gambar QRIS, bukti bayar"]
    API --> NEWS["Portal berita"]
    HUB["Hugging Face Hub: penyimpanan model"] -->|"diunduh saat Space start"| API
    GH["GitHub + GitHub Actions"] -->|"test lalu deploy"| API
    GH --> FE
```

| Komponen | Pilihan Gratis | Catatan |
|---|---|---|
| Frontend | **Cloudflare Pages** / Netlify | Subdomain gratis (`*.pages.dev` / `*.netlify.app`) |
| Backend + model | **Hugging Face Space (Docker)** | FastAPI + `onnxruntime` + `tokenizers`; simpan rahasia di *Space Secrets*; kode Space publik tidak masalah selama rahasia tidak di kode |
| Penyimpanan model | **Hugging Face Hub** | Repo model (publik/privat); Space mengunduh saat start |
| Database | **Supabase** (Postgres 500 MB + Auth + Storage) atau **Neon** (Postgres 1 GB) | Supabase gratis dijeda setelah ±7 hari aktivitas rendah; aktifkan kembali dari dashboard |
| Auth | **Supabase Auth** (Google OAuth/email) | Kuota "3 gratis" terikat akun |
| Rate limit & cache | **Tabel Postgres** (Fase 1) | Opsional Upstash Redis gratis jika nanti dibutuhkan |
| Proses latar belakang | `BackgroundTasks` FastAPI + tabel `jobs` | Tanpa Celery/Redis |
| CI/CD | **GitHub Actions** | Gratis untuk repo publik; kuota menit untuk repo privat |
| Training | **Kaggle** / **Google Colab** | Lihat [Bagian 9](#9-training-dengan-data-besar-secara-gratis) |
| Anotasi | **Label Studio Community** (dijalankan lokal) / Google Sheets | Gratis |
| Domain | Subdomain gratis | Opsional domain `.my.id` murah atau dari benefit mahasiswa |
| **Total biaya** | **Rp0** | Opsional: domain dan nomor WhatsApp khusus admin |

### 8.5 Batasan hosting gratis yang harus diterima dan cara menghadapinya

| Batasan | Dampak | Penanganan |
|---|---|---|
| Space tidur saat tidak aktif | Request pertama setelah lama tidak dipakai bisa menunggu ±1 menit | Tampilkan pesan "Server sedang dinyalakan, mohon tunggu…" di frontend; endpoint `/v1/health` untuk cek status; jelaskan di dokumentasi API |
| CPU bersama, 2 vCPU | Antrean saat banyak request bersamaan | Batasi konkurensi (misal 2–4 analisis paralel), antrean di tabel `jobs`, rate limit per akun/API key |
| Disk Space tidak permanen | Data hilang saat restart | Semua data ke Postgres/Storage eksternal; model diunduh dari Hub saat start |
| Tanpa SLA | Tidak cocok menjanjikan uptime ke mitra | Tulis jujur di S&K: "layanan proyek akademik, tanpa jaminan ketersediaan" |
| Batas DB 500 MB–1 GB | Tidak bisa menyimpan teks berita penuh selamanya | Simpan hasil analisis (JSON ringkas) + URL; teks penuh hanya cache sementara, hapus otomatis setelah 7 hari |
| Supabase dijeda saat sepi | Aplikasi error setelah libur panjang | Aktifkan kembali dari dashboard; atau gunakan Neon (skala ke nol tetapi bangun otomatis) |

### 8.6 Rencana cadangan inference (berjenjang)

```mermaid
flowchart LR
    A["IndoBERT-base ONNX di HF Space"] -->|"RAM atau waktu tidak cukup"| B["IndoBERT-lite ONNX"]
    B -->|"server model tidak tersedia"| C["TF-IDF + SVM"]
    C -->|"opsional"| D["SVM diekspor ke JSON, berjalan di frontend atau edge"]
```

Setiap hasil mencatat `model_version`, sehingga pengguna dan laporan tahu model mana yang dipakai.

---

## 9. Training dengan Data Besar Secara Gratis

### 9.1 Jawaban

**Bisa.** Untuk ukuran data proyek ini (ribuan hingga ratusan ribu kalimat), GPU gratis lebih dari cukup. **Hambatan sebenarnya adalah jumlah data berlabel, bukan daya komputasi.**

| Platform | Kuota Gratis (cek terbaru) | Catatan |
|---|---|---|
| **Kaggle Notebooks** | Sekitar **30 jam GPU/minggu**, GPU 2× T4 (atau setara), sesi maksimal ±12 jam | **Paling direkomendasikan**: kuota jelas, dataset bisa disimpan di Kaggle |
| Google Colab (gratis) | GPU T4 bila tersedia, sesi dan kuota tidak dijamin | Cocok untuk eksperimen cepat |
| CPU lokal/Kaggle CPU | – | Cukup untuk TF-IDF + SVM bahkan untuk jutaan kalimat |

### 9.2 Perkiraan waktu fine-tuning

| Jumlah Kalimat Latih | Epoch | Perkiraan Waktu IndoBERT-base di T4 (fp16, max_len 128) |
|---|---|---|
| 15.000 (SmSA + data berita) | 3 | ±10–20 menit |
| 100.000 | 3 | ±1–2 jam |
| 500.000 | 2 | ±5–8 jam (bagi menjadi beberapa sesi dengan checkpoint) |

### 9.3 Tips agar muat di kuota gratis

1. Gunakan **mixed precision (fp16)**, **dynamic padding**, dan `max_length` 128 (kalimat berita jarang lebih panjang).
2. Simpan **checkpoint ke Hugging Face Hub** atau Kaggle Output setiap epoch agar aman jika sesi terputus.
3. Lakukan pencarian hyperparameter dengan model lite atau subset data, lalu latih model final dengan konfigurasi terbaik.
4. Untuk *domain-adaptive pretraining* (opsional, [Bagian 14](#14-domain-berita-dan-domain-mismatch)): 50–200 ribu kalimat berita tak berlabel, 1 epoch MLM, ±1–3 jam di T4.
5. LLM untuk *pre-labeling* bisa dijalankan **gratis** sebagai model open-weight kecil di GPU Kaggle (periksa lisensi model), sehingga tidak bergantung pada API berbayar.

---

## 10. Nomor 9 dan 10: Kuota 3 Kali Gratis dan Validasi URL

### 10.1 Kuota 3 kali gratis (F9)

| Aturan | Keputusan |
|---|---|
| Diberikan kepada | Setiap **akun terverifikasi** (Google OAuth atau email terverifikasi), sekali seumur akun |
| Yang memotong kuota | Analisis **sukses** (URL atau teks) |
| Yang tidak memotong | URL tidak valid, bukan artikel, gagal diambil, error sistem, URL sama oleh akun yang sama dalam 24 jam |
| Setelah habis | Tampilkan halaman paket + QRIS (F6) |
| Anti-penyalahgunaan | Rate limit per IP, blokir domain email sekali pakai, satu akun per email |
| Mekanisme teknis | Tahan → potong/lepas kredit secara atomik (dokumen sebelumnya, Bagian 4.3) |

### 10.2 Validasi URL berlapis (F10)

Tetap memakai **8 lapis validasi** dan **katalog error** dari dokumen sebelumnya (Bagian 4.5). Karena backend berjalan di Hugging Face Space, perlindungan **anti-SSRF tetap wajib** (tolak `localhost`, IP privat, alamat metadata cloud, dan periksa ulang setiap redirect).

---

## 11. Peran IndoBERT dan Daftar Seluruh Model/Algoritma

### 11.1 Apa sebenarnya IndoBERT dan perannya di proyek ini?

**IndoBERT adalah model bahasa pralatih (*pre-trained language model*) untuk bahasa Indonesia** dengan arsitektur *Transformer encoder* (BERT). Ia telah "membaca" miliaran kata teks Indonesia (korpus Indo4B, termasuk berita), sehingga memahami makna kata **sesuai konteks** kalimat.

> [!IMPORTANT]
> IndoBERT **tidak langsung bisa** menentukan sentimen. Ia adalah **"otak bahasa" (encoder)** yang harus di-*fine-tune* dengan data berlabel untuk setiap tugas. Satu model dasar IndoBERT bisa menjadi fondasi untuk **beberapa model tugas** sekaligus.

```mermaid
flowchart TD
    IB["IndoBERT pralatih: memahami bahasa Indonesia"] --> T1["Fine-tune 1: klasifikasi polaritas peristiwa kalimat"]
    IB --> T2["Fine-tune 2: NER, menandai orang, organisasi, produk"]
    IB --> T3["Fine-tune 3: sentimen terhadap entitas, sentence-pair"]
    IB --> T4["Fine-tune 4: klasifikasi aspek multi-label"]
    T1 --> O1["Label artikel + keyakinan"]
    T2 --> O2["Daftar entitas"]
    T3 --> O3["Sentimen per entitas"]
    T4 --> O4["Aspek positif dan negatif per entitas"]
```

**Mengapa IndoBERT, bukan hanya SVM?** SVM dengan TF-IDF memandang teks sebagai "kantong kata" tanpa urutan. Ia kesulitan dengan:

- **Negasi dan konteks**: "tidak ada korban jiwa" (positif) vs "korban jiwa bertambah" (negatif) memakai kata yang mirip.
- **Kata bermakna ganda**: "harga **turun**" (positif bagi konsumen) vs "IHSG **turun**" (negatif).
- **Sasaran sentimen**: dalam "KPK menetapkan Bupati X tersangka", SVM tidak bisa membedakan sentimen untuk KPK dan untuk Bupati X, sedangkan IndoBERT *sentence-pair* bisa.

### 11.2 Daftar lengkap model & algoritma beserta perannya

| No | Model / Algoritma | Jenis | Peran dalam Sistem | Fase |
|---|---|---|---|---|
| 1 | **IndoBERT-base-p1 (fine-tuned)** | ML (transformer) | **Model utama** klasifikasi polaritas peristiwa per kalimat | 1 |
| 2 | **IndoBERT-lite-base-p1 (fine-tuned)** | ML (transformer ringan) | Pembanding + cadangan saat RAM terbatas; kandidat inference di browser | 1 (sebagai eksperimen) |
| 3 | **TF-IDF + Linear SVM** (dikalibrasi) | ML klasik | **Baseline** ilmiah, **fallback** produksi, model tier gratis/sandbox API | 1 |
| 4 | TF-IDF + Naive Bayes / Logistic Regression | ML klasik | Pembanding di laporan; koefisien LR untuk *explainability* | 1 (eksperimen) |
| 5 | Leksikon InSet | Berbasis aturan | Baseline paling sederhana + salah satu *pre-labeler* | 1 (eksperimen) |
| 6 | **Agregator artikel** (net tone tertimbang / LR kecil) | Algoritma + ML kecil | Menggabungkan prediksi kalimat menjadi label + keyakinan artikel | 1 |
| 7 | **Temperature scaling / isotonic** | Kalibrasi | Membuat skor keyakinan bermakna | 1 |
| 8 | **NER IndoBERT** (token classification, NERGrit + NERP + anotasi tambahan) | ML | Mendeteksi orang, organisasi, produk | 1 |
| 9 | **Regex kebijakan + kamus alias + Jaro-Winkler** | Aturan + string matching | Mendeteksi kebijakan/regulasi, menyatukan alias entitas | 1 |
| 10 | **IndoBERT sentence-pair (entitas)** | ML | Sentimen kalimat terhadap entitas tertentu | 1 |
| 11 | **IndoBERT multi-label (aspek)** | ML | Menentukan aspek apa yang dinilai dari entitas | 1 |
| 12 | Aturan kata kunci aspek | Aturan | Baseline aspek di laporan | 1 (eksperimen) |
| 13 | **trafilatura + parser portal** | Heuristik | Ekstraksi judul/isi/tanggal dari HTML | 1 |
| 14 | **Skor deteksi artikel** | Aturan (opsional LR) | Validasi lapis 7 (apakah halaman berupa artikel) | 1 |
| 15 | **lingua-py / fastText lid** | ML kecil | Deteksi bahasa (lapis 8) | 1 |
| 16 | **Segmentasi kalimat rule-based** | Aturan | Memecah artikel menjadi kalimat | 1 |
| 17 | Sastrawi + stopword + normalisasi | Aturan | Preprocessing untuk SVM dan visualisasi | 1 |
| 18 | **Counter + min-heap** | Struktur data | Top-k kata, n-gram | 2 |
| 19 | Log-odds dengan prior Dirichlet | Statistik | Kata pembeda per kelas di dashboard agregat | 2–3 |
| 20 | YAKE | Statistik | Kata kunci artikel | 3 |
| 21 | TextRank | Graf | Ringkasan otomatis | 3 |
| 22 | MinHash + LSH | Hashing | Deduplikasi dataset (cegah kebocoran train/test) | 1 (saat membuat dataset) |
| 23 | Uncertainty sampling | Active learning | Memilih kalimat yang paling bermanfaat untuk dianotasi | 1 (saat membuat dataset) |
| 24 | **Token bucket / sliding window (di Postgres)** | Algoritma sistem | Rate limiting | 1 |
| 25 | **SHA-256 URL kanonik** | Hashing | Cache hasil & deteksi URL duplikat | 1 |
| 26 | LLM open-weight (offline di Kaggle) | ML | **Hanya** *pre-labeler* dataset dan baseline zero-shot, tidak dipakai di produksi | 1 (saat membuat dataset) |

---

## 12. Mengapa Preprocessing Berbeda untuk Model dan Visualisasi?

### 12.1 Alasan utama

Setiap "konsumen" teks punya kebutuhan berbeda:

| Konsumen | Cara Kerja | Kebutuhan Preprocessing | Alasan |
|---|---|---|---|
| **IndoBERT** | Memahami **urutan kata dan konteks**; tokenizer subword-nya dilatih pada teks alami | **Minimal**: hapus boilerplate/URL, rapikan spasi. **Jangan** stemming, **jangan** hapus stopword | Model dilatih pada teks utuh. Jika input diubah (misal "tidak ada korban" → "korban"), distribusi input berbeda dari saat pralatih dan **maknanya hilang**, sehingga akurasi turun |
| **TF-IDF + SVM** | Menghitung **kemunculan kata** (bag-of-words) tanpa urutan | **Lengkap**: case folding, hapus angka/tanda baca, normalisasi kata tidak baku, hapus stopword (kecuali negasi), stemming opsional | Mengurangi jumlah fitur (kata "menaikkan", "kenaikan", "naik" disatukan) dan menghapus kata yang muncul di semua kelas sehingga tidak membedakan |
| **Visualisasi untuk manusia** (wordcloud, top kata, n-gram) | Dibaca manusia | Hapus stopword + **stopword domain berita** ("kata", "ujarnya", "detikcom"), case folding. **Stemming sebaiknya tidak ditampilkan mentah** | Manusia butuh kata bermakna; kata dasar hasil stemming kadang terlihat aneh ("keluh" alih-alih "mengeluh") |

> [!TIP]
> Untuk visualisasi, gunakan trik **"kelompokkan dengan stem, tampilkan bentuk asli tersering"**: kata "mengeluh", "keluhan", "dikeluhkan" dihitung bersama (stem "keluh"), tetapi yang ditampilkan adalah bentuk yang paling sering muncul di artikel, misalnya "keluhan".

Penelitian juga menunjukkan bahwa penghapusan stopword secara membabi buta dapat **menurunkan** performa klasifikasi sentimen (Saif dkk., 2014), terutama karena kata negasi ikut terhapus.

### 12.2 Contoh satu kalimat di tiga jalur

Kalimat asli: *"Warga tidak puas karena pelayanan Disdukcapil masih lambat, ujarnya kepada detikcom."*

| Jalur | Hasil |
|---|---|
| **IndoBERT** | `Warga tidak puas karena pelayanan Disdukcapil masih lambat, ujarnya kepada detikcom.` (hampir utuh) |
| **TF-IDF + SVM** | `warga tidak puas layan disdukcapil lambat` (stopword dibuang, negasi "tidak" **dipertahankan**, di-stem) |
| **Visualisasi** | `warga`, `tidak puas`, `pelayanan`, `disdukcapil`, `lambat` ("ujarnya", "detikcom", "masih", "karena", "kepada" dibuang; bentuk asli ditampilkan; bigram "tidak puas" muncul utuh) |

---

## 13. Top 15 Kata, N-gram, dan Wordcloud per Kelas: Masuk Akal atau Tidak?

### 13.1 Masalahnya

Satu artikel hanya punya **satu label akhir**. Jika "top kata per kelas" dihitung berdasarkan **label artikel**, maka di halaman satu artikel hanya ada satu kelas, dan "top kata kelas negatif" sama saja dengan "top kata seluruh artikel". Itu tidak memberi informasi sentimen.

### 13.2 Tiga pilihan

| Pilihan | Cara | Masuk Akal? | Catatan |
|---|---|---|---|
| **P1 – Per kelas akhir artikel saja** | Top kata dari seluruh artikel, diberi judul kelas akhirnya | ⚠️ Kurang bermakna | Sebenarnya hanya "top kata artikel"; tidak menjelaskan **mengapa** artikel negatif |
| **P2 – Per kelas kalimat (di halaman satu artikel)** | Kalimat diklasifikasikan satu per satu; top kata/n-gram/wordcloud dihitung dari kumpulan kalimat positif dan kumpulan kalimat negatif | ✅ **Masuk akal**, dengan syarat | Menjawab "kata apa yang muncul di bagian berita yang positif vs negatif". Butuh **ambang minimum** karena artikel pendek mungkin hanya punya 1–2 kalimat positif |
| **P3 – Per kelas di dashboard agregat** (banyak artikel) | Top kata/n-gram per kelas dari ratusan artikel/kalimat, misal per portal, per entitas, per periode | ✅✅ **Paling bermakna** | Gunakan skor **kata pembeda** (log-odds dengan prior Dirichlet, Monroe dkk., 2008) agar kata umum seperti "pemerintah" tidak mendominasi semua kelas |

### 13.3 Rekomendasi

**Di halaman satu artikel:**

1. Tampilkan **Top kata & n-gram keseluruhan artikel** (selalu ada).
2. Tampilkan **Top kata, n-gram, dan wordcloud per kelas kalimat** (positif dan negatif) **hanya jika** kelas tersebut punya minimal **3 kalimat** (atau minimal 30 token setelah preprocessing). Jika kurang, tampilkan: *"Tidak cukup kalimat positif untuk dianalisis (hanya 1 kalimat)."*
3. Kalimat netral tidak ditampilkan sebagai wordcloud (biasanya berisi kata informatif umum), tetapi tetap dihitung di distribusi.
4. Tambahkan **"kata paling berpengaruh"** (*explainability*) sebagai pelengkap, karena frekuensi tinggi belum tentu berarti berpengaruh pada prediksi.

**Di dashboard agregat/rekap (fase berikutnya):** top kata, n-gram, dan wordcloud per kelas memakai skor log-odds, sehingga yang muncul benar-benar kata-kata khas setiap kelas.

### 13.4 Jawaban: wordcloud per kelas mungkin atau tidak?

**Mungkin**, karena unit klasifikasinya adalah **kalimat**. Sebuah artikel berlabel akhir negatif bisa terdiri dari 10 kalimat negatif, 3 kalimat positif, dan 15 kalimat netral. Wordcloud positif dibuat dari 3 kalimat positif tersebut, wordcloud negatif dari 10 kalimat negatif. Label akhir artikel tetap satu (negatif), tetapi isi artikelnya punya beberapa sisi, dan visualisasi per kelas menunjukkan sisi-sisi itu.

> [!NOTE]
> Karena top kata/n-gram/wordcloud tidak termasuk 10 fitur inti yang Anda tetapkan, fitur ini masuk **backlog Must Have Fase 2** di [Bagian 16](#16-backlog-moscow-selain-10-fitur-inti). Fitur ini murah (±1–2 hari-orang) sehingga bisa ditarik ke Fase 1 jika waktu tersisa. Fitur ini juga menjadi bagian dari ide awal proyek dan bahan bahasan mata kuliah NLP serta Analisis Algoritma (Counter + heap).

---

## 14. Domain Berita dan Domain Mismatch

### 14.1 Perlu membatasi domain?

**Tidak perlu membatasi input.** Membatasi domain memang bisa menaikkan akurasi di domain itu, tetapi:

- pengguna umum akan sering ditolak,
- calon mitra (humas, peneliti) membutuhkan berita lintas kategori,
- dan pembatasan tidak menyelesaikan akar masalahnya (model belum belajar dari data berita yang beragam).

Yang perlu dibatasi adalah **klaim**: tim hanya mengklaim akurasi untuk kategori yang ada di test set.

### 14.2 Solusi domain mismatch selain membatasi domain

| No | Solusi | Cara | Biaya | Prioritas |
|---|---|---|---|---|
| 1 | **Data berita berlabel dari banyak kategori** | Sampling bertingkat per kategori dan portal (dokumen sebelumnya, Bagian 10.4) | Waktu anotasi | ⭐⭐⭐ Wajib |
| 2 | **Fine-tuning dua tahap** | SmSA → data berita | GPU gratis | ⭐⭐⭐ |
| 3 | **Evaluasi per kategori** | Laporkan F1 per kategori; kategori lemah diberi data tambahan | Rendah | ⭐⭐⭐ |
| 4 | **Active learning terarah** | Pilih kalimat yang paling tidak pasti, terutama dari kategori yang lemah | Rendah | ⭐⭐⭐ |
| 5 | **Peringatan keyakinan rendah / abstain** | Jika entropi prediksi tinggi atau probabilitas maksimum rendah, tampilkan "Keyakinan rendah" | Rendah | ⭐⭐⭐ |
| 6 | **Domain-adaptive pretraining (DAPT)** | Lanjutkan pralatih MLM IndoBERT pada 50–200 ribu kalimat berita **tak berlabel** sebelum fine-tuning (Gururangan dkk., 2020) | 1–3 jam GPU gratis | ⭐⭐ |
| 7 | **Self-training / pseudo-labeling** | Model memberi label pada kalimat berita tak berlabel; hanya yang sangat yakin (misal > 0,95) dipakai sebagai data tambahan (Du dkk., 2021) | Rendah | ⭐⭐ |
| 8 | **Peringatan jenis konten** | Opini, advertorial, hiburan diberi lencana peringatan | Rendah | ⭐⭐ |
| 9 | **Umpan balik pengguna → data baru** | Tombol "Hasil kurang tepat?" mengumpulkan koreksi untuk retraining berkala | Rendah | ⭐⭐ (Fase 2) |
| 10 | **Ambang per kategori** | Ambang τ agregator dituning per kategori jika terbukti berbeda | Rendah | ⭐ |

**Kombinasi yang direkomendasikan untuk Fase 1:** solusi 1–5. Solusi 6–7 sebagai eksperimen tambahan jika waktu tersedia; keduanya bagus untuk laporan Pengenalan Pola karena menunjukkan upaya ilmiah mengatasi domain mismatch.

---

## 15. Implementasi Bertahap: Bisa dan Aman?

### 15.1 Jawaban: bisa, dan justru ini strategi terbaik

Mengerjakan **10 fitur inti (Fase 1)** terlebih dahulu lalu menentukan apakah akan melanjutkan ke fitur-fitur lain adalah praktik pengembangan perangkat lunak yang sehat (*incremental delivery* dengan *decision gate*). Keuntungannya:

1. **Risiko gagal total jauh lebih kecil**: jika waktu habis di tengah jalan, tim sudah punya produk utuh yang berjalan, ter-deploy publik, dan bisa didemokan.
2. **Validasi lebih cepat**: Anda bisa langsung menguji apakah model entitas + aspek bekerja baik di CPU gratis sebelum menghabiskan waktu membangun fitur pelengkap.
3. **Keputusan berbasis fakta**: di akhir Fase 1, tim bisa melihat sisa hari dan beban kuliah lain sebelum memilih fitur Fase 2/3 mana yang akan diambil.

```mermaid
flowchart LR
    F1["Fase 1: 10 Fitur Inti + Pendukung Wajib + Artefak Minimum Kuliah"] --> G{"Gerbang Keputusan: Cek Sisa Waktu, Kualitas Model, dan Stabilitas"}
    G -->|"Waktu mepet atau ada bug kritis"| STOP["Fokus Pengujian, Dokumentasi, dan Presentasi"]
    G -->|"Stabil dan masih ada waktu"| F2["Fase 2: Visualisasi Penuh, Explainability, Portal Mitra, Midtrans Opsional"]
    F2 --> G2{"Gerbang Keputusan 2"}
    G2 -->|"Cukup"| STOP
    G2 -->|"Masih ada waktu"| F3["Fase 3: Fitur Could Have Terpilih"]
    F3 --> STOP
```

### 15.2 Potensi masalah di kemudian hari — dan 10 aturan arsitektur agar tidak perlu bongkar ulang

Menunda fitur **tidak akan menimbulkan masalah besar** di kemudian hari **asalkan** 10 prinsip fondasi berikut diterapkan sejak hari pertama Fase 1:

| No | Potensi Masalah Jika Asal Bangun | Aturan Fondasi Sejak Fase 1 |
|---|---|---|
| 1 | Saat menambah wordcloud/n-gram/alur sentimen, harus mengubah seluruh struktur database | Simpan hasil analisis di kolom **`result` bertipe JSONB** (PostgreSQL) dengan field `schema_version` dan simpan daftar prediksi per kalimat sejak Fase 1. Fitur baru cukup menambah kunci baru di JSON. |
| 2 | Saat mengganti QRIS manual ke Midtrans, alur pesanan & kredit rusak | Pakai pola **adapter `PaymentProvider`** (`ManualQrisProvider`, nanti `MidtransProvider`) dan tabel `orders` dengan kolom `provider`, `provider_reference`, dan `expires_at` sejak awal. |
| 3 | Saat menambah fitur B2B (organisasi, tim, banyak API key), skema `users` mentok | Sediakan tabel **`organizations`** (bisa otomatis 1 organisasi personal per pengguna, atau entitas terpisah untuk mitra) dan kaitkan `api_keys` ke `organization_id` atau `user_id` secara bersih. |
| 4 | Saat menambah tier API atau membatasi endpoint tertentu, harus ubah seluruh autentikasi | Tambahkan kolom `scopes` dan `environment` (`test`/`live`) pada tabel `api_keys` sejak Fase 1 meskipun di Fase 1 baru dipakai satu nilai default. |
| 5 | Saat menambah analisis batch & webhook, server sinkron langsung timeout | Pisahkan fungsi inti `analyze_article()` dari endpoint HTTP, dan gunakan tabel **`jobs`** untuk melacak status proses. Migrasi ke worker terpisah atau antrean nanti hanya mengganti pemanggilnya. |
| 6 | Saat menambah atau mengubah field API di Fase 2, klien lama error | Gunakan **versioning `/v1`** sejak awal dan terapkan aturan perubahan **aditif saja** (boleh menambah field baru, jangan menghapus atau mengubah tipe field lama). |
| 7 | Model NLP tercampur aduk dengan kode web/routing sehingga susah diganti atau dibandingkan | Pisahkan modul menjadi paket mandiri: `scraper/`, `nlp/`, `ml/`, `billing/`, `api/`. Model dibungkus antarmuka `SentimentPredictor` agar IndoBERT-base, IndoBERT-lite, dan SVM bisa ditukar lewat variabel lingkungan. |
| 8 | Menambah fitur di Fase 2 membuat fitur Fase 1 ikut rusak (*regression*) | Tulis **unit test dan API test sejak Fase 1** dan jalankan di GitHub Actions. Tanpa test, menambah fitur di minggu terakhir sangat rawan merusak fitur yang sudah jalan. |
| 9 | Fitur baru setengah jadi ikut ter-deploy ke publik | Gunakan ***feature flags*** sederhana lewat environment variable (misal `ENABLE_WORDCLOUD=false`, `ENABLE_BATCH=false`). Fitur yang belum selesai tetap tersembunyi. |
| 10 | Database penuh karena menyimpan teks artikel utuh | Sejak awal **jangan menyimpan teks penuh secara permanen**; simpan metadata + hasil analisis saja, dan cache teks dengan TTL. |

### 15.3 Peringatan penting: bedakan "fitur produk" vs "kewajiban 6 mata kuliah"

Ada beberapa hal yang **tidak ada di daftar 10 fitur inti**, tetapi merupakan **artefak penilaian mata kuliah**. Fitur produk boleh Anda putuskan untuk tidak dikerjakan, tetapi artefak mata kuliah tetap harus dipenuhi agar nilai tidak turun:

| Mata Kuliah | Artefak Minimal yang Tetap Wajib Ada Meskipun Berhenti di Fase 1 |
|---|---|
| **Desain dan Penggunaan API** | Spesifikasi OpenAPI (`openapi.yaml`), kebijakan auth/rate limit/kuota/error RFC 7807, desain endpoint |
| **Praktikum Desain dan Penggunaan API** | Backend FastAPI berjalan publik, Swagger UI, **Postman Collection**, contoh pemanggilan klien (minimal 1 bahasa) |
| **Pemrosesan Bahasa Alami** | Pipeline preprocessing (2 jalur), **Panduan Anotasi** (Tugas 1, 2, 3), dataset berlabel + laporan EDA |
| **Pengenalan Pola** | Eksperimen **perbandingan model** (InSet, TF-IDF+SVM/LR/NB, IndoBERT-lite, IndoBERT-base) pada test set berita, F1-macro, confusion matrix, evaluasi entitas & aspek |
| **Analisis Algoritma** | Laporan analisis kompleksitas Big-O per tahap pipeline + **benchmark empiris** (waktu vs panjang artikel, IndoBERT-base vs lite vs SVM, perbandingan agregator) |
| **Pengujian Perangkat Lunak** | Test Plan, unit test, integration test, API test (Postman/Newman), pengujian keamanan SSRF, *behavioral test* model, serta UAT |

---

## 16. Backlog MoSCoW (Selain 10 Fitur Inti)

Daftar di bawah memuat **seluruh fitur, konten tambahan, improvement, dan ketentuan** dari [analisis-ide-proyek-pjbl.md](analisis-ide-proyek-pjbl.md) dan [jawaban-analisis-lanjutan-pjbl.md](jawaban-analisis-lanjutan-pjbl.md) **di luar 10 fitur inti (F1–F10)** dan pendukung teknis wajibnya (P1–P12).

Artinya, **semua item di bawah bersifat opsional terhadap Fase 1**—baru Anda pilih untuk dikerjakan (atau tidak) setelah Fase 1 selesai, dengan mempertimbangkan catatan dampak akademik pada kolom terakhir.

### 16.1 Must Have (di luar 10 fitur inti)

Item-item ini dikategorikan *Must Have* dalam dokumen rancangan penuh (baik karena nilai akademik mata kuliah maupun kelengkapan standar produk), namun **belum tentu harus selesai di Fase 1** jika Anda ingin mengejar F1–F10 terlebih dahulu.

| Kode | Fitur / Ketentuan | Asal Dokumen | Estimasi (hari-orang) | Biaya | Dampak Jika Tidak Diimplementasikan |
|---|---|---|---|---|---|
| M1 | **Pengujian terotomasi lengkap** (unit, integration, API/Newman, SSRF security, behavioral test model) + CI GitHub Actions | Analisis §13 | 3–4 | Rp0 | **Tinggi (akademik)**: langsung memengaruhi nilai mata kuliah Pengujian Perangkat Lunak |
| M2 | **Eksperimen perbandingan model & laporan evaluasi** (InSet, NB, LR, SVM, IndoBERT-lite, IndoBERT-base, kalibrasi, McNemar, F1 per kategori) | Analisis §9, Lanjutan §2.4 | 2–3 | Rp0 (Kaggle) | **Tinggi (akademik)**: komponen utama penilaian Pengenalan Pola |
| M3 | **Laporan kompleksitas algoritma & benchmark empiris** (termasuk perbandingan agregator AG-1 s.d. AG-5 dan ukuran vs waktu base/lite/SVM) | Analisis §5.1, Lanjutan §8.4 | 1–2 | Rp0 | **Tinggi (akademik)**: komponen utama penilaian Analisis Algoritma |
| M4 | **Postman Collection + contoh klien API** (Python/JS) + dokumen desain OpenAPI tertulis | Analisis §5, §17 #8 | 1 | Rp0 | **Tinggi (akademik)**: dinilai di Desain & Praktikum API |
| M5 | **Wordcloud, Top 15 kata, Bigram & Trigram per kelas kalimat** (dengan ambang ≥ 3 kalimat) | Analisis §7.1, Revisi §13 | 1–2 | Rp0 | **Sedang**: sempat ada di ide awal; kuat untuk NLP & Analisis Algoritma (`Counter` + heap), namun sistem tetap fungsional tanpanya |
| M6 | **Parser khusus 5–10 portal besar (Tier A)** + uji *fixture* HTML & *smoke test* RSS mingguan | Analisis §6, Lanjutan §6.3 | 2–3 | Rp0 | **Sedang**: tanpa ini semua portal memakai `trafilatura` generik (artikel multi-halaman seperti Kompas bisa terpotong) |
| M7 | **Distribusi sentimen kalimat** (donut/bar chart % positif, netral, negatif) | Analisis §7.2 | 0,5 | Rp0 | **Rendah–Sedang**: sangat murah karena datanya sudah ada dari agregasi; memperjelas alasan skor artikel |
| M8 | **Validasi agregasi pada 200 artikel berlabel manusia** (100 dev, 100 test) | Lanjutan §8.4 | 1–2 | Rp0 | **Sedang (akademik)**: membuktikan secara empiris mengapa metode agregasi yang dipilih lebih baik dari *majority vote* |
| M9 | **Pencatatan `model_version` di setiap hasil analisis** | Analisis §9.3, §17 #6 | 0,5 | Rp0 | **Rendah**: sangat mudah ditambahkan sejak awal untuk keterlacakan |
| M10 | **Datasheet for Dataset & Model Card** | Lanjutan §5.6, §12.3 | 1 | Rp0 | **Sedang (akademik)**: memperkuat dokumentasi NLP & Pengenalan Pola |

> [!TIP]
> **Rekomendasi praktis:** **M1, M2, M3, M4, dan M9** sangat disarankan tetap dikerjakan meskipun Anda memutuskan tidak melanjutkan ke Fase 2, karena menyangkut penilaian langsung 6 mata kuliah dan hanya butuh biaya Rp0. Sementara **M5, M6, M7, M8, M10** bisa ditarik saat Gerbang Keputusan sesuai sisa waktu.

### 16.2 Should Have

Fitur bernilai tinggi yang memperkaya pengalaman pengguna web, nilai jual B2B, dan kualitas operasional, dikerjakan di **Fase 2** jika Fase 1 sudah stabil.

| Kode | Fitur / Ketentuan | Asal Dokumen | Estimasi (hari-orang) | Biaya | Catatan Ketergantungan |
|---|---|---|---|---|---|
| S1 | **Highlight kalimat berwarna** (hijau/merah/abu) di halaman hasil | Analisis §7.2 | 1 | Rp0 | Data prediksi kalimat sudah ada dari Fase 1 |
| S2 | **Alur sentimen (*Sentiment Flow*)** — grafik perubahan sentimen kalimat ke-1 s.d. ke-*n* | Analisis §7.2 | 0,5–1 | Rp0 | Data sudah ada dari Fase 1 |
| S3 | **Perbandingan sentimen Judul vs Isi** (indikasi sensasionalisme/clickbait) | Analisis §7.2 | 0,5 | Rp0 | Data sudah ada dari Fase 1 |
| S4 | **Explainability** — kata/kalimat paling berpengaruh (koefisien LR cepat; opsional Integrated Gradients/occlusion *on-demand* untuk IndoBERT) | Analisis §7.2, §17 #4 | 1–3 | Rp0 | Versi koefisien LR sangat ringan dan cepat |
| S5 | **Pratinjau ekstraksi di zona ragu** (judul + paragraf awal + konfirmasi sebelum lanjut) | Lanjutan §4.3 | 1 | Rp0 | Memerlukan endpoint pratinjau ringan sebelum potong kredit |
| S6 | **Proses asinkron + indikator progres** (`202 Accepted` + polling status tahapan) | Lanjutan §4.3 | 1–2 | Rp0 | Membantu UX saat inference CPU memakan 4–8 detik |
| S7 | **Demo tanpa login** (2–3 contoh artikel hasil analisis yang sudah di-cache) | Lanjutan §4.3 | 0,5 | Rp0 | Sangat membantu presentasi dan konversi pengguna baru |
| S8 | **Riwayat analisis** per pengguna/mitra (buka ulang hasil tanpa potong kredit) | Analisis §7.2, Lanjutan §4.3 | 1 | Rp0 | Data sudah tersimpan di tabel `analyses` |
| S9 | **Tombol umpan balik "Hasil kurang tepat?"** (*feedback loop* human-in-the-loop per artikel/kalimat/entitas) | Analisis §17 #5 | 1 | Rp0 | Hanya pengumpulan data koreksi ke DB (retraining manual berkala) |
| S10 | **Dashboard Mitra tanpa coding** (unggah daftar URL/CSV, tabel rekap periode, daftar **entitas pantauan**, ekspor CSV/Excel) | Lanjutan §7.1–7.2 | 3–4 | Rp0 | Sangat disarankan jika melakukan UAT dengan mitra non-teknis (misal Humas kampus) |
| S11 | **Analisis batch API** (hingga 20 URL per request) + **Webhook bertanda tangan HMAC-SHA256** untuk mitra | Analisis §11.1, §17 #7, Lanjutan §7.4 | 2–3 | Rp0 | Membutuhkan antrean job + mekanisme retry |
| S12 | **Developer Portal** (dokumentasi Scalar/ReDoc, *quick start*, contoh kode Python/JS/PHP, tabel katalog error, halaman pricing) | Analisis §17 #9 | 1–2 | Rp0 | Memperkuat nilai Praktikum Desain API |
| S13 | **SDK Python tipis** (paket klien siap pakai untuk memanggil API) | Analisis §17 #8 | 1 | Rp0 | Bisa dibuat otomatis/semi-otomatis dari `openapi.yaml` |
| S14 | **Status page sederhana & monitoring uptime** (`/v1/health` + layanan monitor gratis) | Analisis §17 #10 | 0,5 | Rp0 | Membantu mendeteksi saat Space tidur atau database jeda |
| S15 | **Dashboard monitoring model sederhana** (distribusi prediksi harian, latensi, error rate dari database) | Analisis §17 #6 | 1 | Rp0 | Query agregasi dari tabel `analyses` & `usage_logs` |
| S16 | **Peringatan jenis konten** (opini, advertorial, hiburan) & **peringatan keyakinan rendah** (entropi tinggi) | Lanjutan §10.2–10.3 | 1 | Rp0 | Meningkatkan kejujuran sistem terhadap keterbatasan domain |
| S17 | **Status verifikasi Dewan Pers** sebagai indikator kredibilitas sumber pada halaman hasil | Lanjutan §6.3 | 1 | Rp0 | Data registri media siber dari direktori Dewan Pers |
| S18 | **Load test (Locust/k6), E2E UI test (Playwright), dan UAT nyata dengan mitra** (kuesioner SUS) | Analisis §13, Lanjutan §7.8 | 2–3 | Rp0 | Sangat kuat untuk laporan Pengujian Perangkat Lunak |
| S19 | **Upgrade pembayaran otomatis ke Midtrans** (via adapter `PaymentProvider`, mulai Sandbox lalu Production jika suatu saat siap) | Lanjutan §3, Revisi §6.7 | 2–3 | Rp0 (biaya MDR per transaksi) | Membutuhkan domain/website live & verifikasi KTP/NPWP jika Production |

### 16.3 Could Have

Fitur pelengkap bernilai tambah (*nice-to-have*) yang hanya dikerjakan di **Fase 3** bila Fase 1 dan fitur *Should Have* prioritas sudah selesai.

| Kode | Fitur / Ketentuan | Asal Dokumen | Estimasi (hari-orang) | Biaya | Catatan |
|---|---|---|---|---|---|
| C1 | **Perbandingan framing antar-portal** (masukkan 2–3 URL topik sama → bandingkan sentimen, entitas, dan aspeknya) | Analisis §7.2, §17 #3 | 1–2 | Rp0 | Sangat menarik untuk demo & peneliti komunikasi |
| C2 | **Ringkasan otomatis ekstraktif (TextRank 3 kalimat)** | Analisis §7.2, §5.1 | 1 | Rp0 | Bagus sebagai perbandingan O(s²) vs Lead-3 O(1) di Analisis Algoritma |
| C3 | **Ekstraksi kata kunci otomatis (YAKE)** | Analisis §7.2, Lanjutan §2.2 | 0,5 | Rp0 | Ringan, tanpa training |
| C4 | **Klasifikasi kategori/topik berita** (politik, ekonomi, hukum, olahraga, dll.) | Analisis §7.2 | 1–2 | Rp0 | Dataset judul berita berkategori tersedia publik |
| C5 | **Statistik teks & keterbacaan** (jumlah kata, kalimat, waktu baca, rasio subjektivitas) | Analisis §7.2 | 0,5 | Rp0 | Sangat mudah |
| C6 | **Dashboard Global / Tren** (sentimen per portal, per kategori, top kata pembeda *log-odds* skala besar) | Analisis §7.2, Revisi §13.3 | 2 | Rp0 | Baru bermakna setelah banyak berita dianalisis |
| C7 | **Ekspor laporan PDF** (per analisis maupun rekap periode mitra) | Analisis §7.2, Lanjutan §7.2 | 1–2 | Rp0 | Bisa digenerate di sisi browser (hemat CPU server) |
| C8 | **Integrasi Google Sheets** (Apps Script `=SENTIMEN(A2)` memanggil API) | Lanjutan §7.2 | 0,5–1 | Rp0 | Nilai demo sangat tinggi bagi mitra humas |
| C9 | **Tautan berbagi hasil (*shareable link*)** (hanya cuplikan & ringkasan, bukan teks penuh) | Lanjutan §4.3 | 0,5 | Rp0 | Promosi organik tanpa melanggar hak cipta |
| C10 | **Notifikasi kredit menipis** + **notifikasi email otomatis** (pesanan disetujui, kuota 80%/100%) | Lanjutan §4.3, §7.6 | 1 | Rp0 (tier gratis email) | |
| C11 | **Domain-Adaptive Pretraining (DAPT)** dan **Self-Training** sebagai eksperimen lanjutan | Revisi §14.2 | 1–2 | Rp0 (Kaggle GPU) | Nilai tambah ilmiah untuk mengatasi *domain mismatch* |
| C12 | **Monitoring isu versi mini** (cek RSS 5 portal Tier A sekali sehari via GitHub Actions cron untuk entitas pantauan) | Analisis §17 #13, Lanjutan §11.2 | 2–3 | Rp0 | Tanpa server tambahan jika memakai scheduled GitHub Actions |
| C13 | **Laporan berkala & alert sentimen negatif** (email/Telegram) | Lanjutan §7.2 | 1–2 | Rp0 | Bergantung pada C12 atau data rekap mitra |
| C14 | **Monitoring dengan Prometheus + Grafana** | Analisis §17 #6 | 1–2 | Rp0 (Grafana Cloud free) | Berlebihan untuk skala Space gratis; cukup S15 dulu |
| C15 | **Migrasi cache/rate limit ke Upstash Redis gratis** | Revisi §8.4 | 1 | Rp0 | Baru diperlukan jika beban DB Postgres terasa berat |
| C16 | **Migrasi hosting ke VM gratis mahasiswa** (Azure for Students) atau domain `.my.id` murah | Revisi §8.3 | 1 | Rp0 / sangat murah | Menghilangkan *cold start* Hugging Face Space |

### 16.4 Won't Have (untuk saat ini / *Future Work*)

Hal-hal yang **secara eksplisit tidak dikerjakan** dalam proyek ini agar scope terkendali dan biaya tetap Rp0. Tetap boleh ditulis di bab *Future Work* laporan.

| Kode | Fitur / Ketentuan | Alasan Tidak Dikerjakan Sekarang |
|---|---|---|
| W1 | **Ekstraksi frasa aspek bebas (ASTE / L3)** | Butuh anotasi *span* dan *triplet* yang sangat mahal waktunya; L1 + L2 + kalimat bukti sudah menjawab kebutuhan |
| W2 | **Crawling massal otomatis ke seluruh portal berita Indonesia** | Risiko hukum (hak cipta, ToS), etika (beban portal), dan pemeliharaan ribuan struktur HTML |
| W3 | **Monitoring isu real-time 24/7 lintas ratusan portal** | Membutuhkan infrastruktur worker/storage berbayar |
| W4 | **Retraining model otomatis (MLOps pipeline penuh)** | Kompleks dan butuh GPU terjadwal; cukup kumpulkan umpan balik lalu retrain manual di Kaggle |
| W5 | **Browser extension (Chrome/Edge)** | Tidak masuk kebutuhan inti; bisa menjadi proyek lanjutan |
| W6 | **Aplikasi mobile (Android/iOS)** | Web responsif sudah cukup |
| W7 | **Deteksi emosi 5 kelas (EmoT)** | Membutuhkan tambahan model dan memakan RAM hosting gratis |
| W8 | **Dukungan multi-bahasa** (Inggris, bahasa daerah) | Fokus pada berita berbahasa Indonesia agar akurasi terjaga |
| W9 | **Pembayaran kartu kredit / langganan *auto-debit* otomatis** | Membutuhkan verifikasi ketat dan manajemen *chargeback* |
| W10 | **Otomatisasi WhatsApp tidak resmi (unofficial bot/WA web scraper)** | Melanggar ToS WhatsApp dan rawan pemblokiran nomor |

---

## 17. Rencana Waktu Fase 1 dan Gerbang Keputusan

Strategi di bawah dirancang agar **Fase 1 selesai sekitar hari ke-12 sampai ke-14**, sehingga pada rencana 21 hari Anda punya **gerbang keputusan nyata** dan 5–7 hari tersisa untuk memilih fitur Fase 2, pengujian menyeluruh, dan laporan.

### 17.1 Jadwal Fase 1 (Hari 1–14)

| Hari | Fokus | Aktivitas Utama (Paralel) | Luaran |
|---|---|---|---|
| **1–2** | Fondasi & Desain | Kunci 10 fitur inti + 10 aturan fondasi ([15.2](#152-potensi-masalah-di-kemudian-hari--dan-10-aturan-arsitektur-agar-tidak-perlu-bongkar-ulang)); finalisasi Panduan Anotasi (Tugas 1, 2, 3); buat `openapi.yaml` & skema DB (Supabase/Neon); setup repo + CI; siapkan QRIS merchant mikro & nomor WA admin | Dokumen desain, `openapi.yaml`, repo & DB siap |
| **3–6** | Dataset & Skeleton | Kalibrasi anotasi → anotasi kalimat berita (pre-label → verifikasi) + pasangan entitas & aspek + set evaluasi artikel; bangun validasi URL 8 lapis + scraper (`trafilatura`) + input teks; bangun skeleton FastAPI (Supabase Auth, kredit reserve/commit, API key, rate limit di Postgres, alur pesanan QRIS + dashboard admin) | Dataset v1, API skeleton, scraper + validasi URL |
| **7–10** | Training & Integrasi | Fine-tuning di Kaggle: IndoBERT-base (sentimen kalimat 2 tahap, NER, sentimen entitas, aspek multi-label) + baseline TF-IDF/SVM & IndoBERT-lite; kalibrasi + agregator artikel; ekspor ke **ONNX INT8** & unggah ke HF Hub; integrasi model ke FastAPI; bangun frontend inti (login, input URL/teks, halaman hasil sentimen + entitas + aspek, halaman bayar QRIS + tombol WA, halaman admin, S&K) | Model ONNX di Hub, integrasi end-to-end lokal |
| **11–13** | Deploy Gratis & Uji Fase 1 | Deploy backend ke **HF Space (Docker)**, frontend ke **Cloudflare Pages/Netlify**; uji latensi & RAM nyata di CPU Basic (aktifkan fallback lite/SVM jika berat); jalankan unit test, API test, SSRF test, dan simulasi pembayaran QRIS + approval admin; lengkapi artefak minimum kuliah (M1–M4, M9) | **Fase 1 live publik (Rp0) & teruji** |
| **14** | **Gerbang Keputusan** | Evaluasi kondisi proyek dengan checklist [17.2](#172-checklist-gerbang-keputusan-hari-ke-14) → putuskan **Berhenti di Fase 1** atau **Lanjut Fase 2** | Keputusan tertulis tim |

### 17.2 Checklist Gerbang Keputusan (Hari ke-14)

Sebelum mengambil fitur apa pun dari Backlog Bagian 16, pastikan **semua syarat berikut hijau**:

- [ ] Seluruh 10 fitur inti (F1–F10) berjalan di URL publik tanpa error fatal.
- [ ] Waktu analisis rata-rata untuk artikel 20–30 kalimat di HF Space dapat diterima (target < 10–15 detik saat *warm*) dan RAM stabil tanpa OOM.
- [ ] Alur 3 kredit gratis → habis → pesan QRIS → konfirmasi WA → setujui di admin → kredit masuk sudah diuji nyata.
- [ ] Validasi URL 8 lapis + anti-SSRF + fallback input teks lulus test.
- [ ] Evaluasi model pada test set berita (sentimen, entitas, aspek) sudah menghasilkan angka dan perbandingan baseline.
- [ ] Tidak ada bug kritis pada keamanan (API key ter-hash, rahasia tidak bocor, tidak ada *race condition* kredit).

**Keputusan setelah checklist:**

| Kondisi | Langkah Hari 15–21 |
|---|---|
| **Ada syarat yang belum hijau** | Tahan dulu fitur baru. Gunakan hari 15–18 untuk menstabilkan Fase 1 + artefak wajib kuliah (M1–M4), hari 19–21 untuk UAT dan laporan. |
| **Semua hijau, ingin aman (paket ringan)** | Ambil fitur murah berdampak besar: **M5** (wordcloud/top kata/n-gram), **M7** (distribusi), **S1–S3** (highlight, flow, judul vs isi), **S4** (explainability LR), **S7** (demo tanpa login), **S8** (riwayat), lalu fokus pengujian & UAT. |
| **Semua hijau, tim cepat & mitra siap (paket lengkap)** | Tambahkan **S10** (Dashboard Mitra), **S11** (batch + webhook), **S12** (Developer Portal), **S16** (peringatan domain/keyakinan), dan **C1** (perbandingan portal) atau **C8** (Google Sheets). |

> [!NOTE]
> Jika tenggat kuliah Anda hanya **14 hari total**, maka **Hari 14 adalah akhir proyek**: selesaikan Fase 1 + artefak minimum kuliah (M1–M4, M9) saja, dan tulis backlog Bagian 16 sebagai *roadmap* pengembangan lanjutan di laporan.

---

## 18. Referensi Tambahan

Melengkapi daftar referensi pada [jawaban-analisis-lanjutan-pjbl.md](jawaban-analisis-lanjutan-pjbl.md) (Bagian 14):

1. Du, J., Grave, E., Gunel, B., Chaudhary, V., Celebi, O., Auli, M., Stoyanov, V., & Conneau, A. (2021). Self-training Improves Pre-training for Natural Language Understanding. *Proceedings of NAACL-HLT 2021*, 5408–5418.
2. Hoesen, D., & Purwarianti, A. (2018). Investigating Bi-LSTM and CRF with POS Tag Embedding for Indonesian Named Entity Tagger. *Proceedings of IALP 2018* (sumber dataset NERP pada IndoNLU).
3. Monroe, B. L., Colaresi, M. P., & Quinn, K. M. (2008). Fightin' Words: Lexical Feature Selection and Evaluation for Identifying the Content of Political Conflict. *Political Analysis*, 16(4), 372–403.
4. Saeidi, M., Bouchard, G., Liakata, M., & Riedel, S. (2016). SentiHood: Targeted Aspect Based Sentiment Analysis Dataset for Urban Neighbourhoods. *Proceedings of COLING 2016*, 1546–1556.
5. Saif, H., Fernández, M., He, Y., & Alani, H. (2014). On Stopwords, Filtering and Data Sparsity for Sentiment Analysis of Twitter. *Proceedings of LREC 2014*, 810–817.
6. Sun, C., Huang, L., & Qiu, X. (2019). Utilizing BERT for Aspect-Based Sentiment Analysis via Constructing Auxiliary Sentence. *Proceedings of NAACL-HLT 2019*, 380–385.

Sumber kebijakan & dokumentasi platform (cek ketentuan terbaru sebelum deploy karena kuota gratis dapat berubah sewaktu-waktu):
- Bank Indonesia: ketentuan MDR QRIS 0% untuk Usaha Mikro (UMI) transaksi sampai Rp500.000.
- Hugging Face Spaces (spesifikasi *CPU Basic* gratis, Docker SDK, duplikasi Space).
- Cloudflare Pages & Netlify (ketentuan penggunaan komersial pada paket gratis).
- Vercel (ketentuan non-komersial paket Hobby).
- Supabase & Neon (batas paket gratis PostgreSQL, kebijakan jeda/skala-ke-nol).
- Kaggle Notebooks (kuota GPU mingguan) & Azure for Students (kredit mahasiswa tanpa kartu kredit).

---

## 19. Langkah Berikutnya

**Urutan aksi segera (mulai hari ini):**

1. **Tetapkan daftar 10 fitur inti (Fase 1)** bersama tim dan pastikan semua anggota sepakat tidak menambah fitur lain sebelum Gerbang Keputusan Hari ke-14.
2. **Siapkan akun layanan gratis (Rp0)**: GitHub, Hugging Face (Model Hub + Space), Supabase (atau Neon), Cloudflare Pages (atau Netlify), dan Kaggle (verifikasi nomor ponsel untuk membuka kuota GPU).
3. **Siapkan QRIS usaha mikro & nomor WA admin**, lalu tulis SOP verifikasi mutasi untuk anggota tim yang bergiliran menjadi admin.
4. **Uji kelayakan teknis lebih awal (*spike* 1 hari)**: ekspor satu model `indobert-base-p1` dan satu `indobert-lite-base-p1` ke **ONNX INT8**, jalankan di Hugging Face Space CPU Basic gratis, dan ukur RAM + waktu inferensi untuk 30 kalimat. Hasil ini menentukan apakah Fase 1 memakai 4 model *base* atau kombinasi *base* + *lite*.
5. **Mulai anotasi di hari ke-3**: gabungkan Panduan Anotasi Tugas 1 & 2 (dari dokumen sebelumnya) dengan **Tugas 3 Aspek** ([4.7](#47-tambahan-panduan-anotasi-tugas-3-aspek)) dan lakukan putaran kalibrasi 100 kalimat.
6. **Konfirmasikan ke dosen** perubahan pembayaran (QRIS manual + WA) dan penggunaan hosting gratis beserta catatan *cold start*, serta konfirmasikan bahwa seluruh artefak 6 mata kuliah tetap terpenuhi.

---

*Dokumen ini adalah pembaruan versi 3 (tanpa anggaran) dari [analisis-ide-proyek-pjbl.md](analisis-ide-proyek-pjbl.md) dan [jawaban-analisis-lanjutan-pjbl.md](jawaban-analisis-lanjutan-pjbl.md). Batasan paket gratis layanan cloud dapat berubah sewaktu-waktu; periksa halaman harga resmi masing-masing penyedia sebelum implementasi.*

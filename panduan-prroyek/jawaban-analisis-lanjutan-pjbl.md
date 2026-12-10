# Jawaban & Analisis Lanjutan Proyek PjBL

## Sistem Analisis Sentimen Pemberitaan pada Portal Berita Online Indonesia

> Dokumen ini adalah lanjutan dari [analisis-ide-proyek-pjbl.md](analisis-ide-proyek-pjbl.md). Isinya menjawab 9 pertanyaan tim, membahas kelayakan setiap poin di Bagian 17, menanggapi jawaban atas Bagian 19, lalu memperbarui keputusan desain, rencana kerja, dan **Panduan Anotasi** resmi proyek.

---

## Daftar Isi

0. [Ringkasan Jawaban Cepat](#0-ringkasan-jawaban-cepat)
1. [Rekap Keputusan Proyek (Versi Terbaru)](#1-rekap-keputusan-proyek-versi-terbaru)
2. [Jawaban 1 — Model & Algoritma](#2-jawaban-1--model--algoritma)
3. [Jawaban 2 — Payment Gateway Sungguhan (Midtrans)](#3-jawaban-2--payment-gateway-sungguhan-midtrans)
4. [Jawaban 3 — Perbaikan Alur & Penanganan URL Tidak Valid](#4-jawaban-3--perbaikan-alur--penanganan-url-tidak-valid)
5. [Jawaban 4 — Apakah Dataset Harus Dibuat Manual?](#5-jawaban-4--apakah-dataset-harus-dibuat-manual)
6. [Jawaban 5 — Apakah Portal Berita Harus Dibatasi?](#6-jawaban-5--apakah-portal-berita-harus-dibatasi)
7. [Jawaban 6 — Layanan B2B & Saran Mitra](#7-jawaban-6--layanan-b2b--saran-mitra)
8. [Jawaban 7 — Cara Menentukan Sentimen Sebuah Berita & Dasar Ilmiahnya](#8-jawaban-7--cara-menentukan-sentimen-sebuah-berita--dasar-ilmiahnya)
9. [Jawaban 8 — Panduan Anotasi Resmi (Polaritas Isi + Sentimen Entitas)](#9-jawaban-8--panduan-anotasi-resmi-polaritas-isi--sentimen-entitas)
10. [Jawaban 9 — Apakah Domain Berita Harus Dibatasi?](#10-jawaban-9--apakah-domain-berita-harus-dibatasi)
11. [Kelayakan Implementasi Bagian 17](#11-kelayakan-implementasi-bagian-17)
12. [Tanggapan atas Jawaban Bagian 19](#12-tanggapan-atas-jawaban-bagian-19)
13. [Dampak ke Scope & Rencana Waktu](#13-dampak-ke-scope--rencana-waktu)
14. [Referensi](#14-referensi)
15. [Langkah Berikutnya](#15-langkah-berikutnya)

---

## 0. Ringkasan Jawaban Cepat

| No | Pertanyaan | Jawaban Singkat |
|---|---|---|
| 1 | Model/algoritma apa? Harus lebih dari satu? | **Ya, praktis harus lebih dari satu**, karena sistem punya banyak tugas berbeda dan klaim "model bagus" butuh pembanding. **Model inti: IndoBERT-base-p1 di-fine-tune 2 tahap** (SmSA → data berita). **Baseline & fallback: TF-IDF + Logistic Regression.** Pendukung: trafilatura, NER IndoBERT, TextRank, YAKE, MinHash, token bucket, dll. Lihat [Bagian 2](#2-jawaban-1--model--algoritma). |
| 2 | Midtrans sungguhan, mungkin? | **Mungkin.** Midtrans menerima merchant **perorangan** (KTP, NPWP, rekening atas nama yang sama, website aktif yang menampilkan produk & harga). Review sekitar 1–3 hari kerja untuk QRIS/e-wallet/VA. Konsekuensinya: harus ada halaman legal, verifikasi webhook yang benar, rekonsiliasi, dan kebijakan refund. Lihat [Bagian 3](#3-jawaban-2--payment-gateway-sungguhan-midtrans). |
| 3 | Saran perbaikan alur? Cara menangani URL tidak valid? | Ada 10 perbaikan, terutama **validasi berlapis**, **pratinjau ekstraksi**, **kredit ditahan dulu lalu dipotong hanya jika sukses**, **proses asinkron + progres**, dan **fallback input teks**. Penanganan URL **sangat memungkinkan** dengan 8 lapis pemeriksaan dan katalog kode error. Lihat [Bagian 4](#4-jawaban-3--perbaikan-alur--penanganan-url-tidak-valid). |
| 4 | Dataset harus dibuat manual dari nol? | **Tidak.** Pakai korpus berita yang sudah ada + dataset publik berlabel, lalu **pre-labeling otomatis** (model + leksikon + LLM) dan **manusia hanya memverifikasi**. Yang **wajib** dilabel manusia: test set berita dan sampel artikel untuk validasi agregasi. Lihat [Bagian 5](#5-jawaban-4--apakah-dataset-harus-dibuat-manual). |
| 5 | Portal dibatasi atau scraping semua portal? | **Input tidak dibatasi, dukungan dibuat bertingkat.** Ekstraksi *on-demand* untuk URL apa pun bisa dilakukan dengan ekstraktor generik. Parser khusus hanya untuk 8–10 portal besar. **Crawling massal semua portal tidak disarankan.** Lihat [Bagian 6](#6-jawaban-5--apakah-portal-berita-harus-dibatasi). |
| 6 | Bagaimana layanan B2B? | Tiga kanal: **Partner API**, **Dashboard Mitra tanpa coding** (unggah daftar URL/CSV, laporan, ekspor), dan **laporan/alert berkala**. Disertai onboarding *by approval*, kunci API test/live, kuota, webhook bertanda tangan, dan paket prabayar via Midtrans. Lihat [Bagian 7](#7-jawaban-6--layanan-b2b--saran-mitra). |
| 7 | Agregasi kalimat → artikel, ada dasar ilmiahnya? | **Ada dan umum dipakai** (*fine-to-coarse sentiment*, *hierarchical models*, *multiple instance learning*, korpus berita berlapis seperti SentiNews). Namun **bobot judul/lead adalah heuristik** yang wajib dituning dan divalidasi. Rata-rata probabilitas biasa punya kelemahan (kalah oleh kalimat netral), jadi direkomendasikan **net tone tertimbang + ambang netral**. Lihat [Bagian 8](#8-jawaban-7--cara-menentukan-sentimen-sebuah-berita--dasar-ilmiahnya). |
| 8 | Polaritas isi (b) sebagai definisi, entitas (c) sebagai fitur tambahan | **Disetujui.** Panduan Anotasi lengkap ada di [Bagian 9](#9-jawaban-8--panduan-anotasi-resmi-polaritas-isi--sentimen-entitas), berisi definisi, 20 aturan, pohon keputusan, 40 contoh, prosedur kalibrasi, dan panduan khusus sentimen entitas. |
| 9 | Domain berita dibatasi? | **Input tidak dibatasi**, tetapi **klaim kualitas dibatasi** pada kategori yang tercakup dataset. Beberapa jenis konten diberi **peringatan** (opini, advertorial, hiburan) atau **ditolak** (video/galeri/live report). Lihat [Bagian 10](#10-jawaban-9--apakah-domain-berita-harus-dibatasi). |
| 17 | Semua saran di Bagian 17 bisa diterapkan? | **Secara teknis semuanya bisa**, tetapi **tidak semuanya muat** dalam 14/21 hari. 7 poin masuk scope, 3 poin versi sederhana, 3 poin menjadi *future work*. Lihat [Bagian 11](#11-kelayakan-implementasi-bagian-17). |

---

## 1. Rekap Keputusan Proyek (Versi Terbaru)

Berdasarkan jawaban tim, berikut keputusan yang **dikunci** dan menggantikan rekomendasi di dokumen sebelumnya jika berbeda.

| Aspek | Keputusan Sebelumnya | **Keputusan Sekarang** | Dampak Utama |
|---|---|---|---|
| Pembayaran | Sandbox | **Midtrans Production (uang sungguhan)**, sandbox tetap dipakai untuk staging & pengujian | Wajib halaman legal, aktivasi akun sejak awal, rekonsiliasi, admin dashboard |
| Definisi sentimen utama | Rekomendasi (b) | **(b) Polaritas isi kalimat** | Panduan Anotasi di Bagian 9 |
| Fitur sentimen tambahan | Opsional | **(c) Sentimen terhadap entitas** menjadi fitur **Should** | Tambahan anotasi pasangan (kalimat, entitas) + model kedua |
| Model | Bebas | **IndoBERT fine-tuned (utama) + TF-IDF/LR (baseline & fallback)** | Eksperimen perbandingan wajib |
| Dataset | Bebas | **Hybrid**: publik + korpus berita + pre-labeling + verifikasi manusia | Anotasi dimulai hari ke-2/3 |
| Dokumen per mata kuliah | Belum ada | **Mengikuti paket dokumen standar yang diusulkan** di [12.3](#123-pertanyaan-6--standar-dokumen-belum-ada-ketentuan) | Bisa diajukan ke dosen untuk disetujui |
| Deployment | Belum pasti | **Wajib publik** dengan domain sendiri dan HTTPS | VPS diperlukan; HF Spaces tidak cocok untuk webhook pembayaran |
| Durasi | 14 atau 21 hari | **Sangat disarankan 21 hari** karena scope bertambah (pembayaran nyata + sentimen entitas) | Lihat [Bagian 13](#13-dampak-ke-scope--rencana-waktu) |

---

## 2. Jawaban 1 — Model & Algoritma

### 2.1 Apakah harus menggunakan lebih dari 1 algoritma?

**Jawaban: ya, secara praktis harus.** Alasannya bukan karena "makin banyak makin bagus", melainkan karena empat hal berikut:

1. **Sistem terdiri dari banyak tugas yang berbeda jenis.** Mengambil teks dari HTML, memecah kalimat, mengklasifikasikan sentimen, mendeteksi nama tokoh, meringkas, dan membatasi request adalah masalah yang berbeda dan masing-masing butuh algoritmanya sendiri.
2. **Klaim ilmiah butuh pembanding.** Pernyataan "IndoBERT memberikan F1 0,85" baru bermakna jika dibandingkan dengan baseline sederhana. Tanpa baseline, dosen Pengenalan Pola tidak bisa menilai apakah model kompleks memang diperlukan.
3. **Sistem produksi butuh cadangan (*fallback*).** Jika server penuh atau model besar gagal dimuat, model ringan tetap bisa melayani.
4. **Penilaian mata kuliah.** Pengenalan Pola menilai **perbandingan classifier**, sedangkan Analisis Algoritma menilai **perbandingan algoritma alternatif** beserta kompleksitasnya.

Namun **tidak perlu *ensemble* di produksi** (menjalankan banyak model sekaligus lalu menggabungkan suaranya). Cara itu menggandakan biaya inferensi dengan peningkatan akurasi yang biasanya kecil. Cukup **satu model utama + satu model cadangan**.

Algoritma dalam proyek ini bisa dibagi menjadi tiga kelompok:

```mermaid
flowchart TD
    A["Algoritma dalam Sistem"] --> B["Model Machine Learning yang dilatih"]
    A --> C["Algoritma NLP non-ML"]
    A --> D["Algoritma Sistem dan Infrastruktur"]
    B --> B1["Klasifikasi sentimen kalimat: IndoBERT, TF-IDF + LR"]
    B --> B2["Sentimen entitas: IndoBERT sentence-pair"]
    B --> B3["NER: IndoBERT token classification"]
    C --> C1["Ekstraksi konten: trafilatura"]
    C --> C2["Segmentasi kalimat, stopword, stemming"]
    C --> C3["Agregasi sentimen, Top-k heap, n-gram, TextRank, YAKE"]
    D --> D1["Rate limiting: token bucket"]
    D --> D2["Cache: hash SHA-256"]
    D --> D3["Deduplikasi: MinHash LSH"]
```

### 2.2 Peta algoritma per tahap pipeline (beserta fungsi masing-masing)

| No | Tahap | Fungsi | **Rekomendasi** | Pembanding / Alternatif | Alasan Pemilihan |
|---|---|---|---|---|---|
| 1 | Deteksi halaman artikel | Memastikan URL benar-benar berisi artikel berita, bukan beranda/indeks/video | **Skoring berbasis aturan** (JSON-LD `NewsArticle`, `og:type`, tanggal terbit, panjang teks) | Logistic Regression dengan fitur yang sama (opsional) | Cepat, transparan, mudah diuji; versi LR bisa jadi materi Pengenalan Pola |
| 2 | Ekstraksi konten | Mengambil judul, isi, tanggal, penulis dari HTML | **trafilatura** + parser khusus untuk 8–10 portal | newspaper4k, readability-lxml | trafilatura unggul pada evaluasi ekstraksi teks web (Barbaresi, 2021) dan sudah menyediakan ekstraksi metadata |
| 3 | Deteksi bahasa | Menolak artikel non-Indonesia | **lingua-py** atau **fastText lid.176** | langdetect | Akurat untuk teks pendek-menengah, berjalan offline |
| 4 | Segmentasi kalimat | Memecah artikel menjadi unit analisis | **Rule-based + daftar singkatan Indonesia** | NLTK Punkt (dilatih ulang), Stanza | Penulisan angka Indonesia (`1.500`, `Rp2,5 triliun`) dan singkatan (`dr.`, `H.`, `No.`) sering membuat splitter bawaan salah potong |
| 5 | Preprocessing | Normalisasi, stopword, stemming (untuk model klasik & visualisasi) | **Hash map + set + Sastrawi dengan memoization** | List linear, Sastrawi tanpa cache | Bahan perbandingan kompleksitas O(1) vs O(m) dan efek cache |
| 6 | **Klasifikasi sentimen kalimat (inti)** | Memberi label positif/negatif/netral per kalimat | **IndoBERT-base-p1 fine-tuned 2 tahap** | NusaBERT-base, IndoBERT-lite, XLM-R-base, TF-IDF + LR/SVM/NB, leksikon InSet, LLM *zero-shot* | Lihat [2.3](#23-rekomendasi-model-inti-dan-alasannya) |
| 7 | Kalibrasi keyakinan | Membuat angka "78% yakin" benar-benar bermakna | **Temperature scaling** (Guo dkk., 2017) | Platt scaling, isotonic | Model transformer cenderung terlalu yakin (*overconfident*); kalibrasi hanya butuh 1 parameter yang dituning di data validasi |
| 8 | Agregasi kalimat → artikel | Menentukan label artikel | **Net tone tertimbang + ambang netral** | Majority vote, rata-rata probabilitas, agregator terlatih (LR) | Lihat [Bagian 8](#8-jawaban-7--cara-menentukan-sentimen-sebuah-berita--dasar-ilmiahnya) |
| 9 | Top kata & n-gram | Top 15 kata, bigram, trigram per kelas | **`Counter` + min-heap (`heapq.nlargest`)** | Full sort | O(V log k) vs O(V log V) |
| 10 | Kata kunci | Ringkasan topik artikel | **YAKE** (tanpa pelatihan) | TF-IDF terhadap korpus, KeyBERT | Bekerja per dokumen tanpa korpus besar, ringan |
| 11 | NER | Mendeteksi tokoh (PER), organisasi (ORG), lokasi (LOC) | **IndoBERT token classification** (fine-tune pada NERGrit/NERP IndoNLU) atau model NER siap pakai di Hugging Face | Gazetteer + aturan | Dasar fitur sentimen entitas |
| 12 | Normalisasi alias entitas | Menyatukan "Jokowi", "Joko Widodo", "Presiden Joko Widodo" | **Pencocokan token + Jaro-Winkler + kamus alias** | Exact match | Tanpa ini satu tokoh terpecah menjadi beberapa entitas |
| 13 | **Sentimen entitas (c)** | Sentimen kalimat terhadap entitas tertentu | **IndoBERT sentence-pair** (`kalimat [SEP] entitas`) | Baseline: entitas mewarisi label kalimat | Satu kalimat bisa positif bagi satu entitas dan negatif bagi entitas lain |
| 14 | Ringkasan | 3 kalimat inti | **TextRank** (Mihalcea & Tarau, 2004) | Lead-3 | Bahan perbandingan O(s²) vs O(1) |
| 15 | Explainability | Kata/kalimat paling berpengaruh | **Koefisien LR** (cepat) + **Integrated Gradients/occlusion** untuk IndoBERT (dihitung saat diminta saja) | LIME, SHAP | Penjelasan IndoBERT mahal, jadi tidak dihitung otomatis untuk semua kalimat |
| 16 | Deduplikasi data & berita sindikasi | Mencegah kalimat yang sama masuk train dan test | **MinHash + LSH** | Hash persis | Berita Antara banyak dikutip ulang portal lain; tanpa dedup terjadi kebocoran data (*data leakage*) |
| 17 | Pemilihan data untuk dianotasi | Memilih kalimat yang paling informatif untuk dilabeli | **Active learning – uncertainty sampling** (entropi) | Random sampling | Label lebih sedikit untuk akurasi yang sama (Settles, 2009) |
| 18 | Rate limiting | Membatasi request per API key | **Token bucket** atau **sliding window counter** di Redis | Fixed window, sliding log | O(1), tahan *burst* |
| 19 | Cache hasil | Menghindari analisis ulang URL yang sama | **SHA-256 dari URL kanonik** | – | O(1) lookup |

### 2.3 Rekomendasi model inti dan alasannya

**Rekomendasi: `indobenchmark/indobert-base-p1` yang di-fine-tune dua tahap.**

| Alasan | Penjelasan |
|---|---|
| Data pralatih cocok dengan domain | IndoBERT dilatih pada korpus Indo4B (Wilie dkk., 2020) yang mencakup artikel berita Indonesia, sehingga lebih cocok untuk bahasa formal berita dibanding model yang dilatih dari media sosial (misalnya IndoBERTweet). |
| Ukuran pas | Sekitar 124,5 juta parameter. Fine-tuning muat di GPU T4 Colab/Kaggle, dan inferensi di CPU masih wajar jika diekspor ke ONNX dan dikuantisasi INT8. |
| Panjang input cocok untuk level kalimat | Arsitektur mendukung hingga 512 token, dan fase pralatih *p1* (panjang sekuens 128 token) sangat memadai karena analisis dilakukan per kalimat (rata-rata 20–40 token). Bisa juga dibandingkan dengan `indobert-base-p2` jika diperlukan. |
| Ekosistem matang | Banyak tutorial, contoh fine-tuning, dan model turunan untuk perbandingan. |
| Bisa diperbandingkan secara adil | Mudah dibandingkan dengan NusaBERT (Wongso dkk., 2024) yang merupakan kelanjutan pralatih IndoBERT, serta XLM-R sebagai baseline multibahasa. |

**Strategi fine-tuning 2 tahap:**

```mermaid
flowchart LR
    A["IndoBERT-base-p1 pralatih"] --> B["Tahap 1: fine-tune pada SmSA + NusaX-ID"]
    B --> C["Model sentimen umum"]
    C --> D["Tahap 2: fine-tune lanjutan pada kalimat berita berlabel"]
    D --> E["Model sentimen berita"]
    E --> F["Kalibrasi temperature scaling"]
    F --> G["Ekspor ONNX + kuantisasi INT8"]
```

Tahap 1 memberi model "pemahaman sentimen" umum dari data yang banyak. Tahap 2 menyesuaikannya ke gaya bahasa berita dan ke definisi **polaritas isi** yang Anda pilih. Pendekatan transfer bertahap seperti ini umum dipakai. Jika waktu tersisa, opsi lanjutan adalah *domain-adaptive pretraining* (melanjutkan pralatih MLM pada korpus berita) seperti dalam Gururangan dkk. (2020), tetapi ini **opsional** karena butuh GPU lebih lama.

**Mengapa bukan model besar atau LLM sebagai model utama?**

| Opsi | Alasan Tidak Dijadikan Model Utama | Tetap Dipakai Untuk |
|---|---|---|
| IndoBERT-large / XLM-R-large | Inferensi 3× lebih lambat dan butuh RAM lebih besar di VPS | Tidak dipakai |
| LLM via API (Gemini/GPT, dll.) | Ada biaya per request (memotong margin bisnis), latensi tinggi, hasil bisa berubah antar-panggilan, teks berita dikirim ke pihak ketiga, dan bukan "model buatan sendiri" yang dinilai di Pengenalan Pola | **Pre-labeler** dataset dan **baseline zero-shot** di tabel perbandingan |

**Model baseline & fallback: TF-IDF + Logistic Regression.**

- Fitur: TF-IDF kata 1–2 gram (opsional ditambah karakter 3–5 gram untuk ketahanan terhadap salah ketik).
- Logistic Regression dipilih sebagai fallback karena **menghasilkan probabilitas** dan **koefisiennya bisa langsung dipakai untuk explainability**.
- Linear SVM sering sedikit lebih akurat, tetapi tidak menghasilkan probabilitas. Jika SVM menang, bungkus dengan `CalibratedClassifierCV`.
- Model ini juga dipakai untuk **tier Sandbox** Partner API.

### 2.4 Desain eksperimen (untuk laporan Pengenalan Pola)

**Matriks eksperimen** (setiap sel dievaluasi pada dua test set: test SmSA dan **test set berita buatan sendiri**):

| Model \ Data Latih | (A) SmSA saja | (B) Berita saja | (C) SmSA + Berita digabung | (D) Bertahap: SmSA → Berita |
|---|---|---|---|---|
| Leksikon InSet (tanpa latih) | – | – | – | – |
| TF-IDF + Multinomial NB | ✓ | ✓ | ✓ | – |
| TF-IDF + Logistic Regression | ✓ | ✓ | ✓ | – |
| TF-IDF + Linear SVM | ✓ | ✓ | ✓ | – |
| IndoBERT-lite | ✓ | – | ✓ | ✓ |
| **IndoBERT-base-p1** | ✓ | ✓ | ✓ | ✓ |
| NusaBERT-base | ✓ | – | – | ✓ |
| LLM zero-shot (prompt + panduan anotasi) | – | – | – | – |

Hasil yang diharapkan dari matriks ini sekaligus menjadi temuan laporan: (1) seberapa besar penurunan performa akibat **domain mismatch** (kolom A pada test berita), dan (2) seberapa besar perbaikan dari data berita sendiri.

**Metodologi evaluasi:**

- Metrik utama **F1-macro**, ditambah presisi/recall per kelas dan confusion matrix.
- Interval kepercayaan 95% dengan **bootstrap** pada test set.
- Uji signifikansi antar-dua model terbaik dengan **McNemar's test** (Dietterich, 1998), sehingga klaim "model A lebih baik dari B" punya dasar statistik.
- **Latensi inferensi** (ms/kalimat di CPU) dan ukuran model dicatat sebagai kriteria pemilihan model produksi, bukan hanya akurasi.
- **Expected Calibration Error (ECE)** sebelum dan sesudah temperature scaling.
- **Behavioral test (CheckList)**: MFT, Invariance, Directional (Ribeiro dkk., 2020).

**Kriteria pemilihan model produksi:** F1-macro tertinggi pada **test set berita**, dengan syarat latensi p95 di CPU < 50 ms/kalimat (setelah ONNX). Jika dua model berbeda tidak signifikan, pilih yang lebih ringan.

---

## 3. Jawaban 2 — Payment Gateway Sungguhan (Midtrans)

### 3.1 Jawaban: memungkinkan

Midtrans menyediakan aktivasi akun **Production** untuk tipe bisnis **Perorangan/Individu**, sehingga **tidak wajib berbadan hukum** (PT/CV). Garis besar syaratnya (selalu cek ulang di dashboard Midtrans saat mendaftar karena syarat dapat berubah):

| Syarat | Keterangan |
|---|---|
| KTP pemilik | Foto jelas, tidak terpotong |
| NPWP pribadi | Atas nama pemilik |
| Rekening bank | Nama pemilik rekening **harus sama** dengan nama di KTP/NPWP |
| Website aktif | Bisa diakses publik dan **menampilkan produk/jasa beserta harganya dengan jelas** |
| Kuesioner profil bisnis | Diisi lengkap dan jujur (jenis produk: layanan digital/SaaS analisis teks) |
| Lama review | Sekitar **1–3 hari kerja** untuk QRIS, e-wallet, dan Virtual Account. Kartu kredit butuh review lebih lama (sekitar 10 hari kerja), jadi **jangan ajukan kartu kredit** untuk proyek ini. |

### 3.2 Konsekuensi yang harus disadari tim

> [!WARNING]
> Pembayaran sungguhan berarti **uang pelanggan sungguhan**. Ini bukan lagi sekadar fitur, tetapi tanggung jawab hukum dan etis.

| Konsekuensi | Penjelasan | Tindakan |
|---|---|---|
| Pemilik akun bertanggung jawab | Dana masuk ke rekening pribadi satu anggota tim | Sepakati secara tertulis di tim siapa pemilik akun, bagaimana dana dikelola, dan **informasikan ke dosen** |
| Kewajiban layanan | Pembeli berhak mendapatkan apa yang dibayar | Kredit harus benar-benar masuk; sediakan kontak dukungan (email/WhatsApp) |
| Kebijakan refund | Pengguna bisa komplain jika analisis gagal | Halaman **Kebijakan Refund** yang jelas (misal: kredit dikembalikan otomatis jika analisis gagal; refund uang hanya jika kredit belum terpakai dalam 7 hari) |
| Biaya transaksi (MDR) | Setiap metode punya biaya yang ditanggung merchant (persentase untuk QRIS/e-wallet, biaya tetap untuk VA) | Masukkan biaya ke harga paket; cek tabel harga resmi Midtrans |
| Pajak | Pendapatan masuk ke penghasilan pemilik akun | Skala proyek kuliah biasanya kecil, tetapi tetap catat semua transaksi |
| Keberlangsungan setelah PjBL | Jika sistem dimatikan, kredit yang sudah dibeli hangus | Tulis di S&K: masa berlaku kredit, dan rencana penutupan layanan (pemberitahuan minimal 30 hari) |
| Keamanan | Server key bocor = orang lain bisa membuat transaksi atas nama Anda | Server key hanya di environment variable server, tidak pernah di repo atau frontend |

### 3.3 Halaman wajib di website sebelum mengajukan aktivasi

1. **Beranda** dengan deskripsi layanan yang jelas.
2. **Harga** (paket kredit web + tier Partner API, dalam Rupiah).
3. **Syarat & Ketentuan** (termasuk masa berlaku kredit dan larangan penyalahgunaan).
4. **Kebijakan Privasi** (data apa yang disimpan; mengacu prinsip UU PDP No. 27 Tahun 2022).
5. **Kebijakan Refund**.
6. **Kontak** (email, nomor telepon/WhatsApp, alamat korespondensi).
7. **Tentang Kami** (tim, institusi, tujuan proyek).

> [!IMPORTANT]
> Karena aktivasi butuh website yang **sudah live**, deploy versi awal (landing page + halaman harga + halaman legal) harus dilakukan **paling lambat hari ke-7 s.d. ke-10**, lalu ajukan aktivasi segera. Jangan menunggu sistem selesai.

### 3.4 Arsitektur environment

```mermaid
flowchart LR
    subgraph Staging["Staging: staging.domainanda.id"]
        S1["Backend staging"] --> S2["Midtrans Sandbox"]
    end
    subgraph Prod["Production: domainanda.id"]
        P1["Backend production"] --> P2["Midtrans Production"]
    end
    CI["GitHub Actions"] -->|"test otomatis pakai sandbox"| Staging
    CI -->|"deploy setelah lolos test"| Prod
```

- Variabel lingkungan: `MIDTRANS_IS_PRODUCTION`, `MIDTRANS_SERVER_KEY`, `MIDTRANS_CLIENT_KEY` berbeda per environment.
- **Semua pengujian otomatis dan demo teknis memakai sandbox.** Production hanya untuk transaksi nyata.

### 3.5 Alur pembayaran nyata yang aman

```mermaid
sequenceDiagram
    participant U as Pengguna
    participant FE as Web
    participant BE as Backend
    participant MT as Midtrans
    participant DB as PostgreSQL

    U->>FE: Pilih paket
    FE->>BE: POST /payments/checkout {plan_id}
    BE->>DB: Ambil harga dari tabel plans, buat payment status CREATED
    BE->>MT: Buat transaksi Snap (order_id unik, gross_amount dari DB)
    MT-->>BE: snap_token
    BE-->>FE: snap_token
    U->>MT: Bayar via QRIS / VA / e-wallet
    MT->>BE: HTTP Notification (webhook)
    BE->>BE: Verifikasi signature_key SHA-512
    BE->>MT: GET status transaksi (verifikasi ganda)
    BE->>DB: Transaksi atomik + kunci baris: update status, tambah kredit (idempoten)
    BE-->>MT: 200 OK
    FE->>BE: Polling GET /payments/{order_id}
    BE-->>FE: Status PAID + saldo baru
```

**Aturan keamanan yang tidak boleh dilanggar:**

1. **Harga selalu diambil dari database di server**, tidak pernah dari request frontend.
2. **Halaman redirect "finish" bukan bukti pembayaran.** Kredit hanya ditambahkan dari webhook yang terverifikasi.
3. Verifikasi `signature_key = SHA512(order_id + status_code + gross_amount + server_key)`, bandingkan dengan `hmac.compare_digest`.
4. **Verifikasi ganda** dengan memanggil API status Midtrans (melindungi dari payload palsu yang kebetulan lolos).
5. **Idempotensi**: webhook bisa dikirim lebih dari sekali; status `PAID` tidak boleh menambah kredit dua kali.
6. Cocokkan `gross_amount` dari Midtrans dengan harga di database.
7. Set **expiry** transaksi (misal 60 menit) agar tidak ada transaksi menggantung.

**Pemetaan status Midtrans ke status internal:**

| Status Midtrans (`transaction_status`) | Status Internal | Aksi |
|---|---|---|
| `pending` | `PENDING` | Tunggu |
| `settlement` | `PAID` | Tambah kredit / aktifkan paket |
| `capture` + `fraud_status = accept` | `PAID` | Hanya untuk kartu (tidak dipakai) |
| `deny`, `cancel`, `expire`, `failure` | `FAILED` | Tidak ada kredit |
| `refund`, `partial_refund` | `REFUNDED` | Tarik kembali kredit yang belum terpakai |

```mermaid
stateDiagram-v2
    [*] --> CREATED
    CREATED --> PENDING: pembayaran dibuat
    PENDING --> PAID: settlement
    PENDING --> FAILED: expire, cancel, deny
    PAID --> REFUNDED: refund
    PAID --> [*]
    FAILED --> [*]
    REFUNDED --> [*]
```

**Sketsa handler webhook (FastAPI):**

```python
from decimal import Decimal, InvalidOperation
import hashlib, hmac

@router.post("/webhooks/midtrans")
async def midtrans_webhook(payload: dict, db: Session = Depends(get_db)):
    raw = f'{payload["order_id"]}{payload["status_code"]}{payload["gross_amount"]}{settings.MIDTRANS_SERVER_KEY}'
    expected = hashlib.sha512(raw.encode()).hexdigest()
    if not hmac.compare_digest(expected, payload.get("signature_key", "")):
        raise HTTPException(status_code=403, detail="invalid signature")

    status = await midtrans_client.get_status(payload["order_id"])  # verifikasi ganda

    with db.begin():
        payment = (db.query(Payment)
                     .filter_by(order_id=payload["order_id"])
                     .with_for_update()          # kunci baris, cegah race condition
                     .one_or_none())
        if payment is None:
            raise HTTPException(status_code=404, detail="payment not found")
        try:
            gross_amount = Decimal(str(status["gross_amount"]))
        except (InvalidOperation, KeyError):
            raise HTTPException(status_code=400, detail="invalid gross_amount")
        if gross_amount != Decimal(payment.amount):
            raise HTTPException(status_code=400, detail="amount mismatch")

        new_status = map_status(status["transaction_status"], status.get("fraud_status"))
        if payment.status == new_status or (payment.status == "PAID" and new_status != "REFUNDED"):
            return {"ok": True}                  # idempoten: sudah diproses

        payment.status = new_status
        if new_status == "PAID":
            grant_credits(db, payment)           # INSERT credit_transactions + UPDATE saldo
        elif new_status == "REFUNDED":
            revoke_unused_credits(db, payment)
    return {"ok": True}
```

### 3.6 Pengujian & rekonsiliasi

| Jenis | Cara |
|---|---|
| Unit test | Fungsi verifikasi signature (valid, salah 1 karakter, field kosong), pemetaan status |
| Integration test (sandbox) | Simulator pembayaran sandbox Midtrans: sukses, kedaluwarsa, dibatalkan |
| Test idempotensi | Kirim webhook yang sama 3 kali → kredit bertambah 1 kali |
| Test race condition | 2 webhook bersamaan untuk order yang sama → kredit bertambah 1 kali |
| **Smoke test production** | 1 transaksi nyata dengan paket termurah oleh anggota tim, dicatat sebagai bukti di laporan |
| Rekonsiliasi harian | *Job* terjadwal: ambil semua payment `PENDING` > 2 jam, cek status ke Midtrans, perbarui. Menangani webhook yang gagal terkirim |
| Dashboard admin | Daftar transaksi, status, jumlah, kredit yang diberikan, tombol "cek ulang status" |

### 3.7 Rencana cadangan

| Situasi | Rencana |
|---|---|
| Aktivasi production terlambat/ditolak | Sistem tetap berjalan dengan sandbox (flag environment), tunjukkan bukti pengajuan aktivasi di laporan, dan perbaiki kekurangan dokumen |
| Midtrans gangguan saat demo | Siapkan video rekaman transaksi production yang berhasil |
| Alternatif gateway | Xendit, Duitku, atau Tripay juga mendukung merchant perorangan; arsitektur dibuat dengan *adapter* `PaymentProvider` agar mudah diganti |

---

## 4. Jawaban 3 — Perbaikan Alur & Penanganan URL Tidak Valid

### 4.1 Kelemahan alur sebelumnya

| No | Kelemahan | Akibat |
|---|---|---|
| 1 | Validasi URL hanya disebut sekilas | URL beranda, video, atau media sosial ikut diproses dan menghasilkan analisis sampah |
| 2 | Kredit dicek lalu langsung dipotong di akhir tanpa mekanisme penahanan | Rawan *race condition* (2 request bersamaan dengan sisa 1 kredit) |
| 3 | Pengguna tidak tahu apa yang diekstrak | Jika ekstraksi salah ambil (misal hanya caption), pengguna baru sadar setelah kredit terpotong |
| 4 | Proses sinkron tanpa progres | Pengguna menunggu 5–10 detik tanpa umpan balik dan cenderung menekan tombol ulang |
| 5 | Tidak ada jalur saat scraping gagal | Pengguna buntu |
| 6 | Tidak ada umpan balik pengguna | Kesalahan model tidak pernah terkumpul untuk perbaikan |

### 4.2 Alur baru yang direkomendasikan

```mermaid
flowchart TD
    A["Pengguna menempel URL"] --> B["Validasi sintaks di browser"]
    B -->|"tidak valid"| B1["Pesan error langsung, tanpa request ke server"]
    B -->|"valid"| C["POST /v1/analyses"]
    C --> D["Auth + rate limit"]
    D --> E["Normalisasi URL + cek cache"]
    E -->|"cache ada"| R["Tampilkan hasil"]
    E -->|"tidak ada"| F["Tahan 1 kredit"]
    F -->|"kredit habis"| F1["Arahkan ke halaman paket"]
    F --> G["Validasi keamanan: skema, DNS, IP publik"]
    G --> H["Fetch halaman dengan batas waktu dan ukuran"]
    H --> I["Deteksi artikel + ekstraksi + deteksi bahasa"]
    I -->|"gagal"| X["Lepas kredit, tampilkan kode error + tombol input teks manual"]
    I -->|"zona ragu"| P["Pratinjau: judul, portal, paragraf awal. Minta konfirmasi"]
    I -->|"yakin artikel"| J["Analisis NLP + model, progres ditampilkan"]
    P -->|"batal"| X
    P -->|"lanjut"| J
    J -->|"sukses"| K["Potong kredit yang ditahan, simpan hasil"]
    J -->|"error"| X
    K --> R
    R --> S["Tombol umpan balik, ekspor, bagikan"]
```

### 4.3 Daftar perbaikan beserta alasannya

| No | Perbaikan | Alasan | Prioritas |
|---|---|---|---|
| 1 | **Validasi berlapis** (lihat [4.5](#45-penanganan-url-tidak-valid-memungkinkan-dan-begini-caranya)) | Mencegah input sampah dan serangan SSRF | Must |
| 2 | **Kredit ditahan (reserve) → dipotong (commit) atau dilepas (release)** | Pengguna tidak pernah kehilangan kredit karena kegagalan sistem; tidak ada race condition | Must |
| 3 | **Pratinjau hanya di zona ragu** | Tidak menambah klik untuk URL yang jelas artikel, tetapi melindungi pengguna saat ekstraksi meragukan | Should |
| 4 | **Proses asinkron + indikator progres** (`202 Accepted` + polling atau SSE: "Mengambil artikel → Memproses teks → Menganalisis sentimen → Menyusun visualisasi") | Pengalaman pengguna lebih baik; server tidak tertahan request panjang | Should |
| 5 | **Fallback input teks manual** | Jalur keluar saat portal memblokir/paywall | Must |
| 6 | **Demo tanpa login** pada 2–3 artikel contoh yang sudah dianalisis | Calon pengguna bisa melihat nilai produk sebelum mendaftar; tidak memakan kredit | Should |
| 7 | **Riwayat analisis** | Pengguna berbayar bisa membuka kembali hasil tanpa analisis ulang | Should |
| 8 | **Tombol "Hasil kurang tepat?"** per artikel dan per kalimat | Data koreksi untuk retraining (human-in-the-loop) | Should |
| 9 | **Notifikasi kredit menipis** (sisa 1) | Meningkatkan konversi pembelian secara wajar | Could |
| 10 | **Tautan berbagi hasil** (hanya cuplikan, bukan teks penuh) | Promosi organik tanpa melanggar hak cipta | Could |

**Mekanisme penahanan kredit:**

```mermaid
stateDiagram-v2
    [*] --> RESERVED: kredit ditahan saat request diterima
    RESERVED --> COMMITTED: analisis sukses
    RESERVED --> RELEASED: gagal, error, atau dibatalkan
    RESERVED --> RELEASED: kedaluwarsa setelah 5 menit
    COMMITTED --> [*]
    RELEASED --> [*]
```

Penahanan dilakukan secara atomik di database:

```sql
-- berhasil hanya jika saldo cukup; dua request bersamaan tidak bisa sama-sama lolos
UPDATE users
SET credit_balance = credit_balance - 1, credit_reserved = credit_reserved + 1
WHERE id = :user_id AND credit_balance >= 1
RETURNING credit_balance;
```

### 4.4 Kebijakan kredit yang perlu ditulis di S&K

| Kasus | Kredit Dipotong? |
|---|---|
| URL tidak valid / bukan artikel / gagal diambil | ❌ Tidak |
| Analisis sukses | ✅ Ya, 1 kredit |
| URL yang sama oleh pengguna yang sama dalam 24 jam | ❌ Tidak (ambil dari cache) |
| URL yang sama sudah pernah dianalisis pengguna lain | ✅ Ya (hasil tetap diberikan instan dari cache; nilai bagi pengguna sama) |
| Input teks manual | ✅ Ya, 1 kredit |
| Pengguna membatalkan di tahap pratinjau | ❌ Tidak |

### 4.5 Penanganan URL tidak valid: memungkinkan, dan begini caranya

**Jawaban: sangat memungkinkan.** Tidak ada metode yang 100% sempurna untuk semua situs di internet, tetapi dengan pemeriksaan berlapis, hampir semua kasus bisa ditangani dengan pesan yang jelas. Sisanya ditangani dengan *fallback* input teks.

#### 4.5.1 Delapan lapis validasi

| Lapis | Pemeriksaan | Contoh yang Ditolak | Kode Error |
|---|---|---|---|
| L1 – Sintaks (frontend + backend) | Format URL valid, panjang ≤ 2.048 karakter, otomatis menambahkan `https://` jika tidak ada | `detik com/berita`, teks acak | `INVALID_URL_FORMAT` |
| L2 – Skema & port | Hanya `http`/`https`, port 80/443, tanpa `user:pass@` | `ftp://`, `file:///etc/passwd`, `javascript:` | `UNSUPPORTED_SCHEME` |
| L3 – Normalisasi | Huruf kecil pada host, hapus parameter pelacak (`utm_*`, `fbclid`, `gclid`), hapus fragmen `#`, ubah AMP/mobile ke URL kanonik bila diketahui | – (dinormalisasi, bukan ditolak) | – |
| L4 – Daftar blokir domain | Media sosial, marketplace, video, pemendek URL yang tidak bisa diikuti, domain yang pernah disalahgunakan | `instagram.com`, `youtube.com`, `shopee.co.id` | `BLOCKED_DOMAIN` |
| L5 – Keamanan jaringan (anti-SSRF) | Resolusi DNS, semua IP hasil resolusi harus IP publik; diulang **pada setiap redirect** (maksimal 5) | `localhost`, `127.0.0.1`, `10.x`, `192.168.x`, `169.254.169.254` | `PRIVATE_ADDRESS`, `DNS_FAILED` |
| L6 – Respons HTTP | Status 2xx, `Content-Type` HTML, ukuran ≤ 5 MB, connect timeout 5 detik, read timeout 10 detik | 404, PDF, gambar, file 50 MB | `SOURCE_NOT_FOUND`, `NOT_HTML`, `SOURCE_TIMEOUT`, `SOURCE_UNREACHABLE` |
| L7 – Deteksi artikel | Skor artikel (lihat 4.5.2) | Beranda, halaman indeks/tag, halaman video, galeri foto | `NOT_AN_ARTICLE` |
| L8 – Kualitas konten | Panjang teks ≥ 100 kata, bahasa Indonesia, tidak terdeteksi paywall, tidak butuh JavaScript | Artikel premium, artikel bahasa Inggris, teks hanya 30 kata | `CONTENT_TOO_SHORT`, `PAYWALLED`, `NOT_INDONESIAN`, `JS_REQUIRED` |

> [!CAUTION]
> Jika portal menampilkan **tantangan anti-bot** (misalnya halaman "verify you are human"/CAPTCHA) atau mengembalikan 403, sistem **tidak boleh mencoba mengakalinya**. Kembalikan `SOURCE_BLOCKED` dan tawarkan input teks manual. Ini penting secara etika dan hukum.

#### 4.5.2 Deteksi "apakah ini artikel berita?"

Skor dihitung dari sinyal yang umum tersedia di portal berita modern:

| Sinyal | Bobot | Keterangan |
|---|---|---|
| JSON-LD `@type` = `NewsArticle` / `Article` / `ReportageNewsArticle` | +3 | Hampir semua portal besar memakainya untuk SEO |
| `og:type = article` | +2 | Meta Open Graph |
| Ada `article:published_time` atau tanggal terbit terekstrak | +2 | Artikel selalu bertanggal |
| Teks terekstrak ≥ 150 kata | +2 | Beranda biasanya menghasilkan teks pendek dan terpotong-potong |
| Jumlah kalimat ≥ 5 | +1 | |
| Pola URL artikel (ada slug panjang, ID numerik, atau tanggal di path) | +1 | Contoh: `/berita/d-7654321/judul-berita` |
| Domain terdaftar di registri portal (Tier A/B) | +1 | Lihat [Bagian 6](#6-jawaban-5--apakah-portal-berita-harus-dibatasi) |
| Kepadatan tautan tinggi (rasio teks tautan / total teks > 0,5) | −3 | Ciri halaman indeks |
| Path mengandung `/video/`, `/foto/`, `/galeri/`, `/tag/`, `/indeks/`, `/live/` | −3 | Bukan artikel teks |

**Keputusan:** skor ≥ 6 → **artikel** (langsung analisis); 3–5 → **zona ragu** (tampilkan pratinjau, minta konfirmasi); ≤ 2 → **tolak** (`NOT_AN_ARTICLE`).

> [!TIP]
> Ambang di atas adalah titik awal. Kumpulkan 200–300 URL (artikel dan bukan artikel), lalu ukur presisi/recall detektor. Jika ingin nilai tambah untuk Pengenalan Pola, latih **Logistic Regression** dengan sinyal di atas sebagai fitur dan bandingkan dengan skoring manual.

#### 4.5.3 Sketsa kode validasi (Python)

```python
import ipaddress, re, socket
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

BLOCKED_DOMAINS = {"facebook.com", "instagram.com", "x.com", "twitter.com", "tiktok.com",
                   "youtube.com", "youtu.be", "shopee.co.id", "tokopedia.com"}
TRACKING = re.compile(r"^(utm_.*|fbclid|gclid|_ga|ref)$", re.I)

class UrlError(Exception):
    def __init__(self, code: str): self.code = code

def normalize(raw: str) -> str:
    raw = raw.strip()
    if len(raw) > 2048: raise UrlError("INVALID_URL_FORMAT")
    if not re.match(r"^[a-z][a-z0-9+.-]*://", raw, re.I):
        raw = "https://" + raw
    p = urlsplit(raw)
    if p.scheme.lower() not in {"http", "https"}: raise UrlError("UNSUPPORTED_SCHEME")
    if not p.hostname or p.username or p.password: raise UrlError("INVALID_URL_FORMAT")
    if p.port not in (None, 80, 443): raise UrlError("UNSUPPORTED_SCHEME")
    try:
        host = p.hostname.encode("idna").decode().lower().rstrip(".")
    except UnicodeError:
        raise UrlError("INVALID_URL_FORMAT")
    if any(host == d or host.endswith("." + d) for d in BLOCKED_DOMAINS):
        raise UrlError("BLOCKED_DOMAIN")
    query = urlencode([(k, v) for k, v in parse_qsl(p.query) if not TRACKING.match(k)])
    return urlunsplit((p.scheme.lower(), host, p.path or "/", query, ""))

def assert_public_host(host: str) -> None:
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror:
        raise UrlError("DNS_FAILED")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if not ip.is_global or ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved or ip.is_unspecified:
            raise UrlError("PRIVATE_ADDRESS")

# Fetch: follow_redirects=False, ikuti redirect manual maks. 5 kali,
# panggil assert_public_host() di setiap hop, batasi ukuran respons dan timeout.
```

#### 4.5.4 Katalog error (dipakai di API dan pesan web)

Format respons mengikuti RFC 7807, misalnya `{"type": ".../errors/not-an-article", "title": "URL bukan artikel berita", "status": 422, "code": "NOT_AN_ARTICLE", "credit_charged": false}`.

| Kode | HTTP | Pesan untuk Pengguna | Kredit |
|---|---|---|---|
| `INVALID_URL_FORMAT` | 422 | Format URL tidak valid. Periksa kembali tautan yang Anda tempel. | Tidak |
| `UNSUPPORTED_SCHEME` | 422 | Hanya tautan http/https yang didukung. | Tidak |
| `BLOCKED_DOMAIN` | 422 | Situs ini bukan portal berita (media sosial/marketplace/video). | Tidak |
| `PRIVATE_ADDRESS` | 422 | Alamat tidak diizinkan. | Tidak |
| `DNS_FAILED` | 422 | Domain tidak ditemukan. | Tidak |
| `SOURCE_NOT_FOUND` | 422 | Halaman tidak ditemukan di portal (404). | Tidak |
| `SOURCE_UNREACHABLE` | 502 | Portal sedang tidak dapat dihubungi. Coba lagi nanti. | Tidak |
| `SOURCE_TIMEOUT` | 504 | Portal terlalu lama merespons. | Tidak |
| `SOURCE_BLOCKED` | 502 | Portal membatasi akses otomatis. Silakan tempel teks berita secara manual. | Tidak |
| `NOT_HTML` | 422 | Tautan bukan halaman web (misal PDF/gambar). | Tidak |
| `NOT_AN_ARTICLE` | 422 | Halaman ini bukan artikel berita (misal beranda, indeks, atau video). | Tidak |
| `CONTENT_TOO_SHORT` | 422 | Isi artikel terlalu pendek untuk dianalisis (< 100 kata). | Tidak |
| `PAYWALLED` | 422 | Artikel berbayar/premium tidak dapat diakses. | Tidak |
| `NOT_INDONESIAN` | 422 | Saat ini hanya mendukung berita berbahasa Indonesia. | Tidak |
| `JS_REQUIRED` | 422 | Konten dimuat dengan JavaScript dan belum didukung. Gunakan input teks. | Tidak |
| `INSUFFICIENT_CREDIT` | 402 | Kredit Anda habis. | – |
| `RATE_LIMITED` | 429 | Terlalu banyak permintaan, coba lagi dalam N detik. | – |

#### 4.5.5 Kasus khusus

| Kasus | Penanganan |
|---|---|
| Tautan pendek (bit.ly, s.id) | Ikuti redirect (maks. 5) dengan pemeriksaan SSRF di setiap hop; validasi URL tujuan akhir |
| Versi AMP / mobile (`m.`, `/amp/`) | Ambil `<link rel="canonical">` lalu gunakan URL kanonik untuk cache dan identitas artikel |
| Artikel multi-halaman | Parser khusus per portal Tier A mendeteksi paginasi dan menggabungkan semua halaman (atau memakai parameter tampilan satu halaman jika portal menyediakannya) |
| Artikel diperbarui (live update) | Tolak halaman *live report*; untuk artikel biasa, cache 24 jam lalu ambil ulang |
| Halaman berisi beberapa berita | Biasanya terdeteksi sebagai `NOT_AN_ARTICLE` oleh skor kepadatan tautan |
| URL berita lama yang sudah dihapus | `SOURCE_NOT_FOUND` |

#### 4.5.6 Test case untuk URL (bahan Pengujian Perangkat Lunak)

Dengan teknik **Equivalence Partitioning** dan **Boundary Value Analysis**:

| No | Input | Kelas | Hasil yang Diharapkan |
|---|---|---|---|
| 1 | URL artikel Detik yang valid | Valid – Tier A | 200, analisis sukses |
| 2 | URL artikel portal kecil terverifikasi Dewan Pers | Valid – Tier B | 200, label "best effort" |
| 3 | `detik.com` (beranda) | Bukan artikel | 422 `NOT_AN_ARTICLE` |
| 4 | `https://www.instagram.com/p/xxx` | Domain diblokir | 422 `BLOCKED_DOMAIN` |
| 5 | `http://127.0.0.1:8000/admin` | SSRF | 422 `PRIVATE_ADDRESS` |
| 6 | `http://169.254.169.254/latest/meta-data` | SSRF metadata cloud | 422 `PRIVATE_ADDRESS` |
| 7 | Tautan pendek yang mengarah ke `localhost` | SSRF via redirect | 422 `PRIVATE_ADDRESS` |
| 8 | `ftp://example.com/file` | Skema | 422 `UNSUPPORTED_SCHEME` |
| 9 | URL artikel dengan `?utm_source=wa` | Normalisasi | Cache key sama dengan URL tanpa parameter |
| 10 | URL dengan panjang 2.048 dan 2.049 karakter | Batas | Diterima / ditolak |
| 11 | Artikel 99 kata dan 100 kata | Batas | Ditolak / diterima |
| 12 | Artikel berbahasa Inggris | Bahasa | 422 `NOT_INDONESIAN` |
| 13 | URL PDF | Tipe konten | 422 `NOT_HTML` |
| 14 | Server tiruan yang lambat 15 detik | Timeout | 504, kredit dilepas |
| 15 | Kredit = 1, dua request bersamaan | Race condition | Satu 200/202, satu 402 |

Untuk pengujian yang stabil, **simpan salinan HTML (fixture)** dari halaman-halaman di atas dan gunakan server tiruan lokal, sehingga test tidak bergantung pada internet dan perubahan portal.

---

## 5. Jawaban 4 — Apakah Dataset Harus Dibuat Manual?

### 5.1 Jawaban: tidak harus dari nol

Yang perlu dibedakan adalah **pengumpulan** dan **pelabelan**.

- **Pengumpulan tidak perlu manual.** Sudah ada korpus berita Indonesia yang besar (lihat 5.3). Scraping hanya diperlukan untuk menambah berita terbaru, dan cukup dalam jumlah kecil.
- **Pelabelan tidak perlu dari nol.** Gunakan *pre-labeling* otomatis, lalu manusia memverifikasi/mengoreksi. Ini 2–3 kali lebih cepat daripada melabeli dari nol.
- **Namun ada bagian yang wajib dilabel manusia**, yaitu **test set berita** dan **sampel artikel untuk validasi agregasi**. Tanpa ini, Anda tidak bisa mengklaim performa model pada berita karena model hanya diukur pada data ulasan (SmSA).

### 5.2 Tangga pilihan strategi dataset

| Opsi | Isi | Usaha | Kelebihan | Kekurangan | Rekomendasi |
|---|---|---|---|---|---|
| 1. Publik saja | SmSA + NusaX | Sangat rendah | Cepat | **Domain mismatch**; definisi label tidak sama dengan "polaritas isi"; tidak bisa membuktikan performa di berita | ❌ |
| 2. Publik + test set berita | Opsi 1 + 600–800 kalimat berita berlabel manusia (hanya untuk evaluasi) | Rendah | Evaluasi jujur | Model tetap tidak belajar gaya berita | ⚠️ Minimum untuk versi 14 hari |
| 3. **Hybrid dengan pre-labeling** | Publik + 3.000–4.000 kalimat berita (pre-label → verifikasi) + 200 artikel + 1.000–1.500 pasangan entitas | Sedang | Performa terbaik per usaha; menjadi kontribusi proyek | Butuh koordinasi tim | ✅ **Direkomendasikan** |
| 4. Manual penuh dari nol | Semua dikumpulkan dan dilabel manual | Sangat tinggi | – | Membuang waktu | ❌ |

### 5.3 Sumber data mentah (tanpa perlu scraping besar)

| Sumber | Kegunaan |
|---|---|
| `indonesian-nlp/id_newspapers_2018` (Hugging Face) | Kalimat berita dari 7 portal besar |
| `iqballx/indonesian_news_datasets` (Hugging Face) | Berita lebih baru dari berbagai portal |
| Dataset judul berita berkategori (GitHub `ibamibrahim/dataset-judul-berita-indonesia`) | Sampel judul + kategori |
| Scraping kecil 300–500 artikel terbaru via **RSS resmi** portal Tier A | Data yang paling mirip dengan data produksi |

> [!WARNING]
> Periksa lisensi setiap korpus. Untuk publikasi dataset, **jangan unggah teks artikel penuh**. Bagikan kalimat terpilih + URL sumber + label, dan nyatakan untuk penggunaan akademik.

### 5.4 Alur pembuatan dataset yang efisien

```mermaid
flowchart TD
    A["Korpus berita: HF + RSS"] --> B["Segmentasi kalimat"]
    B --> C["Deduplikasi MinHash: buang kalimat sindikasi ganda"]
    C --> D["Sampling bertingkat per kategori dan portal"]
    D --> E["Pre-labeling 3 sumber: model IndoBERT-SmSA, leksikon InSet, LLM dengan panduan anotasi"]
    E --> F{"Ketiganya sepakat?"}
    F -->|"ya"| G["Verifikasi cepat oleh 1 anotator"]
    F -->|"tidak"| H["Anotasi teliti oleh 2 anotator"]
    G --> I["Dataset train dan dev"]
    H --> I
    D --> T["Test set: 700 kalimat, selalu 2 anotator, tanpa melihat pre-label"]
    T --> K["Cohen's Kappa + adjudikasi"]
    I --> AL["Latih model, pilih kalimat paling tidak pasti, ulangi"]
    AL --> E
```

**Poin penting dari alur di atas:**

1. **Test set dilabel tanpa melihat pre-label.** Jika anotator melihat saran model, label test set akan bias ke arah model (*anchoring bias*) dan skor evaluasi menjadi terlalu optimis.
2. **Triase berdasarkan kesepakatan pre-labeler.** Kalimat yang disepakati ketiga sumber biasanya mudah, sehingga cukup diperiksa cepat. Energi anotator difokuskan pada kalimat sulit.
3. **LLM sebagai pre-labeler** sudah banyak diteliti dan sering setara atau lebih baik daripada anotator crowdsourcing untuk tugas klasifikasi teks (Gilardi dkk., 2023). Namun hasilnya **tetap diverifikasi manusia**, dan **periksa ketentuan layanan penyedia LLM** terkait penggunaan output untuk melatih model.
4. **Active learning**: setelah putaran pertama, latih model, lalu pilih kalimat dengan entropi prediksi tertinggi untuk dianotasi berikutnya.
5. **Deduplikasi sebelum split** agar kalimat yang sama (atau hampir sama) tidak muncul di train dan test sekaligus.

### 5.5 Target jumlah data & estimasi waktu

| Set Data | Jumlah | Cara Pelabelan | Kegunaan |
|---|---|---|---|
| Kalimat berita – train/dev | 2.500–3.300 | Pre-label + verifikasi (2 anotator untuk kalimat sulit) | Fine-tuning tahap 2 |
| Kalimat berita – **test** | 600–800 | 2 anotator independen + adjudikasi | Evaluasi utama |
| Artikel (label tingkat artikel) | 200 (100 dev, 100 test) | 2 anotator | Validasi & tuning agregasi |
| Pasangan (kalimat, entitas) | 1.000–1.500 (termasuk 300 test) | 2 anotator untuk test | Model sentimen entitas |
| URL artikel vs bukan artikel | 200–300 | 1 anotator | Evaluasi detektor artikel |

**Estimasi beban kerja** (tim 5 orang):

- Kecepatan realistis: memverifikasi pre-label sekitar **250–350 kalimat/jam**, melabeli dari nol sekitar **120–180 kalimat/jam**.
- Total keputusan label ≈ 3.300 (train/dev, sebagian ganda) + 1.600 (test ganda) + 400 (artikel, setara ±2.000 kalimat) + 1.800 (entitas) ≈ **8.000–9.000 keputusan**.
- Dengan rata-rata 200 keputusan/jam → **±40–45 jam-orang** → sekitar **2–3 hari kerja** jika 5 orang masing-masing 3–4 jam/hari, ditambah 0,5 hari kalibrasi.

### 5.6 Dokumentasi dataset

Buat **Datasheet for Dataset** (Gebru dkk., 2021) singkat: tujuan, sumber, periode, cara sampling, panduan anotasi (versi), siapa anotatornya, nilai kappa, distribusi label, keterbatasan, dan lisensi. Dokumen ini sangat bernilai untuk laporan NLP dan Pengenalan Pola.

---

## 6. Jawaban 5 — Apakah Portal Berita Harus Dibatasi?

### 6.1 Bedakan tiga aktivitas yang sering tertukar

| Aktivitas | Arti | Bisa untuk Semua Portal? | Rekomendasi |
|---|---|---|---|
| **Ekstraksi on-demand** | Mengambil **satu** halaman yang URL-nya diberikan pengguna | ✅ Ya, dengan ekstraktor generik (trafilatura) | **Inti sistem** |
| **Crawling massal** | Robot menjelajahi seluruh portal secara otomatis dan menyimpan semua artikel | ⚠️ Secara teknis bisa, tetapi berat secara hukum (hak cipta, ToS), etika (beban server portal), dan teknis (anti-bot, ribuan struktur HTML) | ❌ **Tidak disarankan** |
| **Monitoring via RSS** | Membaca feed RSS resmi yang memang disediakan portal untuk dikonsumsi pihak lain | Hanya portal yang menyediakan RSS | ✅ Untuk fitur monitoring B2B (terbatas, terjadwal) |

Jadi jawabannya: **sistem dapat menerima URL dari portal mana pun** (tanpa membatasi input), tetapi **tidak perlu dan tidak disarankan membangun crawler untuk semua portal**.

### 6.2 Mengapa tidak membuat parser khusus untuk semua portal?

- Jumlah media siber di Indonesia sangat banyak (direktori Dewan Pers memuat ribuan perusahaan pers dengan berbagai status verifikasi), dan masing-masing punya struktur HTML berbeda yang **sering berubah**.
- Ekstraktor generik sudah menangani mayoritas portal dengan baik. Parser khusus hanya memberi nilai tambah untuk kasus yang sering dipakai (paginasi, boilerplate khas portal, caption foto).
- Setiap parser khusus adalah **kode yang harus dirawat dan diuji**.

### 6.3 Rekomendasi: dukungan bertingkat (tiered support)

| Tier | Cakupan | Cara Ekstraksi | Label di UI | Jaminan |
|---|---|---|---|---|
| **A – Didukung Penuh** | 8–10 portal besar (usulan: detik.com, kompas.com, cnnindonesia.com, liputan6.com, tribunnews.com, antaranews.com, tempo.co, cnbcindonesia.com, kumparan.com, okezone.com) | Parser khusus + trafilatura sebagai cadangan; diuji otomatis dengan fixture HTML | "✓ Didukung penuh" | Diuji di CI, dipantau mingguan |
| **B – Best Effort** | Domain lain yang terdaftar di **direktori perusahaan pers Dewan Pers** atau lolos skor deteksi artikel | trafilatura generik | "Best effort" | Tidak ada jaminan kualitas ekstraksi |
| **C – Ditolak** | Media sosial, marketplace, situs video, domain dalam daftar blokir, situs non-Indonesia | – | Pesan error | – |

**Registri portal di database:**

| Kolom | Contoh |
|---|---|
| `domain` | `detik.com` |
| `name` | Detikcom |
| `tier` | `A` |
| `dewan_pers_status` | `terverifikasi_faktual` / `administratif` / `tidak_terdaftar` |
| `parser` | `detik_v2` |
| `rss_urls` | Daftar feed RSS resmi |
| `rate_limit_per_min` | 30 |
| `is_active` | `true` |

Status verifikasi Dewan Pers juga bisa ditampilkan sebagai **informasi kredibilitas sumber** di halaman hasil, yang menjadi nilai tambah bagi pengguna dan mitra.

### 6.4 Perawatan parser Tier A

1. Simpan 3–5 contoh HTML per portal sebagai **fixture** di repo, lengkap dengan hasil yang diharapkan (judul, paragraf pertama, jumlah kata).
2. Unit test parser memakai fixture (stabil dan tidak butuh internet).
3. **Smoke test terjadwal mingguan** (GitHub Actions cron) yang mengambil 1 artikel terbaru per portal dari RSS dan memeriksa hasil ekstraksi. Jika gagal, buat *issue* otomatis. Ini menunjukkan praktik pengujian regresi yang baik.

### 6.5 Etika pengambilan konten

- Hormati `robots.txt` untuk proses otomatis (RSS/monitoring).
- Gunakan *User-Agent* yang jujur, misalnya `SentimenBeritaBot/1.0 (+https://domainanda.id/bot)`.
- Batasi request per domain (misal maksimal 1 request/detik) dan gunakan cache.
- Jangan mengakali paywall, login, CAPTCHA, atau proteksi anti-bot.
- Jangan menampilkan ulang teks berita penuh; tampilkan cuplikan + tautan ke sumber.

---

## 7. Jawaban 6 — Layanan B2B & Saran Mitra

### 7.1 Apa yang sebenarnya "dijual" ke mitra?

Mitra tidak membeli "request API". Mitra membeli **jawaban atas pertanyaan bisnis**, misalnya:

- "Bagaimana instansi/kampus/merek kami diberitakan minggu ini?"
- "Berita mana yang paling negatif tentang kami, dan apa isu utamanya?"
- "Apakah pemberitaan tentang program X membaik setelah konferensi pers?"
- "Portal mana yang paling sering memberitakan kami secara negatif?"

Karena itu layanan B2B sebaiknya disajikan dalam **tiga kanal**, tidak hanya API:

```mermaid
flowchart LR
    M["Mitra"] --> K1["Kanal 1: Partner API untuk mitra yang punya tim developer"]
    M --> K2["Kanal 2: Dashboard Mitra tanpa coding"]
    M --> K3["Kanal 3: Laporan dan alert otomatis"]
    K1 --> F1["Analisis URL, teks, batch, sentimen entitas, webhook"]
    K2 --> F2["Unggah daftar URL atau CSV, tabel hasil, grafik, ekspor Excel dan PDF"]
    K3 --> F3["Laporan PDF mingguan via email, alert sentimen negatif via email atau Telegram"]
```

> [!IMPORTANT]
> Calon mitra yang paling realistis (humas kampus, humas pemerintah daerah) **sering tidak punya developer**. Jika yang ditawarkan hanya API, mereka tidak bisa memakainya. **Dashboard Mitra** adalah kunci agar UAT berjalan.

### 7.2 Daftar layanan yang dapat ditawarkan

| Layanan | Deskripsi | Kanal | Prioritas |
|---|---|---|---|
| Analisis URL | Satu URL → hasil analisis lengkap (JSON) | API, Dashboard | Must |
| Analisis teks | Teks berita langsung (mitra yang sudah punya arsip kliping) | API, Dashboard | Must |
| Analisis batch | Hingga 20 URL per request (API) atau 100 URL per unggahan CSV (Dashboard), diproses asinkron | API, Dashboard | Should |
| **Sentimen per entitas** | Daftar tokoh/organisasi dalam berita beserta sentimennya; mitra bisa **mendaftarkan entitas pantauan** (misal nama instansi dan pejabatnya beserta aliasnya) | API, Dashboard | Should |
| Rekap periode | Agregat semua analisis mitra dalam rentang tanggal: distribusi sentimen, tren harian, portal terbanyak, entitas paling negatif | Dashboard, API | Should |
| Ekspor | Excel/CSV/PDF | Dashboard | Should |
| Webhook | Notifikasi otomatis saat batch selesai (`analysis.completed`, `batch.completed`) | API | Should |
| Laporan PDF berkala | Laporan mingguan otomatis ke email mitra | Laporan | Could |
| Alert sentimen negatif | Notifikasi jika ada berita dengan sentimen negatif kuat terhadap entitas pantauan | Laporan | Could |
| Monitoring isu via RSS | Sistem memantau feed RSS portal Tier A untuk kata kunci/entitas mitra | Laporan | Future |
| Integrasi Google Sheets | Fungsi Apps Script `=SENTIMEN(A2)` yang memanggil API, cocok untuk humas yang terbiasa kliping di Sheets | API | Could (nilai demo tinggi, usaha kecil) |

### 7.3 Cara kerja: onboarding mitra

```mermaid
sequenceDiagram
    participant C as Calon Mitra
    participant W as Portal Mitra
    participant A as Admin Tim
    participant B as Backend

    C->>W: Daftar organisasi (nama, jenis, kebutuhan, kontak)
    W->>B: Simpan status PENDING
    B->>A: Notifikasi pendaftaran baru
    A->>B: Tinjau lalu setujui (pilih tier)
    B->>C: Email: akun aktif + akses ke Portal Mitra
    C->>W: Buat API key test (sk_test_...)
    C->>B: Uji integrasi dengan kuota Sandbox
    C->>W: Pilih paket berbayar, bayar via Midtrans
    B->>B: Webhook PAID: aktifkan paket 30 hari + kuota
    C->>W: Buat API key live (sk_live_...)
    C->>B: Pemakaian produksi, pantau usage di dashboard
```

### 7.4 Cara kerja: pemakaian batch + webhook

```mermaid
sequenceDiagram
    participant S as Sistem Mitra
    participant API as Partner API
    participant Q as Antrean Worker
    participant WH as Endpoint Webhook Mitra

    S->>API: POST /v1/analyses/batch (Idempotency-Key, daftar URL)
    API->>API: Cek API key, scope, kuota, rate limit
    API-->>S: 202 Accepted {batch_id, status_url}
    API->>Q: Masukkan job per URL
    Q->>Q: Proses URL satu per satu
    Q->>WH: POST event batch.completed + header X-Signature HMAC-SHA256
    WH-->>Q: 200 OK
    S->>API: GET /v1/batches/{batch_id}
    API-->>S: Hasil semua URL
```

**Konvensi webhook untuk mitra:**

- Header `X-Signature: sha256=<HMAC(webhook_secret, raw_body)>` dan `X-Timestamp` (tolak jika selisih > 5 menit untuk mencegah *replay*).
- Retry dengan *exponential backoff*: 1 menit, 5 menit, 30 menit, 2 jam, 6 jam; setelah itu ditandai gagal dan terlihat di dashboard.
- Setiap event punya `event_id` unik agar mitra bisa memproses secara idempoten.

### 7.5 Model akun mitra

```mermaid
erDiagram
    ORGANIZATIONS ||--o{ ORG_MEMBERS : memiliki
    ORGANIZATIONS ||--o{ API_KEYS : memiliki
    ORGANIZATIONS ||--o{ SUBSCRIPTIONS : berlangganan
    ORGANIZATIONS ||--o{ WATCHED_ENTITIES : memantau
    ORGANIZATIONS ||--o{ WEBHOOK_ENDPOINTS : mendaftarkan
    USERS ||--o{ ORG_MEMBERS : menjadi

    ORG_MEMBERS {
        uuid user_id FK
        uuid org_id FK
        string role
    }
    API_KEYS {
        uuid id PK
        string environment
        string key_prefix
        string key_hash
        string scopes
        datetime revoked_at
    }
    SUBSCRIPTIONS {
        uuid id PK
        uuid plan_id FK
        int quota
        int used
        datetime period_start
        datetime period_end
    }
    WATCHED_ENTITIES {
        uuid id PK
        string canonical_name
        string aliases
        string type
    }
```

- **Peran anggota**: `owner` (billing, kelola anggota), `developer` (kelola API key & webhook), `viewer` (lihat dashboard & laporan).
- **Scope API key**: `analyses:write`, `analyses:read`, `batches:write`, `usage:read`. Prinsip *least privilege*.
- **Environment**: `test` (kuota sandbox, model klasik, tidak memotong kuota berbayar) dan `live`.

### 7.6 Skema harga dengan pembayaran sungguhan

- **Paket bulanan prabayar** (dibayar via Midtrans Snap, aktif 30 hari, tidak otomatis diperpanjang). Ini jauh lebih sederhana dan aman daripada langganan otomatis. Pengingat perpanjangan dikirim H-7 dan H-1.
- **Mitra Strategis**: harga kesepakatan, pembayaran via tautan pembayaran atau invoice manual; untuk masa PjBL bisa **gratis sebagai design partner** (lihat 7.8).
- **Kebijakan kuota**: *hard limit* (setelah kuota habis → `402`), dengan notifikasi email di 80% dan 100%. Header `X-Quota-Remaining` di setiap respons.

### 7.7 Dokumen B2B yang perlu disiapkan

| Dokumen | Isi Utama |
|---|---|
| Ketentuan Penggunaan API | Larangan menjual ulang, larangan penggunaan untuk disinformasi/serangan terhadap individu, batas tanggung jawab |
| SLA (simulasi) | Target uptime (misal 99% per bulan), target latensi, kanal dukungan, waktu respons dukungan |
| Kebijakan Privasi & Pemrosesan Data | Data apa yang disimpan, berapa lama, siapa yang dapat mengakses |
| Kebijakan Deprecation | Versi API (`/v1`) dijamin minimal 6 bulan setelah `/v2` dirilis |
| Developer Docs | Quick start, autentikasi, contoh kode, kode error, webhook, changelog |

### 7.8 Saran mitra (menjawab Bagian 19 No. 2)

| Calon Mitra | Masalah Nyata yang Mereka Hadapi | Yang Ditawarkan | Kemudahan Didekati |
|---|---|---|---|
| **Biro/Unit Humas kampus sendiri** | Memantau pemberitaan kampus di media secara manual; menyusun laporan reputasi | Dashboard Mitra + sentimen entitas (nama kampus, rektor, fakultas) + laporan bulanan | ⭐⭐⭐ Paling mudah (internal, dekat, bisa difasilitasi dosen) |
| **Program Studi Ilmu Komunikasi / peneliti media di kampus** | Penelitian framing media dan analisis isi berita dilakukan secara manual | Analisis batch, perbandingan antar-portal, ekspor data untuk riset | ⭐⭐⭐ Mudah; juga bisa menjadi **validator Panduan Anotasi** |
| **Pers mahasiswa (LPM)** | Ingin mengevaluasi keberimbangan tulisan sendiri dan membandingkan dengan media arus utama | Analisis teks sebelum terbit, perbandingan framing | ⭐⭐⭐ Mudah |
| **Diskominfo / Bagian Prokopim pemerintah kota/kabupaten** | Banyak humas pemerintah daerah membuat **kliping berita harian** dan menilai sentimennya secara manual | Dashboard + entitas pantauan (kepala daerah, dinas) + laporan PDF mingguan | ⭐⭐ Sedang (birokrasi, perlu surat dari kampus) |
| **Agensi PR / konsultan komunikasi lokal** | Laporan media monitoring untuk klien | Partner API + batch + ekspor | ⭐⭐ Sedang |
| **UMKM / brand lokal yang sering diberitakan** | Ingin tahu citra merek di media | Paket web + laporan sederhana | ⭐ Nilai bisnis kecil untuk UAT |
| **Komunitas investor ritel** | Sentimen berita emiten saham | API + entitas (nama emiten) | ⭐ Butuh kosakata ekonomi lebih kuat |

**Rekomendasi kombinasi:**

1. **Mitra utama: Humas kampus** (pengguna Dashboard Mitra, menjadi skenario UAT utama).
2. **Mitra akademik: dosen/peneliti Ilmu Komunikasi** (validasi definisi sentimen & panduan anotasi, pengguna fitur batch/riset).
3. **Mitra eksternal (opsional, nilai tambah besar): Diskominfo/Humas Pemda** setempat, didekati melalui surat pengantar dari program studi.

**Cara mendekati mitra:**

1. Siapkan **proposal 2 halaman**: masalah yang diselesaikan, demo (tangkapan layar/video 2 menit), apa yang diminta dari mitra (2–3 sesi UAT, umpan balik, testimoni), dan apa yang mereka dapat (akses **tier Mitra Strategis gratis** selama masa PjBL + laporan pemberitaan gratis).
2. Minta **Letter of Intent (LoI)/surat kesediaan** sederhana bertanda tangan pejabat unit. Ini menjadi bukti "mitra nyata" di laporan.
3. Jadwalkan UAT di minggu ke-3, dengan skenario tugas nyata (misal: "analisis 20 berita tentang kampus bulan ini, lalu ekspor laporan").
4. Ukur kepuasan dengan kuesioner **System Usability Scale (SUS)** dan wawancara singkat.

---

## 8. Jawaban 7 — Cara Menentukan Sentimen Sebuah Berita & Dasar Ilmiahnya

### 8.1 Jawaban singkat

1. **Ya, metode "analisis tingkat kalimat lalu diagregasi ke tingkat artikel" umum digunakan dan memiliki dasar ilmiah** (lihat 8.2).
2. **Pembobotan judul dan lead punya dasar** dari konvensi penulisan berita (*piramida terbalik*) dan bukti empiris bahwa kalimat awal berita memuat inti informasi.
3. **Namun angka bobot spesifik (misal judul ×2, lead ×1,5) adalah heuristik**, bukan standar baku. Bobot harus diperlakukan sebagai **hyperparameter** yang dituning dan divalidasi dengan artikel berlabel manusia.
4. **Rata-rata probabilitas biasa memiliki kelemahan penting untuk berita**: karena mayoritas kalimat berita netral, hasilnya hampir selalu condong "netral". Karena itu direkomendasikan **net tone tertimbang + ambang netral** (8.3).

### 8.2 Dasar ilmiah

| Konsep | Referensi | Relevansi untuk Proyek |
|---|---|---|
| Sentimen dokumen dibangun dari sentimen unit yang lebih kecil (*fine-to-coarse*) | McDonald dkk. (2007), *Structured Models for Fine-to-Coarse Sentiment Analysis*, ACL | Dasar langsung bahwa label kalimat dan label dokumen saling terkait dan dapat dimodelkan bersama |
| Kalimat subjektif menentukan polaritas dokumen | Pang & Lee (2004), *A Sentimental Education*, ACL | Menyaring/menekankan kalimat yang bermuatan sentimen meningkatkan klasifikasi dokumen. Ini dasar dari pembobotan "opinionatedness" di rumus 8.3 |
| Model hierarkis kata → kalimat → dokumen | Yang dkk. (2016), *Hierarchical Attention Networks*, NAACL | Representasi dokumen dibentuk dari kalimat dengan bobot (attention) yang berbeda-beda per kalimat |
| Multiple Instance Learning: dokumen = kumpulan segmen | Angelidis & Lapata (2018), TACL | Label dokumen merupakan agregasi berbobot dari prediksi segmen; dipakai untuk menemukan segmen yang paling berpengaruh |
| Korpus berita dengan anotasi berlapis dokumen–paragraf–kalimat | Bučar dkk. (2018), SentiNews, *Language Resources and Evaluation* | Contoh korpus sentimen **berita** yang menganotasi ketiga tingkat sekaligus, sehingga hubungan antar-tingkat dapat dipelajari |
| Sentimen berita berbeda dari opini: perlu memisahkan "berita baik/buruk" dari sentimen terhadap target | Balahur dkk. (2010), *Sentiment Analysis in the News*, LREC | Mendukung pilihan Anda: (b) polaritas isi dan (c) sentimen entitas adalah dua tugas yang berbeda dan harus didefinisikan terpisah |
| Sentimen terhadap entitas dalam berita | Bastan dkk. (2020), PerSenT, COLING; Hamborg & Donnay (2021), NewsMTSC, EACL | Dasar fitur (c). PerSenT juga menunjukkan bahwa label dokumen **tidak selalu sama** dengan agregasi sederhana label paragraf, sehingga validasi tetap diperlukan |
| Agregasi sentimen berita skala besar | Godbole dkk. (2007), ICWSM | Contoh awal sistem yang mengagregasi sentimen dari banyak teks berita |
| Judul berita sebagai unit sentimen tersendiri | Strapparava & Mihalcea (2007), SemEval-2007 Task 14 *Affective Text* | Judul berita dianalisis sebagai unit afektif tersendiri, mendukung analisis "judul vs isi" |
| Kalimat awal berita memuat inti informasi | Pöttker (2003), piramida terbalik, *Journalism Studies*; See dkk. (2017) menunjukkan baseline **Lead-3** sangat kuat pada ringkasan berita | Dasar pemberian bobot lebih pada lead |
| Agregasi skor kalimat dalam pendekatan leksikon | Hutto & Gilbert (2014), VADER; Taboada dkk. (2011), SO-CAL | Praktik umum menghitung skor per unit lalu menggabungkannya menjadi skor teks |
| Kalibrasi probabilitas | Guo dkk. (2017), ICML | Agar "confidence" pada hasil benar-benar mencerminkan peluang benar |

### 8.3 Metode yang direkomendasikan

**Notasi.** Untuk kalimat ke-*i*: probabilitas terkalibrasi p_i(pos), p_i(neu), p_i(neg); bobot posisi w_i.

**Langkah 1 – Skor polaritas kalimat:**

$$
s_i = p_i(\text{pos}) - p_i(\text{neg}) \in [-1, 1]
$$

**Langkah 2 – Bobot posisi** (nilai awal, akan dituning):

| Posisi | Bobot awal w_i |
|---|---|
| Judul | 2,0 |
| Kalimat di paragraf pertama (lead) | 1,5 |
| Kalimat lainnya | 1,0 |
| Kalimat kutipan langsung | 1,0 (dapat dituning terpisah) |

**Langkah 3 – Bobot muatan sentimen** (menekankan kalimat yang benar-benar bermuatan, terinspirasi dari Pang & Lee, 2004):

$$
o_i = 1 - p_i(\text{neu}), \qquad v_i = w_i \cdot o_i
$$

**Langkah 4 – Net tone artikel dan intensitas:**

$$
S = \frac{\sum_{i} v_i \, s_i}{\sum_{i} v_i}, \qquad I = \frac{\sum_{i} v_i}{\sum_{i} w_i}
$$

- **S** (−1 s.d. +1): arah dan kekuatan polaritas di antara kalimat yang bermuatan sentimen.
- **I** (0 s.d. 1): seberapa besar porsi artikel yang bermuatan sentimen.

**Langkah 5 – Aturan label:**

| Kondisi | Label Artikel |
|---|---|
| I < ι (misal 0,15) | **Netral** (artikel hampir seluruhnya faktual) |
| S ≥ τ (misal 0,20) | **Positif** |
| S ≤ −τ | **Negatif** |
| Selain itu | **Netral** |
| Tambahan: porsi bobot positif ≥ 30% **dan** porsi bobot negatif ≥ 30% | Tampilkan lencana **"Campuran"** (bukan kelas baru, hanya informasi) |

Nilai **confidence** artikel dapat ditampilkan sebagai |S| (kekuatan polaritas), atau jika memakai agregator terlatih (8.4), probabilitas dari model tersebut.

#### Contoh perhitungan: mengapa rata-rata probabilitas biasa menyesatkan

Artikel dengan 7 kalimat:

| Kalimat | Posisi | w | p(pos) | p(neu) | p(neg) | s | v = w(1−p(neu)) |
|---|---|---|---|---|---|---|---|
| "Harga Beras Melonjak, Warga Menjerit" | Judul | 2,0 | 0,05 | 0,15 | 0,80 | −0,75 | 1,70 |
| Kalimat lead tentang kenaikan harga | Lead | 1,5 | 0,10 | 0,30 | 0,60 | −0,50 | 1,05 |
| Data harga di pasar | Isi | 1,0 | 0,05 | 0,90 | 0,05 | 0 | 0,10 |
| Jadwal operasi pasar | Isi | 1,0 | 0,03 | 0,94 | 0,03 | 0 | 0,06 |
| Kutipan pejabat menjelaskan penyebab | Isi | 1,0 | 0,04 | 0,92 | 0,04 | 0 | 0,08 |
| "Stok beras di gudang dipastikan aman" | Isi | 1,0 | 0,70 | 0,25 | 0,05 | +0,65 | 0,75 |
| Penutup informatif | Isi | 1,0 | 0,05 | 0,90 | 0,05 | 0 | 0,10 |

| Metode | Perhitungan | Hasil |
|---|---|---|
| Majority vote | 4 netral, 2 negatif (judul & lead), 1 positif — netral terbanyak | **Netral** ❌ |
| Rata-rata probabilitas tertimbang | P(neu) = 0,548; P(neg) = 0,320; P(pos) = 0,132 | **Netral** ❌ |
| **Net tone tertimbang (rekomendasi)** | S = (−1,275 − 0,525 + 0,4875) / 3,84 = **−0,34**; I = 3,84 / 8,5 = **0,45** | **Negatif** ✅ |

Pembaca manusia akan menilai berita ini **negatif** (judul dan lead jelas tentang lonjakan harga). Metode net tone menangkapnya, sedangkan dua metode lain "tenggelam" oleh kalimat netral. Contoh ini sangat baik dimasukkan ke laporan Analisis Algoritma dan Pengenalan Pola.

### 8.4 Agregator pembanding & protokol validasi

**Varian yang dibandingkan:**

| Kode | Metode | Kompleksitas |
|---|---|---|
| AG-1 | Majority vote | O(s) |
| AG-2 | Rata-rata probabilitas tertimbang posisi | O(s) |
| AG-3 | **Net tone tertimbang + ambang netral (rekomendasi)** | O(s) |
| AG-4 | Label judul saja (baseline) | O(1) |
| AG-5 | **Agregator terlatih**: Logistic Regression dengan fitur [S, I, s_judul, rata-rata s_lead, porsi pos, porsi neg, min s, max s] | O(s) + inferensi O(fitur) |

**Protokol:**

1. Anotasi **200 artikel** pada tingkat artikel dengan definisi yang konsisten dengan (b): *"Secara keseluruhan, apakah isi berita ini terutama menyampaikan peristiwa/keadaan yang baik, buruk, atau netral?"* (2 anotator, hitung kappa).
2. Bagi menjadi **100 dev** (untuk tuning w_judul, w_lead, τ, ι dengan *grid search*) dan **100 test** (hanya untuk laporan akhir).
3. AG-5 dilatih dengan **cross-validation** pada set dev karena datanya kecil.
4. Laporkan F1-macro setiap varian pada set test. Pilih varian terbaik untuk produksi.
5. Jika AG-5 tidak signifikan lebih baik dari AG-3, **pilih AG-3** karena lebih mudah dijelaskan kepada pengguna.

---

## 9. Jawaban 8 — Panduan Anotasi Resmi (Polaritas Isi + Sentimen Entitas)

> Bagian ini dirancang agar bisa **langsung disalin menjadi dokumen terpisah** (misal `docs/panduan-anotasi-v1.md`) dan dibagikan ke anotator. Beri nomor versi; setiap perubahan aturan dicatat di *Log Keputusan*.

---

### PANDUAN ANOTASI v1.0

#### Bagian A — Tujuan

Dataset ini digunakan untuk melatih dan mengevaluasi model yang menentukan **polaritas isi** kalimat berita berbahasa Indonesia, serta (sebagai fitur tambahan) **sentimen kalimat terhadap entitas** tertentu.

#### Bagian B — Definisi Utama: Polaritas Isi Kalimat (Tugas 1)

> **Polaritas isi** adalah penilaian apakah **peristiwa, keadaan, atau informasi yang disampaikan oleh kalimat** merupakan sesuatu yang **baik** atau **buruk** bagi pihak yang terdampak atau bagi masyarakat umum, menurut sudut pandang **pembaca umum Indonesia yang wajar**.

Yang dinilai adalah **APA yang diberitakan**, bukan:

- ❌ pendapat pribadi atau afiliasi politik anotator,
- ❌ gaya bahasa/nada penulis (itu definisi (a), tidak dipakai),
- ❌ kesan dari kalimat-kalimat lain di artikel yang sama.

#### Bagian C — Label

| Label | Definisi | Kata Kunci Umum (hanya petunjuk, bukan aturan) |
|---|---|---|
| **POSITIF** | Kalimat menyampaikan keberhasilan, perbaikan, keuntungan, bantuan, prestasi, penyelesaian masalah, kabar menggembirakan, atau penegakan hukum yang berhasil | berhasil, meningkat (hal baik), juara, diresmikan, disalurkan, pulih, turun (hal buruk), ditangkap |
| **NEGATIF** | Kalimat menyampaikan kegagalan, kerugian, bencana, korban, konflik, pelanggaran, kejahatan, penurunan hal baik, kenaikan hal buruk, kritik, ancaman, atau keluhan | tewas, banjir, korupsi, anjlok, mengeluh, dikritik, gagal, waspada |
| **NETRAL** | Kalimat bersifat informatif/prosedural tanpa muatan baik atau buruk: jadwal, identitas, latar belakang, definisi, deskripsi, atau angka tanpa arah penilaian | digelar, pukul, berlokasi, menurut data, terdiri dari |
| **BUANG** | Bukan kalimat berita yang layak: boilerplate, caption foto, ajakan membaca, kalimat terpotong, iklan, kredit penulis | "Baca juga:", "Simak video berikut", "(Foto: ...)", "Editor: ..." |

Selain label, anotator mengisi **tingkat keyakinan** (1 = ragu, 2 = cukup yakin, 3 = sangat yakin) dan **catatan** jika perlu.

#### Bagian D — Aturan Anotasi

| Kode | Aturan | Contoh | Label |
|---|---|---|---|
| **R1** | **Nilai isi, bukan kata.** Jangan terpancing kata tertentu; pahami peristiwanya. | "Angka pengangguran berhasil ditekan hingga 4,8 persen." | POSITIF |
| **R2** | **Kalimat yang berdiri sendiri.** Nilai kalimat apa adanya. Judul artikel boleh dibaca hanya untuk memahami rujukan (misal "ia" merujuk siapa), **bukan** untuk mewarisi sentimennya. | Judul negatif, kalimat: "Rapat dimulai pukul 09.00 WIB." | NETRAL |
| **R3** | **Prosedural, jadwal, identitas, latar → NETRAL.** | "Sidang lanjutan akan digelar Senin depan di PN Jakarta Pusat." | NETRAL |
| **R4** | **Angka dan statistik: lihat arah dan maknanya.** Kenaikan hal baik/penurunan hal buruk → POSITIF; sebaliknya → NEGATIF; angka tanpa arah → NETRAL. | "Inflasi Oktober turun menjadi 2,1 persen." / "Jumlah penduduk kota itu 2,4 juta jiwa." | POSITIF / NETRAL |
| **R5** | **Kutipan: nilai isi yang dikutip**, bukan fakta bahwa seseorang berbicara. | "Menteri mengatakan ekonomi kuartal III tumbuh 5,2 persen." | POSITIF |
| **R6** | **Kalimat campuran: ikuti klausa utama**. Klausa setelah "namun/tetapi/meski demikian" umumnya menjadi inti. Jika benar-benar seimbang → NETRAL + catatan "campuran". | "Meski diguyur hujan, upacara berjalan lancar." | POSITIF |
| **R7** | **Kabar baik di tengah peristiwa buruk**: jika inti kalimat adalah kabar baiknya, beri POSITIF. | "Dalam kebakaran itu tidak ada korban jiwa." | POSITIF |
| **R8** | **Rencana, janji, program dengan tujuan baik → POSITIF**; **ancaman, peringatan, potensi bencana → NEGATIF.** | "Pemkot akan membangun 5 sekolah baru tahun depan." / "BMKG memperingatkan potensi banjir rob." | POSITIF / NEGATIF |
| **R9** | **Hukum & kriminal**: kalimat yang fokus pada **kejahatan/pelanggaran/kerugian** → NEGATIF; kalimat yang fokus pada **penindakan berhasil** (ditangkap, divonis, diungkap, uang negara dikembalikan) → POSITIF; status prosedural murni → NETRAL. | "Pelaku membobol rumah warga dan menggasak perhiasan." / "Polisi menangkap dua pelaku pembobolan." / "Sidang ditunda hingga pekan depan." | NEGATIF / POSITIF / NETRAL |
| **R10** | **Penetapan tersangka/dugaan pelanggaran terhadap pejabat → NEGATIF** (yang dominan adalah dugaan pelanggarannya). | "KPK menetapkan Bupati X sebagai tersangka suap." | NEGATIF |
| **R11** | **Olahraga**: kemenangan/prestasi subjek kalimat → POSITIF; kekalahan subjek → NEGATIF; hasil imbang/jadwal → NETRAL. | "Timnas U-23 kalah 0-2 dari Vietnam." | NEGATIF |
| **R12** | **Bencana, kecelakaan, kematian, penyakit, duka → NEGATIF**, termasuk ucapan belasungkawa. | "Presiden menyampaikan duka cita atas wafatnya korban." | NEGATIF |
| **R13** | **Penanganan, bantuan, pemulihan → POSITIF.** | "Pemerintah menyalurkan 10 ton beras kepada korban banjir." | POSITIF |
| **R14** | **Kritik, protes, keluhan, demonstrasi menentang → NEGATIF** (menggambarkan masalah/ketidakpuasan), terlepas dari setuju tidaknya anotator. | "Ratusan buruh berunjuk rasa menolak kenaikan iuran." | NEGATIF |
| **R15** | **Perspektif berbeda antar-kelompok**: ikuti dampak bagi **masyarakat umum/pihak yang disebut dalam kalimat**. Jika kalimat eksplisit menyebut pihak yang diuntungkan/dirugikan, ikuti kalimat. | "Harga gabah naik, petani menyambut gembira." / "Harga beras naik, warga mengeluh." | POSITIF / NEGATIF |
| **R16** | **Pertanyaan (termasuk judul bertanya)**: nilai implikasinya; jika tidak ada implikasi jelas → NETRAL. | "Benarkah stok vaksin akan habis bulan depan?" | NEGATIF |
| **R17** | **Sarkasme/ironi**: label sesuai makna sebenarnya. | "Hebat, jalan baru diperbaiki sudah berlubang lagi." | NEGATIF |
| **R18** | **Tokoh politik**: nilai peristiwanya, bukan tokohnya. Jangan biarkan preferensi politik memengaruhi. | "Gubernur meresmikan rumah sakit daerah." / "Gubernur dilaporkan ke Bawaslu." | POSITIF / NEGATIF |
| **R19** | **Pernyataan bantahan/klarifikasi**: nilai isi bantahannya. Bantahan atas tuduhan buruk umumnya NETRAL kecuali menyatakan hasil baik yang jelas. | "Kemenkes membantah adanya kasus baru." | NETRAL |
| **R20** | **Jika ragu** antara dua label, pilih yang paling sesuai, beri keyakinan = 1, dan tulis catatan. **Jangan menebak acak**; kalimat dengan keyakinan 1 akan dibahas di rapat kalibrasi. | – | – |

> [!NOTE]
> Aturan R7, R9, R10, dan R15 adalah wilayah yang **paling sering diperdebatkan**. Keputusan di atas adalah keputusan awal tim. Jika rapat kalibrasi memutuskan berbeda, ubah aturan, naikkan versi panduan (v1.1), dan catat di Log Keputusan agar konsisten.

#### Bagian E — Pohon Keputusan Tugas 1

```mermaid
flowchart TD
    A["Baca kalimat"] --> B{"Kalimat berita yang layak? Bukan boilerplate, caption, atau terpotong"}
    B -->|"Tidak"| BUANG["BUANG"]
    B -->|"Ya"| C{"Apakah kalimat menyampaikan peristiwa atau keadaan yang bernilai baik atau buruk?"}
    C -->|"Tidak: jadwal, identitas, latar, angka tanpa arah"| NET["NETRAL"]
    C -->|"Ya"| D{"Kalimat campuran?"}
    D -->|"Ya"| E["Ambil klausa utama, R6 dan R7"]
    D -->|"Tidak"| F{"Isi utama baik bagi pihak terdampak atau publik?"}
    E --> F
    F -->|"Baik: keberhasilan, bantuan, perbaikan, penindakan berhasil"| POS["POSITIF"]
    F -->|"Buruk: kerugian, bencana, pelanggaran, kritik, ancaman"| NEG["NEGATIF"]
    F -->|"Seimbang atau tidak jelas"| NET2["NETRAL + catatan, keyakinan 1"]
```

#### Bagian F — Contoh Referensi (40 kalimat)

| No | Kalimat | Label | Aturan |
|---|---|---|---|
| 1 | Timnas Indonesia lolos ke putaran final setelah menang 2-0. | POSITIF | R11 |
| 2 | Banjir merendam ratusan rumah warga dan menyebabkan dua orang meninggal. | NEGATIF | R12 |
| 3 | Rapat paripurna akan digelar pada Selasa pukul 10.00 WIB. | NETRAL | R3 |
| 4 | Ekspor nonmigas pada Oktober naik 7 persen dibanding bulan sebelumnya. | POSITIF | R4 |
| 5 | Nilai tukar rupiah melemah ke level Rp16.400 per dolar AS. | NEGATIF | R4 |
| 6 | Data BPS mencatat jumlah wisatawan mencapai 1,2 juta orang. | NETRAL | R4 (tanpa arah) |
| 7 | Jumlah kasus DBD menurun drastis dibanding tahun lalu. | POSITIF | R4 |
| 8 | Kepala dinas mengatakan pihaknya akan segera memperbaiki jalan rusak itu. | POSITIF | R5, R8 |
| 9 | Warga mengeluhkan pelayanan puskesmas yang lambat. | NEGATIF | R14 |
| 10 | Meski sempat tertunda, proyek jembatan akhirnya rampung. | POSITIF | R6 |
| 11 | Proyek jembatan rampung, tetapi biayanya membengkak dua kali lipat. | NEGATIF | R6 |
| 12 | Kebakaran melanda pasar, namun tidak ada korban jiwa. | POSITIF | R6, R7 |
| 13 | Polisi menangkap tiga tersangka pengedar narkoba di Medan. | POSITIF | R9 |
| 14 | Komplotan pencuri menggasak motor milik warga di parkiran masjid. | NEGATIF | R9 |
| 15 | Sidang perkara tersebut ditunda hingga pekan depan. | NETRAL | R9 |
| 16 | Terdakwa korupsi dana desa divonis enam tahun penjara. | POSITIF | R9 |
| 17 | KPK menetapkan Wali Kota X sebagai tersangka suap perizinan. | NEGATIF | R10 |
| 18 | BMKG mengimbau warga pesisir mewaspadai gelombang tinggi. | NEGATIF | R8 |
| 19 | Pemerintah berencana membangun 1.000 rumah layak huni bagi nelayan. | POSITIF | R8 |
| 20 | Presiden menyampaikan belasungkawa kepada keluarga korban. | NEGATIF | R12 |
| 21 | Relawan membagikan makanan kepada pengungsi gempa. | POSITIF | R13 |
| 22 | Ribuan mahasiswa berdemonstrasi menolak revisi undang-undang tersebut. | NEGATIF | R14 |
| 23 | Harga cabai naik, petani di Brebes meraup untung besar. | POSITIF | R15 |
| 24 | Harga cabai naik, ibu rumah tangga mengeluh. | NEGATIF | R15 |
| 25 | Benarkah tarif listrik akan naik tahun depan? | NEGATIF | R16 |
| 26 | Apa saja syarat mendaftar CPNS tahun ini? | NETRAL | R16 |
| 27 | Luar biasa, baru seminggu diresmikan, atap gedung itu sudah bocor. | NEGATIF | R17 |
| 28 | Gubernur meresmikan pasar tradisional yang telah direnovasi. | POSITIF | R18 |
| 29 | Anggota DPRD itu dilaporkan ke Badan Kehormatan atas dugaan pelanggaran etik. | NEGATIF | R18 |
| 30 | Pihak perusahaan membantah tudingan pencemaran sungai. | NETRAL | R19 |
| 31 | Menurut keterangan polisi, kecelakaan terjadi sekitar pukul 02.00 dini hari. | NEGATIF | R12 (inti: kecelakaan) |
| 32 | Gedung tersebut berlokasi di Jalan Sudirman Nomor 5. | NETRAL | R3 |
| 33 | Siswa SMA asal Bandung meraih medali emas olimpiade sains internasional. | POSITIF | R1 |
| 34 | Ribuan buruh terkena PHK akibat pabrik tutup. | NEGATIF | R1 |
| 35 | Ia menjabat sebagai kepala dinas sejak 2021. | NETRAL | R3 |
| 36 | Layanan kereta kembali normal setelah gangguan selama tiga jam. | POSITIF | R6, R13 |
| 37 | Pertandingan berakhir imbang 1-1. | NETRAL | R11 |
| 38 | Baca juga: Lima Fakta Banjir Bandang di Garut | BUANG | – |
| 39 | (Foto: Dok. Humas Pemkot) | BUANG | – |
| 40 | Kebijakan itu dinilai sejumlah ekonom berpotensi membebani UMKM. | NEGATIF | R8, R14 |

#### Bagian G — Prosedur Anotasi

```mermaid
flowchart LR
    A["Pelatihan 30 menit: baca panduan"] --> B["Putaran kalibrasi: 100 kalimat, semua anotator"]
    B --> C["Rapat: bahas ketidaksepakatan, revisi panduan ke v1.1"]
    C --> D["Putaran kalibrasi 2: 100 kalimat baru"]
    D --> E{"Kappa minimal 0,61?"}
    E -->|"Belum"| C
    E -->|"Ya"| F["Anotasi utama"]
    F --> G["Test set: 2 anotator independen"]
    G --> H["Adjudikasi oleh anotator ketiga"]
    F --> I["Audit acak 5 persen setiap hari"]
```

- **Ukuran kesepakatan**: Cohen's Kappa untuk 2 anotator, Fleiss' Kappa untuk lebih dari 2 anotator. Interpretasi menurut Landis & Koch (1977): 0,41–0,60 *moderate*, **0,61–0,80 *substantial* (target)**, > 0,80 *almost perfect*. Untuk tugas sentimen berita, kappa 0,6–0,7 sudah tergolong baik karena tugasnya memang subjektif.
- **Adjudikasi**: kalimat yang berbeda label diputuskan oleh anotator ketiga yang mengacu pada panduan. Jika panduan tidak menjawab, tambahkan aturan baru.
- **Log Keputusan**: tabel `tanggal | kasus | keputusan | aturan baru/diubah | versi`.
- **Sesi kerja**: maksimal 60–90 menit per sesi untuk menjaga konsistensi; istirahat di antara sesi.
- **Audit acak**: 5% data harian diperiksa ulang oleh anotator lain.

#### Bagian H — Format Data

| Kolom | Keterangan |
|---|---|
| `sentence_id` | ID unik |
| `article_id`, `url`, `portal`, `category` | Asal kalimat |
| `position` | `title` / `lead` / `body` |
| `sentence_index` | Urutan kalimat di artikel |
| `text` | Teks kalimat |
| `prelabel_model`, `prelabel_lexicon`, `prelabel_llm` | Pre-label (kosong untuk test set saat dianotasi) |
| `annotator_1`, `label_1`, `confidence_1` | Anotator pertama |
| `annotator_2`, `label_2`, `confidence_2` | Anotator kedua (jika ada) |
| `gold_label` | Label final |
| `adjudicated_by`, `notes` | Adjudikasi dan catatan |
| `split` | `train` / `dev` / `test` |
| `guideline_version` | Misal `v1.1` |

**Konfigurasi Label Studio (Tugas 1):**

```xml
<View>
  <Header value="Konteks judul: $title"/>
  <Text name="sentence" value="$text"/>
  <Choices name="polarity" toName="sentence" choice="single" required="true">
    <Choice value="POSITIF"/>
    <Choice value="NEGATIF"/>
    <Choice value="NETRAL"/>
    <Choice value="BUANG"/>
  </Choices>
  <Rating name="confidence" toName="sentence" maxRating="3"/>
  <TextArea name="notes" toName="sentence" placeholder="Catatan (opsional)"/>
</View>
```

---

#### Bagian I — Tugas 2 (Fitur Tambahan): Sentimen terhadap Entitas

##### I.1 Definisi

> **Sentimen entitas** adalah penilaian bagaimana sebuah kalimat **menggambarkan entitas target**: apakah entitas tersebut digambarkan secara **menguntungkan**, **merugikan**, atau **netral**.

Entitas yang dianotasi: **PER** (orang/tokoh) dan **ORG** (organisasi/instansi/perusahaan). Lokasi (LOC) tidak dianotasi pada versi ini karena hampir selalu netral dan kurang bernilai bagi mitra.

| Label | Definisi | Contoh Penggambaran |
|---|---|---|
| **POSITIF** | Entitas digambarkan berhasil, berprestasi, membantu, dipuji, menang, atau berhasil menindak pelanggaran | "...berhasil", "...diapresiasi", "...menyalurkan bantuan", "...menangkap pelaku" |
| **NEGATIF** | Entitas digambarkan gagal, bersalah, diduga melanggar, dikritik, dituntut, kalah, atau menjadi penyebab masalah | "...dikritik", "...ditetapkan tersangka", "...lamban", "...dituding" |
| **NETRAL** | Entitas hanya disebut, menjalankan kegiatan rutin, menjadi sumber kutipan, atau perannya tidak bernilai | "...mengatakan", "...menghadiri rapat", "...menjabat sejak" |

##### I.2 Aturan Tugas 2

| Kode | Aturan | Contoh | Label per Entitas |
|---|---|---|---|
| **E1** | Setiap entitas dinilai **terpisah**; satu kalimat bisa berbeda label untuk entitas berbeda. | "KPK menetapkan Bupati X sebagai tersangka suap." | KPK: POSITIF (penindakan, R9) · Bupati X: NEGATIF |
| **E2** | **Narasumber yang sekadar memberi keterangan → NETRAL** bagi narasumber; nilai entitas yang dibicarakan. | "Menurut pengamat Y, kebijakan Kementerian Z gagal menekan harga." | Y: NETRAL · Kementerian Z: NEGATIF |
| **E3** | **Kegiatan rutin/administratif → NETRAL.** | "Wali Kota menghadiri rapat koordinasi di Balai Kota." | Wali Kota: NETRAL |
| **E4** | **Pihak yang dikritik/diprotes → NEGATIF; pihak yang mengkritik → NETRAL** (kecuali digambarkan buruk). | "Warga memprotes PT A karena limbah pabrik." | Warga: NETRAL · PT A: NEGATIF |
| **E5** | **Korban → NETRAL** bagi entitas korban (korban tidak digambarkan buruk; peristiwanya yang buruk). | "Rumah milik Budi rusak diterjang angin." | Budi: NETRAL |
| **E6** | **Penerima manfaat → NETRAL; pemberi manfaat → POSITIF.** | "Bank B menyalurkan beasiswa kepada siswa SMK 1." | Bank B: POSITIF · SMK 1: NETRAL |
| **E7** | **Bantahan oleh entitas → NETRAL** bagi entitas yang membantah. | "PT C membantah terlibat pencemaran." | PT C: NETRAL |
| **E8** | Hanya nilai **sebutan eksplisit** di kalimat (nama atau alias). Kata ganti ("ia", "beliau", "pihaknya") **tidak** dianotasi di versi ini. | – | – |
| **E9** | Normalisasi ke **nama kanonik** menggunakan kamus alias (misal "Jokowi" → "Joko Widodo"). | – | – |

##### I.3 Perbedaan Tugas 1 dan Tugas 2 (contoh)

| Kalimat | Tugas 1 (Polaritas Isi) | Tugas 2 (Entitas) |
|---|---|---|
| "KPK menetapkan Bupati X sebagai tersangka suap." | NEGATIF (R10) | KPK: POSITIF · Bupati X: NEGATIF |
| "Warga memprotes PT A karena limbah pabrik." | NEGATIF (R14) | Warga: NETRAL · PT A: NEGATIF |
| "Bank B menyalurkan beasiswa kepada siswa SMK 1." | POSITIF (R13) | Bank B: POSITIF · SMK 1: NETRAL |
| "Menurut Kepala BPS, inflasi turun ke 2,1 persen." | POSITIF (R4) | Kepala BPS: NETRAL |
| "Timnas Indonesia mengalahkan Thailand 3-1." | POSITIF (R11) | Timnas Indonesia: POSITIF · Thailand: NEGATIF |

##### I.4 Format data & konfigurasi

| Kolom | Keterangan |
|---|---|
| `pair_id`, `sentence_id` | ID pasangan dan ID kalimat |
| `entity_text`, `entity_canonical`, `entity_type` | Teks entitas, nama kanonik, `PER`/`ORG` |
| `char_start`, `char_end` | Posisi entitas di kalimat |
| `label_1`, `label_2`, `gold_label` | Seperti Tugas 1 |

```xml
<View>
  <Text name="sentence" value="$text"/>
  <Header value="Entitas target: $entity_text ($entity_type)"/>
  <Choices name="entity_sentiment" toName="sentence" choice="single" required="true">
    <Choice value="POSITIF"/>
    <Choice value="NEGATIF"/>
    <Choice value="NETRAL"/>
    <Choice value="BUKAN_ENTITAS"/>
  </Choices>
</View>
```

`BUKAN_ENTITAS` dipakai jika NER salah mendeteksi (misal "Jumat" dianggap PER). Data ini sekaligus mengukur presisi NER.

##### I.5 Implementasi fitur entitas di sistem

```mermaid
flowchart LR
    A["Kalimat artikel"] --> B["NER IndoBERT: PER dan ORG"]
    B --> C["Normalisasi alias ke nama kanonik"]
    C --> D["Pasangan kalimat dan entitas"]
    D --> E["IndoBERT sentence-pair: kalimat SEP entitas"]
    E --> F["Agregasi per entitas: net tone seperti 8.3 tanpa bobot posisi"]
    F --> G["Daftar entitas: jumlah sebutan, skor, label, 3 kalimat bukti"]
```

- **Baseline** untuk laporan: entitas mewarisi label kalimat (Tugas 1). Bandingkan dengan model sentence-pair pada test set entitas untuk menunjukkan perlunya model khusus (misal pada kalimat multi-entitas seperti contoh E1 dan E4).
- **Data**: 1.000–1.500 pasangan. Model dimulai dari checkpoint Tugas 1 (bukan dari nol), sehingga butuh data lebih sedikit.
- **Output API** (tambahan pada respons analisis):

```json
"entities": [
  {
    "name": "Kementerian Perdagangan",
    "type": "ORG",
    "aliases_found": ["Kemendag", "Kementerian Perdagangan"],
    "mentions": 4,
    "sentiment": { "label": "negative", "score": -0.41 },
    "distribution": { "positive": 1, "neutral": 1, "negative": 2 },
    "evidence": [
      { "sentence_index": 3, "label": "negative", "text_snippet": "Kemendag dinilai lamban ..." }
    ]
  }
]
```

---

## 10. Jawaban 9 — Apakah Domain Berita Harus Dibatasi?

### 10.1 Jawaban

**Input tidak perlu dibatasi, tetapi klaim kualitas harus dibatasi.** Artinya:

- Sistem menerima berita dari kategori apa pun.
- Tim hanya **mengklaim akurasi** untuk kategori yang tercakup dalam dataset dan test set.
- Jenis konten yang berbeda sifatnya diberi **peringatan**, dan konten yang bukan artikel teks **ditolak**.

Membatasi input secara ketat (misal hanya berita politik) justru merugikan: pengguna umum akan sering ditolak, dan mitra humas membutuhkan berita lintas kategori (pemerintahan, ekonomi, pendidikan, bencana).

### 10.2 Kebijakan per kategori/jenis konten

| Kategori / Jenis | Status | Catatan |
|---|---|---|
| Politik & pemerintahan | ✅ Didukung | Kategori terpenting bagi mitra humas; perhatikan R10, R14, R18 |
| Ekonomi & bisnis | ✅ Didukung | Banyak angka dan istilah arah (naik/turun, menguat/melemah) → R4 |
| Hukum & kriminal | ✅ Didukung | R9 dan R10 |
| Bencana & lingkungan | ✅ Didukung | R12 dan R13 |
| Kesehatan | ✅ Didukung | |
| Pendidikan | ✅ Didukung | Penting untuk mitra humas kampus |
| Olahraga | ✅ Didukung | R11 |
| Teknologi & sains | ✅ Didukung | |
| Internasional | ✅ Didukung | Entitas asing lebih sulit dikenali NER |
| Hiburan & selebritas | ⚠️ Didukung dengan peringatan | Gosip dan bahasa santai, kurang terwakili di dataset |
| Gaya hidup, tips, resep | ⚠️ Didukung dengan peringatan | Hampir selalu netral/positif; nilai analisis rendah |
| **Opini/kolom/editorial** | ⚠️ Peringatan "Artikel opini" | Genre berbeda: isinya argumen penulis. Label (b) masih bisa dihitung, tetapi tampilkan bahwa ini bukan berita langsung |
| **Advertorial/konten bersponsor/rilis pers** | ⚠️ Peringatan "Konten bersponsor" | Cenderung positif secara sistematis |
| Berita foto, video, live report | ❌ Ditolak | Teks tidak memadai (`NOT_AN_ARTICLE`) |

**Cara mendeteksi kategori/jenis:** pola path URL (`/politik/`, `/ekonomi/`, `/opini/`, `/advertorial/`), metadata `articleSection` di JSON-LD, dan opsional classifier kategori TF-IDF + LR yang dilatih pada dataset judul berita berkategori.

### 10.3 Peringatan "di luar jangkauan" otomatis

Selain kategori, tampilkan peringatan **"Keyakinan rendah"** jika rata-rata entropi prediksi kalimat tinggi atau rata-rata probabilitas maksimum di bawah ambang (misal < 0,6). Ini cara sederhana mendeteksi teks yang tidak mirip data latih (*out-of-distribution*) dan menunjukkan kejujuran sistem.

### 10.4 Kuota sampling dataset per kategori

Agar klaim akurasi "berita umum" valid, sampel kalimat berita diambil bertingkat:

| Kategori | Porsi Sampel |
|---|---|
| Politik & pemerintahan | 20% |
| Ekonomi & bisnis | 15% |
| Hukum & kriminal | 15% |
| Bencana, lingkungan, kesehatan | 15% |
| Pendidikan | 10% |
| Olahraga | 10% |
| Teknologi, internasional, lainnya | 15% |

Laporkan **F1 per kategori** di laporan Pengenalan Pola. Jika ada kategori yang performanya jauh lebih rendah, tulis sebagai keterbatasan yang jujur.

> [!TIP]
> Untuk keperluan pemasaran B2B, Anda boleh menyebut **fokus vertikal** "pemberitaan sektor publik dan pendidikan" (sesuai mitra humas kampus dan pemda) tanpa membatasi input. Fokus ini cukup diwujudkan dengan menambah porsi sampel kategori tersebut dan menyiapkan contoh entitas pantauan yang relevan.

---

## 11. Kelayakan Implementasi Bagian 17

### 11.1 Jawaban umum

**Secara teknis, ke-13 saran di Bagian 17 semuanya bisa diimplementasikan** dengan teknologi yang tersedia dan gratis/murah. Yang membatasi adalah **waktu**. Karena scope sekarang bertambah (pembayaran sungguhan + sentimen entitas), tidak semuanya realistis masuk dalam 14 atau 21 hari.

### 11.2 Penilaian per poin

| No | Saran | Bisa? | Kesulitan | Estimasi (hari-orang) | Ketergantungan | Keputusan 21 Hari | Keputusan 14 Hari |
|---|---|---|---|---|---|---|---|
| 1 | Fallback input teks | ✅ | 🟢 | 0,5–1 | Pipeline NLP | **Must** | **Must** |
| 2 | Sentimen per entitas | ✅ | 🟠 | 4–6 (termasuk anotasi 1.000+ pasangan & model) | NER, anotasi Tugas 2 | **Should** (versi model sentence-pair) | Versi **baseline** (entitas mewarisi label kalimat) |
| 3 | Perbandingan framing antar-portal | ✅ | 🟢–🟡 | 1–2 | Analisis per artikel sudah jadi; tinggal halaman pembanding | **Could** | Future |
| 4 | Explainability | ✅ | 🟡 | 1 (koefisien LR) + 2 (Integrated Gradients/occlusion IndoBERT) | Model jadi | **Should** (LR + highlight kalimat; IG on demand jika sempat) | Highlight kalimat + koefisien LR |
| 5 | Feedback loop | ✅ | 🟢 (tombol + tabel) / 🟠 (retraining otomatis) | 1 (pengumpulan) | Halaman hasil | **Should**: kumpulkan umpan balik; retraining **manual semi-otomatis** didokumentasikan | Tombol umpan balik saja |
| 6 | Model versioning & monitoring | ✅ | 🟢 (versioning) / 🟡 (Prometheus + Grafana) | 0,5 + 1–2 | – | `model_version` di setiap hasil (**Must**) + dashboard monitoring sederhana dari database (**Should**). Prometheus/Grafana **Could** | `model_version` saja |
| 7 | Webhook untuk mitra | ✅ | 🟡 | 2 | Antrean worker (RQ/ARQ/Celery), batch | **Should** (pelengkap batch) | Future |
| 8 | SDK & Postman Collection | ✅ | 🟢 | 0,5 (Postman, bisa diimpor dari OpenAPI) + 1 (SDK Python tipis) | `openapi.yaml` final | **Must** (Postman) + **Should** (SDK Python; JS opsional) | Postman saja |
| 9 | Developer Portal | ✅ | 🟢 | 1–2 | OpenAPI | **Should** (Scalar/ReDoc + quick start + pricing) | Swagger bawaan FastAPI + 1 halaman quick start |
| 10 | Status page & SLA | ✅ | 🟢 | 0,5 | `/v1/health` | **Should** (layanan uptime monitoring gratis + halaman status) | `/v1/health` saja |
| 11 | Dashboard admin | ✅ | 🟡 | 2–3 | Pembayaran, mitra | **Must** (karena pembayaran nyata: transaksi, rekonsiliasi, persetujuan mitra) | **Must** versi minimal |
| 12 | Browser extension | ✅ | 🟡 | 2–3 (Manifest V3, panggil API) | API publik stabil | **Future work** | Future |
| 13 | Monitoring isu | ✅ | 🔴 | 5+ (scheduler, ingest RSS, dedup, entitas pantauan, alert) | RSS, entitas, batch | **Future work**, atau versi mini: cek RSS 5 portal Tier A sekali sehari untuk entitas pantauan mitra (**Could**, hanya jika semua Should selesai) | Future |

### 11.3 Ringkasan

| Kelompok | Poin |
|---|---|
| Masuk scope penuh (21 hari) | 1, 6 (versioning), 8 (Postman), 11 |
| Masuk scope sebagai Should | 2, 4, 5, 7, 8 (SDK), 9, 10 |
| Could (jika waktu tersisa) | 3, 6 (Prometheus/Grafana), 13 versi mini |
| Future work (ditulis di laporan) | 12, 13 versi penuh, retraining otomatis |

> [!NOTE]
> Menuliskan *future work* yang konkret (beserta rancangan singkatnya) tetap bernilai di laporan. Ini menunjukkan tim memahami arah pengembangan produk tanpa mengorbankan kualitas fitur inti.

---

## 12. Tanggapan atas Jawaban Bagian 19

| No | Pertanyaan | Jawaban Tim | Keputusan & Implikasi | Detail |
|---|---|---|---|---|
| 1 | Pembayaran sungguhan atau sandbox? | Sungguhan jika memungkinkan | **Midtrans Production** untuk transaksi nyata, sandbox untuk staging/test | [Bagian 3](#3-jawaban-2--payment-gateway-sungguhan-midtrans) |
| 2 | Siapa mitra? | Belum ada | Mitra utama humas kampus, mitra akademik Ilmu Komunikasi, opsional Diskominfo | [7.8](#78-saran-mitra-menjawab-bagian-19-no-2) |
| 3 | Definisi sentimen? | Polaritas isi + entitas sebagai tambahan | **(b) utama, (c) tambahan** | [Bagian 9](#9-jawaban-8--panduan-anotasi-resmi-polaritas-isi--sentimen-entitas) |
| 4 | Ketentuan model? | Tidak ada | IndoBERT 2 tahap + TF-IDF/LR | [Bagian 2](#2-jawaban-1--model--algoritma) |
| 5 | Ketentuan dataset? | Tidak ada | Hybrid dengan pre-labeling | [Bagian 5](#5-jawaban-4--apakah-dataset-harus-dibuat-manual) |
| 6 | Standar dokumen? | Belum ada | Usulan paket dokumen di 12.3 | [12.3](#123-pertanyaan-6--standar-dokumen-belum-ada-ketentuan) |
| 7 | Deploy publik? | Ya, wajib | VPS + domain + HTTPS | [12.4](#124-pertanyaan-7--deployment-publik-wajib) |

### 12.1 Pertanyaan 1 — implikasi tambahan pembayaran sungguhan

Selain yang dibahas di Bagian 3, pembayaran sungguhan **mengubah prioritas** beberapa fitur menjadi wajib: halaman legal, dashboard admin, rekonsiliasi, notifikasi email transaksi (bukti pembayaran), dan pencatatan audit (`credit_transactions` tidak boleh dihapus/diedit; koreksi dilakukan dengan transaksi baru).

### 12.2 Pertanyaan 2 — mitra

Lihat [7.8](#78-saran-mitra-menjawab-bagian-19-no-2). Targetkan **LoI sudah ditandatangani di akhir minggu pertama** agar UAT minggu ketiga terjadwal.

### 12.3 Pertanyaan 6 — standar dokumen (belum ada ketentuan)

Usulan paket dokumen yang bisa diajukan ke dosen untuk disetujui. Setiap dokumen mengacu pada standar yang dikenal sehingga mudah dinilai:

| Mata Kuliah | Dokumen | Acuan |
|---|---|---|
| Semua | **SRS (Spesifikasi Kebutuhan Perangkat Lunak)**: kebutuhan fungsional & non-fungsional, use case, MoSCoW | ISO/IEC/IEEE 29148 (atau IEEE 830 sebagai template sederhana) |
| Desain dan Penggunaan API | `openapi.yaml`, **Dokumen Desain API** (resource, versioning, auth, rate limit, error RFC 7807, webhook, kebijakan tier), diagram arsitektur | OpenAPI 3.1, RFC 7807/9457 |
| Praktikum Desain dan Penggunaan API | Kode sumber, Postman Collection, SDK, Developer Portal, video demo | – |
| Pemrosesan Bahasa Alami | **Panduan Anotasi**, **Datasheet Dataset**, laporan pipeline preprocessing & EDA, analisis n-gram | Gebru dkk. (2021) |
| Pengenalan Pola | **Laporan eksperimen** (matriks eksperimen, F1, confusion matrix, McNemar, kalibrasi), **Model Card** | Mitchell dkk. (2019) |
| Analisis Algoritma | **Laporan kompleksitas** (Big-O tiap tahap + benchmark empiris + perbandingan alternatif + agregator) | – |
| Pengujian Perangkat Lunak | **Test Plan**, **Test Case Specification**, **Test Summary Report** (coverage, Newman, Locust, ZAP, Playwright, UAT/SUS) | ISO/IEC/IEEE 29119-3 (penerus IEEE 829) |

### 12.4 Pertanyaan 7 — deployment publik (wajib)

**Kebutuhan karena pembayaran sungguhan:** domain sendiri, HTTPS valid, server yang **selalu menyala** (webhook Midtrans bisa datang kapan saja), backup database, dan pemantauan uptime.

> [!WARNING]
> **Hugging Face Spaces gratis tidak cocok** untuk backend production proyek ini, karena Space tidur jika tidak aktif dan butuh waktu bangun. Webhook pembayaran yang datang saat server tidur bisa gagal. HF Spaces tetap boleh dipakai untuk **demo model** terpisah.

**Topologi yang direkomendasikan:**

```mermaid
flowchart LR
    U["Pengguna dan Mitra"] --> CF["DNS + CDN opsional"]
    CF --> FE["Frontend Next.js di Vercel"]
    CF --> RP["Reverse proxy Caddy atau Nginx + HTTPS"]
    subgraph VPS["VPS 4-8 GB RAM, Docker Compose"]
        RP --> API["FastAPI"]
        API --> WK["Worker antrean"]
        API --> RD[("Redis")]
        API --> PG[("PostgreSQL")]
        WK --> ML["Model ONNX: sentimen, entitas, NER"]
        API --> ML
    end
    PG --> BK["Backup harian ke penyimpanan eksternal"]
    MT["Midtrans"] -->|"webhook HTTPS"| RP
    UP["Monitor uptime eksternal"] --> RP
```

**Perkiraan kebutuhan & biaya** (indikatif, cek harga terbaru penyedia):

| Komponen | Pilihan | Perkiraan Biaya |
|---|---|---|
| VPS | 2 vCPU, 4 GB RAM (minimal) atau 8 GB (nyaman untuk 3 model ONNX + Postgres + Redis); penyedia lokal maupun global | Sekitar Rp100–300 ribu/bulan |
| Domain | `.my.id` / `.id` / `.com` | Puluhan hingga ratusan ribu rupiah/tahun |
| Frontend | Vercel / Netlify (tier gratis) | Rp0 |
| HTTPS | Let's Encrypt (otomatis via Caddy) | Rp0 |
| Email transaksional | Layanan email dengan tier gratis | Rp0 |
| Monitor uptime | Layanan monitor uptime tier gratis | Rp0 |

**Estimasi memori model** (setelah ONNX + INT8, per model base): sekitar 120–200 MB. Tiga model (sentimen, entitas, NER) ditambah runtime masih muat di VPS 4 GB, tetapi 8 GB memberi ruang aman untuk worker paralel dan database.

**Checklist deployment:**

- [ ] Docker Compose untuk semua layanan, `.env` tidak masuk repo.
- [ ] Migrasi database dengan Alembic.
- [ ] HTTPS otomatis, redirect HTTP → HTTPS.
- [ ] Backup PostgreSQL harian + uji pemulihan sekali.
- [ ] Log terpusat sederhana + pemantauan uptime.
- [ ] Rate limit di level aplikasi dan reverse proxy.
- [ ] CI/CD: test → build image → deploy ke staging → deploy ke production (manual approval).

---

## 13. Dampak ke Scope & Rencana Waktu

### 13.1 MoSCoW revisi

| Prioritas | Fitur |
|---|---|
| **Must** | Validasi URL berlapis + katalog error; scraper generik + parser Tier A (minimal 5 portal); fallback input teks; pipeline NLP; IndoBERT 2 tahap + TF-IDF/LR; agregasi net tone; label + confidence + distribusi; wordcloud, top 15 kata, bigram/trigram per kelas; login + 3 kredit gratis; **mekanisme reserve/commit kredit**; Partner API (API key, rate limit, kuota); **Midtrans production + sandbox staging**; **halaman legal**; **dashboard admin minimal**; OpenAPI + Postman; dataset berita (test set wajib); unit, integration, API, security (SSRF) test; deployment publik |
| **Should** | Sentimen entitas (model sentence-pair); Dashboard Mitra (unggah CSV, rekap, ekspor); batch + webhook; highlight kalimat + alur sentimen + judul vs isi; explainability LR; feedback; developer portal; status page; SDK Python; load test; E2E; UAT dengan mitra |
| **Could** | Perbandingan framing; ringkasan TextRank; kata kunci YAKE; kategori berita; Integrated Gradients; laporan PDF berkala; integrasi Google Sheets; Prometheus/Grafana; monitoring isu versi mini |
| **Won't (sekarang)** | Browser extension; monitoring isu penuh; retraining otomatis; deteksi emosi; aplikasi mobile; multi-bahasa |

### 13.2 Rencana 21 hari (revisi)

| Fase | Hari | Aktivitas Utama | Tonggak (Milestone) |
|---|---|---|---|
| **Sprint 0** | 1–2 | Kunci scope, Panduan Anotasi v1.0, `openapi.yaml`, ERD, wireframe, repo + CI + Docker Compose, **daftar akun Midtrans (sandbox)**, beli domain & VPS, kirim proposal ke calon mitra | Dokumen desain, repo siap |
| **Sprint 1** | 3–8 | Kalibrasi anotasi (hari 3–4) → anotasi utama + test set (hari 5–8); scraper + validasi URL + parser Tier A; pipeline NLP; baseline TF-IDF/LR; fine-tune tahap 1 (SmSA); skeleton API (auth, API key, rate limit, reserve kredit); frontend dasar; **deploy landing + harga + halaman legal (hari 7)**; **ajukan aktivasi Midtrans production (hari 7–8)**; **LoI mitra** | Dataset v1, baseline, website live, aktivasi diajukan |
| **Sprint 2** | 9–14 | Fine-tune tahap 2 + perbandingan model + kalibrasi; agregator + validasi 200 artikel; NER + anotasi entitas + model entitas; endpoint analisis lengkap; halaman hasil; integrasi Midtrans sandbox → production; dashboard admin; unit + integration test | Model final, analisis lengkap, pembayaran berjalan |
| **Sprint 3** | 15–19 | Dashboard Mitra + batch + webhook; developer portal + Postman + SDK; analisis kompleksitas + benchmark; load test, security test, E2E, behavioral test; smoke test pembayaran production; perbaikan | Sistem lengkap ter-deploy |
| **Sprint 4** | 20–21 | **UAT dengan mitra** (SUS + wawancara), perbaikan, laporan per mata kuliah, video demo, slide | Laporan akhir |

### 13.3 Jika tetap harus 14 hari

Pertahankan semua **Must**, lalu:

- Sentimen entitas → versi **baseline** (entitas mewarisi label kalimat) tanpa anotasi Tugas 2 penuh; cukup 300 pasangan untuk evaluasi.
- Dataset → test set 600 kalimat + 100 artikel; data latih berita 1.500 kalimat.
- Dashboard Mitra → tabel riwayat + ekspor CSV saja; tanpa batch/webhook.
- Pembayaran → tetap production, tetapi hanya paket kredit web; paket mitra dibayar via tautan pembayaran manual.
- Aktivasi Midtrans harus diajukan **paling lambat hari ke-5**.

---

## 14. Referensi

1. Angelidis, S., & Lapata, M. (2018). Multiple Instance Learning Networks for Fine-Grained Sentiment Analysis. *Transactions of the ACL*, 6, 17–31.
2. Artstein, R., & Poesio, M. (2008). Inter-Coder Agreement for Computational Linguistics. *Computational Linguistics*, 34(4).
3. Balahur, A., Steinberger, R., Kabadjov, M., dkk. (2010). Sentiment Analysis in the News. *Proceedings of LREC 2010*.
4. Barbaresi, A. (2021). Trafilatura: A Web Scraping Library and Command-Line Tool for Text Discovery and Extraction. *ACL-IJCNLP 2021: System Demonstrations*.
5. Bastan, M., Koupaee, M., Son, Y., Sicoli, R., & Balasubramanian, N. (2020). Author's Sentiment Prediction (PerSenT). *COLING 2020*.
6. Bučar, J., Žnidaršič, M., & Povh, J. (2018). Annotated News Corpora and a Lexicon for Sentiment Analysis in Slovene (SentiNews). *Language Resources and Evaluation*, 52.
7. Campos, R., Mangaravite, V., Pasquali, A., dkk. (2020). YAKE! Keyword Extraction from Single Documents Using Multiple Local Features. *Information Sciences*, 509.
8. Cohen, J. (1960). A Coefficient of Agreement for Nominal Scales. *Educational and Psychological Measurement*, 20(1).
9. Dietterich, T. G. (1998). Approximate Statistical Tests for Comparing Supervised Classification Learning Algorithms. *Neural Computation*, 10(7).
10. Gebru, T., Morgenstern, J., Vecchione, B., dkk. (2021). Datasheets for Datasets. *Communications of the ACM*, 64(12).
11. Gilardi, F., Alizadeh, M., & Kubli, M. (2023). ChatGPT Outperforms Crowd Workers for Text-Annotation Tasks. *PNAS*, 120(30).
12. Godbole, N., Srinivasaiah, M., & Skiena, S. (2007). Large-Scale Sentiment Analysis for News and Blogs. *ICWSM 2007*.
13. Guo, C., Pleiss, G., Sun, Y., & Weinberger, K. Q. (2017). On Calibration of Modern Neural Networks. *ICML 2017*.
14. Gururangan, S., Marasović, A., Swayamdipta, S., dkk. (2020). Don't Stop Pretraining: Adapt Language Models to Domains and Tasks. *ACL 2020*.
15. Hamborg, F., & Donnay, K. (2021). NewsMTSC: A Dataset for (Multi-)Target-dependent Sentiment Classification in Political News Articles. *EACL 2021*.
16. Hutto, C., & Gilbert, E. (2014). VADER: A Parsimonious Rule-based Model for Sentiment Analysis of Social Media Text. *ICWSM 2014*.
17. Koto, F., & Rahmaningtyas, G. Y. (2017). InSet Lexicon: Evaluation of a Word List for Indonesian Sentiment Analysis in Microblogs. *IALP 2017*. *(Koreksi sitasi InSet pada dokumen sebelumnya.)*
18. Koto, F., Rahimi, A., Lau, J. H., & Baldwin, T. (2020). IndoLEM and IndoBERT: A Benchmark Dataset and Pre-trained Language Model for Indonesian NLP. *COLING 2020*.
19. Landis, J. R., & Koch, G. G. (1977). The Measurement of Observer Agreement for Categorical Data. *Biometrics*, 33(1).
20. McDonald, R., Hannan, K., Neylon, T., Wells, M., & Reynar, J. (2007). Structured Models for Fine-to-Coarse Sentiment Analysis. *ACL 2007*.
21. Mihalcea, R., & Tarau, P. (2004). TextRank: Bringing Order into Texts. *EMNLP 2004*.
22. Mitchell, M., Wu, S., Zaldivar, A., dkk. (2019). Model Cards for Model Reporting. *FAT\* 2019*.
23. Pang, B., & Lee, L. (2004). A Sentimental Education: Sentiment Analysis Using Subjectivity Summarization Based on Minimum Cuts. *ACL 2004*.
24. Pöttker, H. (2003). News and Its Communicative Quality: The Inverted Pyramid—When and Why Did It Appear? *Journalism Studies*, 4(4).
25. Ribeiro, M. T., Wu, T., Guestrin, C., & Singh, S. (2020). Beyond Accuracy: Behavioral Testing of NLP Models with CheckList. *ACL 2020*.
26. Salsabila, N. A., Winatmoko, Y. A., Septiandri, A. A., & Jamal, A. (2018). Colloquial Indonesian Lexicon. *IALP 2018*.
27. See, A., Liu, P. J., & Manning, C. D. (2017). Get To The Point: Summarization with Pointer-Generator Networks. *ACL 2017*.
28. Settles, B. (2009). Active Learning Literature Survey. *Computer Sciences Technical Report 1648*, University of Wisconsin–Madison.
29. Strapparava, C., & Mihalcea, R. (2007). SemEval-2007 Task 14: Affective Text. *SemEval 2007*.
30. Sundararajan, M., Taly, A., & Yan, Q. (2017). Axiomatic Attribution for Deep Networks (Integrated Gradients). *ICML 2017*.
31. Taboada, M., Brooke, J., Tofiloski, M., Voll, K., & Stede, M. (2011). Lexicon-Based Methods for Sentiment Analysis. *Computational Linguistics*, 37(2).
32. Wilie, B., Vincentio, K., Winata, G. I., dkk. (2020). IndoNLU: Benchmark and Resources for Evaluating Indonesian Natural Language Understanding. *AACL-IJCNLP 2020*.
33. Winata, G. I., Aji, A. F., Cahyawijaya, S., dkk. (2023). NusaX: Multilingual Parallel Sentiment Dataset for 10 Indonesian Local Languages. *EACL 2023*.
34. Wongso, W., Setiawan, D. S., Limcorn, S., & Joyoadikusumo, A. (2024). NusaBERT: Teaching IndoBERT to be Multilingual and Multicultural. *arXiv:2403.01817*.
35. Yang, Z., Yang, D., Dyer, C., He, X., Smola, A., & Hovy, E. (2016). Hierarchical Attention Networks for Document Classification. *NAACL 2016*.

Sumber praktis: dokumentasi resmi Midtrans (aktivasi akun, Snap, HTTP Notification), direktori perusahaan pers Dewan Pers (dewanpers.or.id/data/perusahaanpers), dokumentasi trafilatura, Hugging Face (IndoNLU, IndoBERT, NusaBERT), dan Label Studio.

---

## 15. Langkah Berikutnya

**Minggu ini (urut prioritas):**

1. **Rapat tim (1 jam)**: setujui dokumen ini, putuskan 21 atau 14 hari, tetapkan pemilik akun Midtrans dan pembagian peran.
2. **Konsultasikan ke dosen**: pembayaran sungguhan (dan pemilik akun), paket dokumen di [12.3](#123-pertanyaan-6--standar-dokumen-belum-ada-ketentuan), dan rencana mitra.
3. **Salin Bagian 9** menjadi `docs/panduan-anotasi-v1.md`, siapkan Label Studio, dan jalankan **putaran kalibrasi pertama** (100 kalimat).
4. **Kirim proposal** ke humas kampus dan dosen Ilmu Komunikasi; minta LoI.
5. **Daftar akun Midtrans**, beli domain, siapkan VPS; targetkan **landing + harga + halaman legal live di hari ke-7**.
6. Draf `openapi.yaml` yang sudah memuat endpoint baru: `POST /v1/analyses/batch`, `GET /v1/batches/{id}`, field `entities`, katalog error, header kuota, dan konvensi webhook.

---

*Dokumen ini melengkapi [analisis-ide-proyek-pjbl.md](analisis-ide-proyek-pjbl.md). Jika terdapat perbedaan, keputusan di dokumen ini yang berlaku. Syarat dan biaya layanan pihak ketiga (Midtrans, hosting, domain) dapat berubah; selalu cek sumber resmi sebelum mengambil keputusan.*

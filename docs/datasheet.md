# Datasheet for Dataset — Kabarindong Indonesian News Sentiment Corpus (`v2.0`)

> Dokumen ini mengikuti kerangka *Datasheets for Datasets* (Gebru et al., 2021) sebagai acuan resmi pengembangan model NLP **Kabarindong** (Tahap 0 Linear SVM hingga kesiapan Upgrade 3 IndoBERT).

---

## 1. Motivasi & Tujuan

- **Untuk apa dataset ini dibuat?**  
  Melatih dan mengevaluasi model klasifikasi **polaritas isi (*event polarity*)** pada kalimat berita online berbahasa Indonesia (`positive`, `neutral`, `negative`), serta menyetel dan mengevaluasi modul **agregasi sentimen tingkat artikel penuh** (`backend/app/analysis/aggregator.py`).
- **Mengapa dataset ulasan media sosial (seperti IndoNLU SmSA) saja tidak cukup?**  
  Ulasan media sosial didominasi opini pribadi beremosi eksplisit dengan proporsi kelas sangat timpang (`58,3%` positif vs hanya `10,4%` netral). Berita jurnalistik formal Indonesia hampir selalu ditulis bernada objektif, dengan kelas netral/prosedural sekitar sepertiga korpus, sehingga penilaian sentimen harus didasarkan pada **peristiwa/keadaan yang diberitakan** (`docs/panduan-anotasi-v1.md`).
- **Siapa pembuatnya?**  
  Tim PjBL **Kabarindong** (`Gentaa11/kabarindong`).

---

## 2. Komposisi Dataset

Dataset final disimpan lokal pada `ml/data/final/` (diabaikan oleh `ml/data/.gitignore` karena kepatuhan lisensi pada repositori publik) dengan **4 split yang terpisah ketat berdasarkan `article_id` (`0` kebocoran antar-split; total 2.382 artikel unik)**.

### 2.1 Ringkasan Split & Distribusi Kelas

| Split (`ml/data/final/`) | Unit | Total Bersih | Artikel Unik | `positive` | `neutral` | `negative` | Rata-rata Panjang |
|---|---|---:|---:|---:|---:|---:|---:|
| `train.csv` | Kalimat | **2.124** | 1.454 | 748 (35,2%) | 665 (31,3%) | 711 (33,5%) | 18,1 kata |
| `val.csv` | Kalimat | **375** | 259 | 125 (33,3%) | 124 (33,1%) | 126 (33,6%) | 18,1 kata |
| `test_news.csv` | Kalimat | **597** | 423 | 199 (33,3%) | 208 (34,8%) | 190 (31,8%) | 18,2 kata |
| `articles_eval.csv` | Artikel isi penuh | **246** | 246 | 92 (37,4%) | 71 (28,9%) | 83 (33,7%) | 325,6 kata (42–1.903) |

**Dataset Pembanding Lintas-Domain (IndoNLU SmSA — `ml/data/smsa/`):**

| Split SmSA | Total | `positive` | `neutral` | `negative` | Rata-rata Panjang |
|---|---:|---:|---:|---:|---:|
| `train_preprocess.tsv` | 11.000 | 6.416 (58,3%) | 1.148 (10,4%) | 3.436 (31,2%) | 32,9 kata |
| `valid_preprocess.tsv` | 1.260 | 735 (58,3%) | 131 (10,4%) | 394 (31,3%) | 32,5 kata |
| `test_preprocess.tsv` | 500 | 208 (41,6%) | 88 (17,6%) | 204 (40,8%) | 24,9 kata |

### 2.2 Distribusi 7 Kategori Berita (Total 3.096 Kalimat `Train + Val + Test`)

| Kategori Kanonik | Jumlah Kalimat | Persentase |
|---|---:|---:|
| `ekonomi` | 534 | 17,2% |
| `politik` | 487 | 15,7% |
| `hukum` | 443 | 14,3% |
| `teknologi_internasional` | 442 | 14,3% |
| `olahraga` | 435 | 14,0% |
| `bencana_lingkungan_kesehatan` | 406 | 13,1% |
| `pendidikan` | 349 | 11,3% |

### 2.3 Distribusi Posisi Kalimat & Portal
- **Posisi kalimat (3.096 kalimat):** `title` = 402 (13,0%), `lead` = 1.375 (44,4%), `body` = 1.319 (42,6%). Proporsi `title + lead` sebesar 57,4% menjaga kalimat tetap padat konteks dan berdiri sendiri.
- **Panjang kalimat berita:** minimum 6 kata (35 karakter), rata-rata 18,1 kata (129,3 karakter), maksimum 34 kata (255 karakter).
- **Portal utama (gabungan arsip bersih + RSS 2026):** Kumparan (730), CNBC Indonesia (422), CNN Indonesia (384), Suara (371), Okezone (636 across subdomains), Tempo (220+), JawaPos (98), ANTARA News, dan Republika.

### 2.4 Skema Kolom
- **Split Kalimat (`train.csv`, `val.csv`, `test_news.csv`):**  
  `sentence_id`, `article_id`, `url`, `portal`, `category`, `position`, `sentence_index`, `title_context`, **`raw_text`**, `label`, `gold_label_id`, `notes`.
- **Split Artikel (`articles_eval.csv`):**  
  `article_id`, `url`, `portal`, `category`, `title`, `lead_preview`, **`full_content`**, `sentence_count`, `label`, `gold_article_label_id`, `notes`.
- **Aturan Emas (`raw_text` utuh):** Kolom `raw_text` dan `full_content` disimpan utuh tanpa stemming, tanpa lowercasing, dan tanpa stopword removal sehingga siap dipakai ulang untuk *fine-tuning* IndoBERT pada Upgrade 3.

---

## 3. Proses Pengumpulan & Pembersihan Data

1. **Pembersihan Arsip Lokal (`ml/data/clean_indonesian_news.py`):**
   - Sumber mentah: `iqballx/indonesian_news_datasets` (`32.735` artikel, 738 MB termasuk kolom embedding).
   - Pembersihan menghasilkan **26.226 artikel berita bersih (59,93 MB)** dengan membuang `6.509` baris tidak layak:
     - 2.152 kanal SEO/non-berita Kumparan (`berita-terkini`, `ragam-info`, `kabar-harian`, dll.)
     - 1.802 URL non-*hard-news* (gaya hidup, hiburan, otomotif, resep, zodiak, cek-fakta)
     - 612 judul non-berita (kunci jawaban sekolah, sinonim/KBBI, tips, panduan) & 292 *listicle*
     - 588 terlalu pendek setelah dibersihkan, 501 konten kosong, 476 advertorial (`INFO NASIONAL`, `ADV`), 79 duplikat, 7 judul pendek.
   - Perbaikan teks: dekode HTML, hapus tag HTML, hapus boilerplate (`Pilihan Editor:`, `Baca Juga:`, `ADVERTISEMENT`, `SCROLL TO CONTINUE`, `Foto:`, `Editor:`, `Pewarta:`), hapus dateline media, dan perbaiki batas kalimat menempel tanpa spasi (terutama pada arsip Tempo).
2. **Pengumpulan Berita Terkini 2026 via RSS Resmi (`ml/data/scrape_news_v2.py`):**
   - Mengambil artikel dari 5 portal berita resmi Indonesia (ANTARA News, CNN Indonesia, Republika, CNBC Indonesia, Tempo) menggunakan `trafilatura`, menghasilkan **357 artikel bersih** yang melewati filter pembersihan yang sama.
3. **Seleksi Kalimat & Artikel (`ml/data/build_annotation_v2.py`):**
   - Membuang kalimat dengan tanda kutip tidak berpasangan, pola teks-link hilang, subjudul menempel, awalan kata ganti gantung tanpa konteks, URL/nomor telepon, dan *near-duplicate* (5-gram shingle Jaccard ≥ 0,50 → **0 pasang near-duplicate** di seluruh 3.096 kalimat).
   - Audit akhir pada seluruh split final memastikan **0 residual HTML**, **0 residual boilerplate**, dan **0 kalimat berbahasa Inggris**.

---

## 4. Proses Anotasi & Kontrol Kualitas

1. **Pedoman Anotasi:**  
   Seluruh pelabelan mengacu pada **20 Aturan Polaritas Isi (`R1–R20`)** di [docs/panduan-anotasi-v1.md](panduan-anotasi-v1.md) dengan 4 kelas (`POSITIF`, `NEGATIF`, `NETRAL`, `BUANG`) dan tingkat keyakinan (`1` = ragu, `2` = cukup yakin, `3` = sangat yakin).
2. **Alur Pelabelan 2 Tahap & Adjudikasi Kasus Batas:**
   - **Tahap 1 (Pelabelan Awal Terstruktur per Batch):** Dilakukan pada 2.500 kalimat `train_val`, 600 kalimat `test`, dan 250 artikel `artikel_full` (membaca judul + seluruh `full_content`) tanpa menyertakan kolom `prelabel_auto` untuk menghindari bias penjangkaran.
   - **Tahap 2 (Adjudikasi Terfokus pada 231 Kasus Batas):** Seluruh baris bertanda `confidence = 1` dan `BUANG` (**99 baris `train_val` + 100 baris `test` + 32 artikel `artikel_full` = 231 baris**) dikumpulkan ke workbook review dan ditinjau ulang secara independen, menghasilkan **66 koreksi label (28,6%)** serta membuang **8 baris `BUANG`** (1 `train_val`, 3 `test`, 4 `artikel_full`).
3. **Audit Konsistensi Konteks Artikel (`lead_preview` vs `full_content`):**  
   Perbandingan pelabelan pada 250 artikel memakai 3 kalimat pembuka (`lead_preview`) vs isi lengkap (`full_content`) menunjukkan kesepakatan **90,8% (227/250; Cohen's Kappa = `0,863`)**, dengan **23 artikel (9,2%)** terkoreksi setelah membaca isi lengkap. Karena sistem produksi Kabarindong mengagregasi artikel penuh, label berbasis `full_content` digunakan sebagai kunci evaluasi final `articles_eval.csv`.
4. **Kalibrasi Multi-Anotator (`kalibrasi_100`):**  
   `[Placeholder: Hasil Kalibrasi Tim — dapat diisi setelah sesi kalibrasi silang 6 anotator pada ml/data/v2/kalibrasi_100_v2.csv dijalankan menggunakan ml/data/compute_kappa_and_split.py]`.

---

## 5. Kurasi Sumber Daya NLP (`T18`)

- **`backend/app/nlp/resources/slang_dict.json` (323 entri):** Diperluas melalui impor tersaring ketat dari *Colloquial Indonesian Lexicon* (`nasalsabila/kamus-alay`, Salsabila et al., 2018). Setiap entri baru wajib memiliki padanan KBBI (`In-dictionary == 1`), tidak termasuk kamus kata dasar baku Sastrawi maupun stopword/negasi, dan tidak bentrok dengan singkatan/kosakata berita formal.
- **`backend/app/nlp/resources/stopwords_news.txt` (169 kata):** Dipoles khusus untuk Jalur 2 Visualisasi Leksikal K7 berdasarkan temuan frekuensi kata jurnalistik non-informatif dari `ml/notebooks/01_kabarindong_nlp_full_pipeline.ipynb`, dengan jaminan 0 irisan terhadap `NEGATION_WORDS` maupun kata sentimen kunci.

---

## 6. Lisensi, Privasi & Kepatuhan Etika

Mengacu pada audit lengkap di [ml/data/licenses.md](../ml/data/licenses.md):
- **Arsip `iqballx/indonesian_news_datasets`:** Lisensi **CC-BY-NC 4.0 (Non-Commercial)** — sah untuk riset & proyek akademik PjBL. Jika aplikasi dikomersialkan penuh di luar ruang lingkup akademik, data latih wajib diganti 100% dengan sumber berizin komersial.
- **IndoNLU SmSA:** Lisensi **MIT** (Wilie et al., 2020).
- **Colloquial Indonesian Lexicon (`kamus-alay`):** Sumber riset terbuka (Salsabila et al., 2018).
- **Artikel RSS Portal Berita:** Hak cipta teks asli tetap milik penerbit masing-masing; tidak ada file dataset mentah yang di-commit ke repositori publik GitHub, dan pada aplikasi produksi hanya ditampilkan cuplikan `text_snippet <= 240` karakter beserta tautan URL asli.

---

## 7. Keterbatasan & Rekomendasi Penggunaan

1. **Cakupan Waktu:** Mayoritas artikel arsip berasal dari 2018–2023 dan dilengkapi 357 artikel 2026; topik baru pasca-2026 dapat memunculkan istilah/entitas baru (*out-of-vocabulary*) sehingga perlu pembaruan berkala.
2. **Sarkasme & Konteks Antar-Kalimat:** Model klasik berbasis TF-IDF + Linear SVM menilai kalimat secara independen sehingga kalimat sarkastik halus atau sangat bergantung pada paragraf sebelumnya masih menjadi tantangan utama (solusi jangka panjang: *fine-tuning* IndoBERT di Upgrade 3 memakai kolom `raw_text` yang sudah dijaga utuh).
3. **Pembatasan Komersial:** Karena sebagian korpus latih berasal dari dataset berlisensi `CC-BY-NC 4.0`, model yang dilatih dari korpus ini ditujukan untuk evaluasi akademik PjBL dan purwarupa non-komersial.
4. **Artefak Teks Tautan Hilang dari Arsip Sumber (~4%):** Sekitar 4% kalimat pada arsip berita lama (`train.csv`: 86/2.124; `test_news.csv`: 24/597) memiliki tanda kurung kosong `( )` atau spasi sebelum tanda baca akibat kata bertautan (*hyperlink*) yang sudah terhapus sejak korpus mentah `iqballx/indonesian_news_datasets`. Baris tersebut sengaja dipertahankan demi menjaga keutuhan data uji dan merepresentasikan kondisi teks hasil ekstraksi web nyata.
5. **Deduplikasi Pembanding IndoNLU SmSA:** Audit kebersihan menemukan 67 baris duplikat internal dan 14 kalimat yang muncul sekaligus pada `train_preprocess.tsv` dan `valid_preprocess.tsv` (0 irisan terhadap `test_preprocess.tsv`). Seluruh 81 baris tersebut disaring dari set latih SmSA pada `ml/notebooks/01_kabarindong_nlp_full_pipeline.ipynb` (`11.000` → `10.919` baris unik bersih) sebelum pemodelan.

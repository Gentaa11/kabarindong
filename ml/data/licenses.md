# Audit Lisensi & Sitasi Dataset — Kabarindong (`OQ-08`)

> Dokumen audit lisensi resmi untuk seluruh dataset publik dan sumber korpus berita yang digunakan dalam pengembangan dan evaluasi **Kabarindong** (Tahap 0 SVM-First hingga kesiapan Upgrade 3 IndoBERT).

---

## 1. Ringkasan Lisensi Dataset Publik

| No | Dataset / Sumber | Repositori Resmi | Lisensi | Penggunaan di Kabarindong | Catatan Kepatuhan |
|---|---|---|---|---|---|
| 1 | **IndoNLU — SmSA** (`smsa_doc-sentiment-prosa`) | `IndoNLP/indonlu` (GitHub & Hugging Face `indonlp/indonlu`) | **MIT License** | Fondasi kosakata sentimen umum Indonesia (±11.000 train, ±1.260 valid, 500 test) | Aman untuk riset akademik & komersial dengan menyertakan atribusi lisensi MIT & sitasi Wilie et al. (2020). |
| 2 | **NusaX-ID** (subset `indonesian`) | `IndoNLP/nusax` (GitHub & Hugging Face `IndoNLP/nusax`) | **CC-BY-SA 4.0** (data) / Apache-2.0 (kode) | Data tambahan/pembanding evaluasi sentimen umum Bahasa Indonesia | Wajib mencantumkan atribusi Winata et al. (2023). Jika dataset turunan didistribusikan ulang, wajib mengikuti ketentuan *ShareAlike*. |
| 3 | **Indonesian Newspapers 2018** | Hugging Face `indonesian-nlp/id_newspapers_2018` | **CC-BY 4.0** *(hak cipta teks asli tetap pada penerbit media)* | Sumber kandidat kalimat berita historis (Detik, Kompas, Tempo, CNN ID, Sindo, Republika, Poskota) | Tidak menerbitkan ulang artikel penuh; hanya diambil cuplikan kalimat untuk pelatihan/evaluasi internal. |
| 4 | **Indonesian News Datasets** (`data.csv`) | Hugging Face `iqballx/indonesian_news_datasets` | **CC-BY-NC 4.0** *(Non-Commercial)* | Sumber kandidat artikel berita untuk riset & anotasi PjBL akademik (`data.csv` saja, bukan embeddings) | **PERHATIAN (`NC`)**: Aman untuk proyek akademik PjBL. Jika aplikasi dikomersialkan penuh di luar ruang lingkup akademik, data latih wajib diganti 100% dengan sumber non-NC (RSS berizin / korpus publik komersial). |
| 5 | **RSS Resmi Portal Berita Indonesia** (Antara, CNN Indonesia, Republika, Tempo) | Umpan RSS publik masing-masing portal | Hak cipta milik masing-masing penerbit berita | Pengumpulan kandidat artikel berita terkini lintas 7 kategori (150–300 artikel) | Hormati `robots.txt`/batas rate; tidak mempublikasikan ulang isi artikel penuh (di produksi hanya tampil `text_snippet ≤ 240` karakter + tautan asli). |
| 6 | **InSet (Indonesian Sentiment Lexicon)** | `fajri91/InSet` (GitHub) | Terbuka untuk riset akademik (Koto & Rahmaningtyas, 2017) | *Pre-labeling* awal pada `train_val_2500.csv` & baseline leksikon pembanding | Wajib mencantumkan sitasi Koto & Rahmaningtyas (2017). **Dilarang** digunakan sebagai pre-label pada `test_600.csv`. |

---

## 2. Kebijakan Penyimpanan Data di Repositori Publik

1. Repositori `Gentaa11/kabarindong` bersifat **Public**.
2. File mentah berukuran besar (`*.csv`, `*.tsv` hasil unduhan korpus berita) **tidak di-commit ke Git** agar tidak melanggar hak cipta distribusi ulang artikel berita maupun membebani ukuran repositori; yang masuk ke Git adalah skrip pengumpulan (`collect_corpus.py`, `dedup_minhash.py`, `prelabel_to_sheets.py`) dan metadata dokumentasi.
3. Kolom `raw_text` dan `article_id` pada hasil anotasi Google Sheets **wajib dijaga utuh** (tanpa stemming / penghapusan stopword) agar siap digunakan pada Upgrade 3 (IndoBERT).

---

## 3. Daftar Sitasi Akademik (BibTeX)

```bibtex
@inproceedings{wilie2020indonlu,
  title     = {IndoNLU: Benchmark and Resources for Evaluating Indonesian Natural Language Understanding},
  author    = {Bryan Wilie and Karissa Vincentio and Genta Indra Winata and Samuel Cahyawijaya and Xiaohong Li and Zhi Yuan Lim and Sidik Soleman and Rahmad Mahendra and Pascale Fung and Syafri Bahar and Ayu Purwarianti},
  booktitle = {Proceedings of the 1st Conference of the Asia-Pacific Chapter of the Association for Computational Linguistics and the 10th International Joint Conference on Natural Language Processing (AACL-IJCNLP)},
  year      = {2020},
  pages     = {843--857}
}

@inproceedings{winata-etal-2023-nusax,
  title     = {NusaX: Multilingual Parallel Sentiment Dataset for 10 Indonesian Local Languages},
  author    = {Winata, Genta Indra and Aji, Alham Fikri and Cahyawijaya, Samuel and Mahendra, Rahmad and Koto, Fajri and Romadhony, Ade and Kurniawan, Kemal and Moeljadi, David and Prasojo, Radityo Eko and Fung, Pascale and Baldwin, Timothy and Lau, Jey Han and Sennrich, Rico and Ruder, Sebastian},
  booktitle = {Proceedings of the 17th Conference of the European Chapter of the Association for Computational Linguistics (EACL)},
  year      = {2023},
  pages     = {815--834}
}

@inproceedings{koto2017inset,
  title     = {InSet Lexicon: Evaluation of a Word List for Indonesian Sentiment Analysis in Microblogs},
  author    = {Fajri Koto and Gemala Y. Rahmaningtyas},
  booktitle = {Proceedings of the 2017 International Conference on Asian Language Processing (IALP)},
  year      = {2017},
  pages     = {391--394}
}
```

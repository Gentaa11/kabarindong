# Dokumen Keputusan Kickoff — Proyek PjBL Kabarindong

| Atribut | Detail |
|---|---|
| **Nama Produk** | **Kabarindong** — Sistem Analisis Sentimen Berita Online Bahasa Indonesia (Web B2C + Partner REST API B2B) |
| **Versi Dokumen** | `v1.0` (Gelombang 0 — Hari 1) |
| **Repositori GitHub** | `https://github.com/Gentaa11/kabarindong` (Public, branch `main` terproteksi PR + 1 approval) |
| **Papan Tugas** | GitHub Projects `Kabarindong` (40 issue awal: `T01`–`T32` & `T40`–`T47`) |
| **Status Konfirmasi Dosen** | `[ ] Belum dikirim` / `[ ] Sudah dikirim` / `[ ] Disetujui` *(isi tanggal & catatan di Bagian 5)* |

---

## 1. Pembagian 7 Jalur Anggota Tim

Isi nama lengkap dan username GitHub masing-masing anggota saat rapat kickoff tim:

| Jalur | Nama Anggota | Username GitHub | Fokus Utama |
|---|---|---|---|
| **Jalur 1** | `[Isi Nama]` | `@...` | Kontrak API (`openapi.yaml`), Koordinasi Dosen & Mitra UAT, Halaman Legal/Harga/Riwayat/Checkout |
| **Jalur 2** | `[Isi Nama]` | `@...` | Korpus Berita, Pengelolaan Sprint Anotasi, Cohen's Kappa, Pipeline NLP & `lingua-py`, Datasheet |
| **Jalur 3** | `[Isi Nama]` | `@...` | Antarmuka `SentimentPredictor`, Eksperimen SVM E1–E5, Mesin Analisis K1–K8, Benchmark Big-O, Model Card |
| **Jalur 4** | `[Isi Nama]` | `@...` | Kerangka FastAPI, Validasi URL 8 Lapis, Anti-SSRF, Scraper `trafilatura`, Endpoint `/v1/analyses` |
| **Jalur 5** | `[Isi Nama]` | `@...` | Supabase (14 Tabel, Trigger 3 Kredit, RLS), Auth JWT/API Key, Kredit Atomik, QRIS Manual, Admin & Cron |
| **Jalur 6** | `[Isi Nama]` | `@...` | Frontend Next.js Static Export (`pnpm`), Login Email/Google, Form & 8 Chart K1–K8, Partner & Admin UI |
| **Jalur 7** | `[Isi Nama]` | `@...` | DevOps Rp0 (Render/Cloudflare/CI), Test Plan, HTML Fixtures, Security/Concurrency Tests, Postman/Newman |

---

## 2. Kalender Eksekusi 21 Hari

Isi kolom **Tanggal Kalender** sesuai tanggal mulai resmi tim:

| Fase / Gelombang | Hari | Tanggal Kalender | Target Utama & Checkpoint |
|---|---|---|---|
| **Gelombang 0** | Hari 1–2 | `[tgl]` – `[tgl]` | **Checkpoint 1**: Akun Rp0 aktif, `openapi.yaml` terkunci, DB 14 tabel aktif, `DummySentimentPredictor` & `mockData.ts` siap, 4 Tab Google Sheets siap |
| **Gelombang 1** | Hari 3–5 | `[tgl]` – `[tgl]` | **Checkpoint 2**: Sprint anotasi 7 orang selesai (Kappa ≥ `0,61`), modul NLP, AG-3, scraper 8 lapis, auth/kredit, UI K1–K8 (mock) & SSRF test hijau |
| **Gelombang 2** | Hari 6–9 | `[tgl]` – `[tgl]` | **Checkpoint 3 (Integrasi Besar)**: Model Linear SVM (`model.joblib`, E1–E5) menggantikan dummy, seluruh Frontend tersambung ke API asli, alur end-to-end jalan |
| **Gelombang 3** | Hari 10–12 | `[tgl]` – `[tgl]` | Deploy publik Rp0, uji nyata QRIS, CheckList ML, benchmark Big-O, coverage ≥ `75%`, Newman CI hijau |
| **Gelombang 4** | Hari 13–14 | `[tgl]` – `[tgl]` | **Checkpoint 4 (Gerbang Upgrade H14)**: Bug-bash 7 orang (0 blocker), audit 7 syarat wajib Tahap 0, rilis `v1.0.0-stage0`, keputusan Jalur Hijau/Kuning |
| **Eksekusi Pasca-Gerbang** | Hari 15–18 | `[tgl]` – `[tgl]` | **Jalur Hijau** (`T33A`–`T39A`, Upgrade 1 di balik Feature Flags) **atau** **Jalur Kuning** (`T33B`–`T39B`, stabilisasi Tahap 0) |
| **Finalisasi & Sidang** | Hari 19–21 | `[tgl]` – `[tgl]` | UAT nyata (≥ 15 responden + mitra, target SUS ≥ `70`), paket laporan 6 MK, video demo cadangan, gladi resik & rilis `v1.0.0` |

---

## 3. Keputusan Teknis & Infrastruktur Rp0 Terkunci (Hari 1)

1. **Strategi Model ML (`OQ-01`)**: **SVM-First** pada Tahap 0 (TF-IDF Word 1–2 + Char 3–5 + `LinearSVC` terkalibrasi + 5 eksperimen E1–E5 + 3 baseline + McNemar + benchmark Big-O), dengan 7 fondasi modular (`SentimentPredictor` + penyimpanan `raw_text` utuh) yang siap di-upgrade ke IndoBERT (Upgrade 3).
2. **Keputusan Hosting Backend (`OQ-07` — Hasil Smoke-Test Hari 1)**:
   - Pada uji Hari ke-1, SDK **Docker di Hugging Face Spaces berstatus `Paid` (terkunci)** untuk akun gratis.
   - Sesuai rencana cadangan (`Plan B / Opsi B1`), tim resmi mengaktifkan **Render.com Free Web Service** (`Singapore`, Docker, `512 MB RAM`, Rp0 tanpa kartu kredit).
   - URL smoke-test publik aktif: **`https://kabarindong-api.onrender.com`** (endpoint `/v1/health` terverifikasi `200 OK`).
   - *Catatan eskalasi*: Anggota tim memiliki **GitHub Student Developer Pack (Microsoft Azure for Students — kredit USD 100 tanpa kartu kredit)** sebagai jalur migrasi *seamless* jika kelak membutuhkan server tanpa *cold start* atau masuk Upgrade 3 (IndoBERT).
3. **Database, Auth & Storage**: **Supabase Free** (`ap-southeast-1`, Singapore) — Login **Email (wajib verifikasi)** + **Google OAuth** aktif sejak Hari 1; 2 bucket Storage privat (`qris-assets` dan `payment-proofs`).
4. **Hosting Frontend**: **Cloudflare Pages** (Next.js Static Export `output: "export"`).
5. **Keamanan Repo Public**: File `.env`, `.env.*`, dan `.agents/` diabaikan di `.gitignore`; tidak ada rahasia atau kredensial yang boleh di-commit ke Git.

---

## 4. Keputusan Bisnis, Harga Sementara & Operasional QRIS (`OQ-03`, `OQ-04`)

### 4.1 Daftar Harga Sementara Tahap 0
*Dapat disesuaikan sebelum Hari ke-10 berdasarkan persetujuan tim dan dosen.*

| Kanal | Nama Paket | Harga | Kuota / Kredit | Masa Berlaku / Batas |
|---|---|---|---|---|
| **Web B2C** | Bonus Pendaftaran | Gratis (Rp0) | **3 kredit** | Otomatis saat email/Google terverifikasi (1× per akun) |
| **Web B2C** | **Paket Hemat** | **Rp10.000** | **10 kredit** | Kredit sekali beli (tidak hangus selama proyek berjalan) |
| **Web B2C** | **Paket Reguler** | **Rp35.000** | **50 kredit** | Kredit sekali beli |
| **Partner API B2B** | **API Sandbox** *(by approval)* | Gratis (Rp0) | **100 req/bulan** | Khusus uji coba & integrasi mitra terverifikasi |
| **Partner API B2B** | **API Basic** *(by approval)* | **Rp149.000** | **2.000 req/bulan** | Akses penuh `/v1/*` dengan `X-API-Key` |

### 4.2 Operasional Verifikasi Pembayaran QRIS Manual
* **Penanggung Jawab Rekening QRIS UMI**: `[Isi Nama Anggota Penanggung Jawab]`
* **Status Aset QRIS Hari 1–9**: Menggunakan gambar contoh sementara (`qris-assets/qris-static.png`) selama pengembangan lokal; wajib diganti gambar QRIS UMI asli sebelum uji nyata Hari ke-10.
* **Nomor WhatsApp Admin (`wa.me`)**: `[Isi Nomor 628xxxxxxxxxx]`
* **Jam Operasional Verifikasi Manual**: **`08.00–21.00 WIB`**, estimasi proses **maksimal `1×24 jam`** (dinyatakan eksplisit di halaman `/pricing`, `/orders/detail`, dan `/terms`; tidak ada klaim instan dan tidak ada bonus kredit sementara sebelum mutasi terverifikasi).
* **Mekanisme Rekonsiliasi**: Nominal pembayaran dikurangi kode unik 1–99 rupiah yang dijamin unik untuk pesanan aktif (`uq_orders_active_payable_amount`), masa berlaku pesanan 24 jam.

---

## 5. Catatan Konfirmasi Dosen Pengampu (`OQ-01`)

### Template Pesan Konfirmasi ke Dosen
> *"Selamat pagi/siang Pak/Bu, kami tim PjBL Kabarindong (7 orang) izin mengonfirmasi rencana implementasi proyek analisis sentimen berita online Bahasa Indonesia. Pada Tahap 0 ini kami menerapkan strategi SVM-First (TF-IDF + Linear SVM terkalibrasi dengan 5 eksperimen sistematis E1–E5, 3 baseline pembanding, uji McNemar, dan benchmark kompleksitas Big-O), pembayaran manual via QRIS usaha mikro, serta hosting Rp0 (Render Free + Supabase + Cloudflare Pages), dengan 7 fondasi arsitektur modular yang siap di-upgrade ke IndoBERT. Seluruh artefak wajib 6 mata kuliah tetap terpenuhi. Mohon arahan dan persetujuan Bapak/Ibu."*

### Log Persetujuan Dosen

| Mata Kuliah | Nama Dosen | Tanggal Konfirmasi | Status | Catatan / Arahan Dosen |
|---|---|---|---|---|
| **Pengenalan Pola** | `[Isi Nama Dosen]` | `[tgl]` | `[ ] Menunggu / Disetujui` | `[Catat arahan]` |
| **Pemrosesan Bahasa Alami** | `[Isi Nama Dosen]` | `[tgl]` | `[ ] Menunggu / Disetujui` | `[Catat arahan]` |
| **Desain & Penggunaan API** | `[Isi Nama Dosen]` | `[tgl]` | `[ ] Menunggu / Disetujui` | `[Catat arahan]` |
| **Praktikum Desain & Penggunaan API** | `[Isi Nama Dosen]` | `[tgl]` | `[ ] Menunggu / Disetujui` | `[Catat arahan]` |
| **Analisis Algoritma** | `[Isi Nama Dosen]` | `[tgl]` | `[ ] Menunggu / Disetujui` | `[Catat arahan]` |
| **Pengujian Perangkat Lunak** | `[Isi Nama Dosen]` | `[tgl]` | `[ ] Menunggu / Disetujui` | `[Catat arahan]` |

---

## 6. Target Kandidat Mitra UAT (`OQ-02`)

Proposal resmi tersedia di [proposal-mitra.md](uat/proposal-mitra.md).

| No | Kandidat Mitra | Kontak / PIC | Tanggal Kirim Proposal | Status |
|---|---|---|---|---|
| 1 | Humas Kampus | `[Nama / Kontak]` | `[tgl]` | `[ ] Belum / Terkirim / Bersedia` |
| 2 | Prodi Ilmu Komunikasi | `[Nama / Kontak]` | `[tgl]` | `[ ] Belum / Terkirim / Bersedia` |
| 3 | Lembaga Pers Mahasiswa (LPM) | `[Nama / Kontak]` | `[tgl]` | `[ ] Belum / Terkirim / Bersedia` |
| 4 | Diskominfo Daerah | `[Nama / Kontak]` | `[tgl]` | `[ ] Belum / Terkirim / Bersedia` |

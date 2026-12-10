# Implementation Plan Detail — Hari 1 & Hari 2 (Gelombang 0: Fondasi, Akun Rp0, Kontrak & Data Tiruan)

## Panduan Kerja Paralel & Klik-per-Klik untuk Tim 7 Orang (Kabarindong)

| Atribut | Detail |
|---|---|
| **Fase** | **Hari 1–2 (Gelombang 0)** dari 21 Hari Total ([IMPLEMENTATION-PLAN-kabarindong.md](IMPLEMENTATION-PLAN-kabarindong.md)) |
| **Tujuan Akhir Hari ke-2** | **Checkpoint 1 Hijau**: Semua akun Rp0 aktif, GitHub Public + Projects siap, Login Email & Google aktif di Supabase, *smoke-test* server Hugging Face Spaces & Cloudflare Pages hidup, kontrak `openapi.yaml` terkunci, data/model tiruan (`DummySentimentPredictor` & `mockData.ts`) siap, dan Google Sheets anotasi 4 tab siap untuk Hari ke-3 |
| **Beban Kerja** | **3–4 jam/hari per orang** (7 jalur berjalan paralel) |
| **Dokumen Acuan** | [PRD-kabarindong.md](../panduan-prroyek/PRD-kabarindong.md) & [TRD-kabarindong.md](../panduan-prroyek/TRD-kabarindong.md) |
| **Keputusan Terkunci** | Repo GitHub **Public**; Login **Email + Google OAuth** langsung dipasang di Hari 1–2; pakai **QRIS & harga contoh sementara** dulu (diganti QRIS asli sebelum Hari 10); folder `.agents/` sudah diabaikan di `.gitignore` |

---

## Daftar Isi

1. [Peta Jalan Hari 1–2 (Siapa Mengerjakan Apa & Jam Berapa)](#1-peta-jalan-hari-12-siapa-mengerjakan-apa--jam-berapa)
2. [Persiapan Wajib 15 Menit Pertama untuk Semua 7 Anggota](#2-persiapan-wajib-15-menit-pertama-untuk-semua-7-anggota)
3. [Panduan Klik-per-Klik: Layanan Manual di Browser (GitHub, Supabase, Google OAuth, HF Spaces, Cloudflare, Google Sheets)](#3-panduan-klik-per-klik-layanan-manual-di-browser)
   - [3.1 GitHub: Buat Repo Public, Upload Awal, Undang Tim & GitHub Projects (Jalur 7 & Jalur 1)](#31-github-buat-repo-public-upload-awal-undang-tim--github-projects)
   - [3.2 Supabase: Daftar Akun, Buat Proyek, Catat Kunci & Bucket Storage (Jalur 5)](#32-supabase-daftar-akun-buat-proyek-catat-kunci--bucket-storage)
   - [3.3 Google Cloud Console + Supabase: Pasang Tombol "Masuk dengan Google" (Jalur 5)](#33-google-cloud-console--supabase-pasang-tombol-masuk-dengan-google)
   - [3.4 Hugging Face Spaces: Daftar Akun & Smoke-Test Server Docker Gratis (Jalur 7)](#34-hugging-face-spaces-daftar-akun--smoke-test-server-docker-gratis)
   - [3.5 Cloudflare Pages: Daftar Akun & Hubungkan Website Next.js (Jalur 6 & Jalur 7)](#35-cloudflare-pages-daftar-akun--hubungkan-website-nextjs)
   - [3.6 Google Sheets: Buat 4 Tab Anotasi untuk Sprint 7 Orang (Jalur 2 & Jalur 1)](#36-google-sheets-buat-4-tab-anotasi-untuk-sprint-7-orang)
4. [Panduan Tugas Detail per Jalur — Hari 1 & Hari 2 (`T01` s.d. `T09`)](#4-panduan-tugas-detail-per-jalur--hari-1--hari-2-t01-sd-t09)
5. [Checklist Penutupan: Rapat Checkpoint 1 (Akhir Hari ke-2)](#5-checklist-penutupan-rapat-checkpoint-1-akhir-hari-ke-2)

---

## 1. Peta Jalan Hari 1–2 (Siapa Mengerjakan Apa & Jam Berapa)

Agar **tidak ada satu orang pun yang menunggu lama** bahkan di Hari ke-1, perhatikan alur sinkronisasi berikut:

```mermaid
flowchart TD
    K["HARI 1 - 30 Menit Pertama:\nRapat Kickoff 7 Orang (Pilih Jalur 1-7)\nJalur 7 buat Repo GitHub Public & push awal"]
    K --> H1_J1["Jalur 1 (T01): Chat dosen, Panduan Anotasi, GitHub Projects, proposal mitra"]
    K --> H1_J2["Jalur 2 (T03): Cek lisensi dataset & ambil 4.000+ kalimat berita (MinHash)"]
    K --> H1_J3["Jalur 3 (T05a): Buat interface SentimentPredictor & DummyPredictor"]
    K --> H1_J4["Jalur 4 (T06a): Init Python uv di backend/, logging JSON & error RFC 7807"]
    K --> H1_J5["Jalur 5 (T07a): Buat Supabase + Email Auth + Google OAuth + Storage QRIS contoh"]
    K --> H1_J6["Jalur 6 (T08a): Init Next.js pnpm (Static Export) + Tailwind + Layout"]
    K --> H1_J7["Jalur 7 (T09a): Smoke-Test Docker HF Spaces (port 7860) + CI dasar"]

    H1_J1 --> H2_J1["HARI 2 - Jalur 1 (T02): Kunci docs/openapi.yaml + review 15 mnt"]
    H1_J2 --> H2_J2["HARI 2 - Jalur 2 (T04): Pre-label & isi 4 Tab Google Sheets Anotasi"]
    H1_J3 --> H2_J3["HARI 2 - Jalur 3 (T05b): Buat loader.py (local/hf_hub) + tes DummyPredictor"]
    H1_J4 --> H2_J4["HARI 2 - Jalur 4 (T06b): Schemas Pydantic + main.py + /v1/health + Swagger UI"]
    H1_J5 --> H2_J5["HARI 2 - Jalur 5 (T07b): Migrasi 14 tabel + Trigger 3 kredit + RLS + Seed harga"]
    H1_J6 --> H2_J6["HARI 2 - Jalur 6 (T08b): Sambung Login Email & Google + apiClient + mockData.ts"]
    H1_J7 --> H2_J7["HARI 2 - Jalur 7 (T09b): Sambung Cloudflare Pages + CI + 10 HTML fixtures"]

    H2_J1 & H2_J2 & H2_J3 & H2_J4 & H2_J5 & H2_J6 & H2_J7 --> CP1(("CHECKPOINT 1\nAkhir Hari 2:\nSemua 7 Jalur Siap Lari Penuh di Hari 3!"))
```

### Tabel Penugasan Tim (Isi Nama Anggota Saat Rapat 30 Menit Hari ke-1)

| Jalur | Nama Anggota | Fokus Utama di Hari 1–2 |
|---|---|---|
| **Jalur 1** | `[Isi Nama]` | Konfirmasi dosen, papan GitHub Projects, Panduan Anotasi, kunci `docs/openapi.yaml` |
| **Jalur 2** | `[Isi Nama]` | Kumpulkan 4.000+ kalimat berita, deduplikasi, *pre-label*, buat 4 Tab Google Sheets |
| **Jalur 3** | `[Isi Nama]` | Buat kerangka model ML (`SentimentPredictor`), model tiruan `DummySentimentPredictor`, `loader.py` |
| **Jalur 4** | `[Isi Nama]` | Setup proyek Python `backend/` (`uv`), format error RFC 7807, skema Pydantic, `main.py` |
| **Jalur 5** | `[Isi Nama]` | Buat akun & proyek Supabase, aktifkan Login Email & Google OAuth, migrasi 14 tabel & Trigger 3 kredit |
| **Jalur 6** | `[Isi Nama]` | Setup proyek Next.js (`pnpm`), sambung Login Email & Google, `apiClient.ts`, `mockData.ts` |
| **Jalur 7** | `[Isi Nama]` | Buat repo GitHub Public, *smoke-test* server Hugging Face Spaces, hubungkan Cloudflare Pages, CI & HTML fixtures |

---

## 2. Persiapan Wajib 15 Menit Pertama untuk Semua 7 Anggota

### Apa yang sedang Anda kerjakan di sini?
Sebelum mulai menulis kode atau menyalin proyek dari GitHub, setiap laptop anggota tim harus memiliki 4 alat dasar: **Git** (untuk kerja bareng di GitHub), **uv** (pengelola Python super cepat yang otomatis mengunduh Python 3.11—jadi tidak perlu install Python manual!), **Node.js**, dan **pnpm** (pengelola paket untuk website Next.js).

### Langkah Cek & Install di Laptop Windows (PowerShell)

Buka **PowerShell** (tekan tombol Windows → ketik `PowerShell` → klik **Windows PowerShell**), lalu jalankan satu per satu:

1. **Cek apakah Git sudah terpasang:**
   ```powershell
   git --version
   ```
   - Jika muncul versi (mis. `git version 2.54.0`), lanjut ke nomor 2.
   - Jika error *"not recognized"*, unduh dan install dari [git-scm.com](https://git-scm.com/downloads), lalu tutup & buka ulang PowerShell.
   - Atur nama dan email Git Anda (ganti dengan nama & email akun GitHub Anda):
     ```powershell
     git config --global user.name "Nama Anda"
     git config --global user.email "email-github-anda@gmail.com"
     ```

2. **Cek apakah `uv` (pengelola Python) sudah terpasang:**
   ```powershell
   uv --version
   ```
   - Jika muncul versi (mis. `uv 0.12.21`), bagus! *(Di laptop utama proyek ini, `uv` sudah terpasang.)*
   - Jika belum terpasang, jalankan:
     ```powershell
     powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
     ```
   - Unduh Python 3.11 otomatis melalui `uv` (cukup sekali):
     ```powershell
     uv python install 3.11
     ```

3. **Cek apakah Node.js & `pnpm` sudah terpasang:**
   ```powershell
   node --version
   pnpm --version
   ```
   - Jika `node` belum ada, install versi LTS dari [nodejs.org](https://nodejs.org/). *(Di laptop utama proyek ini, Node v24 sudah terpasang.)*
   - Jika `pnpm` belum ada *(di laptop utama belum terpasang)*, install dengan 1 perintah:
     ```powershell
     npm install -g pnpm
     ```
   - Cek ulang dengan `pnpm --version` hingga muncul nomor versi (mis. `9.x` atau `10.x`).

4. **Salin proyek ke laptop masing-masing** *(dilakukan oleh 6 anggota lain SETELAH Jalur 7 selesai Langkah 3.1 di bawah)*:
   ```powershell
   git clone https://github.com/<username-pemilik>/kabarindong.git
   cd kabarindong
   ```

---

## 3. Panduan Klik-per-Klik: Layanan Manual di Browser

Bagian ini memandu seluruh langkah klik di browser secara sangat rinci agar tidak ada yang bingung. **Setiap bagian menjelaskan dulu apa yang sedang dikerjakan dan mengapa itu penting.**

---

### 3.1 GitHub: Buat Repo Public, Upload Awal, Undang Tim & GitHub Projects

- **Pelaksana**: **Jalur 7** (membuat repo & proteksi) lalu **Jalur 1** (mengisi papan GitHub Projects)
- **Waktu**: Hari 1, 30 menit pertama

#### Apa yang sedang Anda kerjakan & kenapa ini penting?
Anda sedang menyiapkan **"gudang kode bersama"** di internet (GitHub) beserta **papan tugas** (GitHub Projects). Karena repo dibuat **Public**, fitur robot pengecek tes otomatis (GitHub Actions) menjadi **gratis tanpa batas**, dan layanan lain (Hugging Face & Cloudflare) bisa langsung mengambil kode kita dengan mudah.

> [!CAUTION]
> **Aturan Keamanan Repo Public**: Karena siapa saja bisa melihat isi repo Public, **JANGAN PERNAH** menaruh kata sandi database, API key rahasia, atau file `.env` di dalam kode. File `.gitignore` kita sudah otomatis memblokir file `.env` dan folder `.agents/` agar tidak ikut ter-upload.

#### Langkah Klik-per-Klik (Jalur 7):
1. Buka browser dan masuk ke [github.com](https://github.com).
2. Di pojok kanan atas, klik tanda **`+`** → klik **`New repository`**.
3. Isi formulir:
   - **Repository name**: ketik `kabarindong`
   - **Description**: ketik `Sistem Analisis Sentimen Berita Online Bahasa Indonesia (SVM-First, Web & REST API)`
   - Pilih radio button **`Public`**.
   - **JANGAN centang** *"Add a README file"*, *"Add .gitignore"*, atau *"Choose a license"* (karena folder `d:\pjbl-2` kita sudah punya struktur folder dan `.gitignore`!).
4. Klik tombol hijau **`Create repository`**.
5. Salin alamat HTTPS repositori yang muncul (bentuknya `https://github.com/<username>/kabarindong.git`).
6. Di laptop utama yang memiliki folder `d:\pjbl-2`, buka PowerShell lalu jalankan:
   ```powershell
   cd d:\pjbl-2
   git status
   ```
   *(Pastikan `.agents/` dan `.env` **TIDAK** muncul di daftar untracked files!)*
   Lalu buat simpanan pertama dan kirim ke GitHub:
   ```powershell
   git add .
   git commit -m "chore: inisialisasi struktur monorepo dan dokumen perencanaan kabarindong"
   git branch -M main
   git remote add origin https://github.com/<username>/kabarindong.git
   git push -u origin main
   ```
7. **Undang 6 anggota tim**:
   - Di halaman repo GitHub Anda, klik tab **`Settings`** (paling kanan di bar atas) → di menu kiri klik **`Collaborators`** → klik tombol hijau **`Add people`** → masukkan username GitHub keenam teman Anda satu per satu. Minta mereka cek email dan klik **`Accept invitation`**.
8. **Kunci cabang `main` agar tidak ada yang sengaja/tidak sengaja menimpa kode langsung**:
   - Masih di tab **`Settings`** → menu kiri klik **`Rules`** → **`Rulesets`** (atau **`Branches`** → **`Add branch protection rule`**).
   - Pada *Branch name pattern*, ketik: `main`.
   - Centang **`Require a pull request before merging`** (minimal `1` approval).
   - Klik **`Create`** / **`Save changes`**.

#### Langkah Klik-per-Klik Papan Tugas GitHub Projects (Jalur 1):
1. Di halaman repo `kabarindong`, klik tab **`Projects`** → klik panah kecil di sebelah tombol hijau **`Link a project`** → pilih **`New project`**.
2. Pilih template **`Board`** (tampilan kolom kiri-ke-kanan) → beri nama `Kabarindong - 21 Hari PjBL` → klik **`Create project`**.
3. Pastikan ada 4 kolom: **`Todo`**, **`In Progress`**, **`In Review`** (klik `+` jika belum ada), dan **`Done`**.
4. Klik tab **`Issues`** di repo → klik **`New issue`** untuk memasukkan daftar tugas `T01` s.d. `T32` (dan `T40`–`T47`) dari [IMPLEMENTATION-PLAN-kabarindong.md](IMPLEMENTATION-PLAN-kabarindong.md). Beri label per jalur (`jalur-1` s.d. `jalur-7`) dan masukkan setiap issue ke Project Board!

**Cara Cek Berhasil:** Semua 7 anggota bisa membuka link repo di browser, melihat folder `backend/`, `frontend/`, `ml/`, `docs/`, dan melihat tugas miliknya di tab **Projects**.

---

### 3.2 Supabase: Daftar Akun, Buat Proyek, Catat Kunci & Bucket Storage

- **Pelaksana**: **Jalur 5**
- **Waktu**: Hari 1, ~35 menit

#### Apa yang sedang Anda kerjakan & kenapa ini penting?
**Supabase** adalah layanan gratis serba-ada yang memberi kita **3 hal sekaligus**:
1. **Database PostgreSQL (500 MB)** — tempat menyimpan akun pengguna, kredit, pesanan QRIS, API key, dan riwayat analisis berita.
2. **Sistem Login (Supabase Auth)** — mengurus pendaftaran, verifikasi email, dan tombol "Masuk dengan Google".
3. **Penyimpanan Gambar (Supabase Storage)** — tempat menyimpan gambar QRIS dan bukti transfer pengguna secara privat.

#### Langkah Klik-per-Klik:
1. **Daftar Akun Gratis (pakai GitHub supaya 1 klik selesai)**:
   - Buka [supabase.com](https://supabase.com) → klik **`Start your project`** → klik **`Continue with GitHub`** → klik **`Authorize Supabase`**.
2. **Buat Organisasi & Proyek Baru**:
   - Jika diminta membuat Organization, beri nama `Kabarindong Team`, pilih plan **`Free ($0/month)`** → klik **`Create organization`**.
   - Klik **`New project`** lalu isi:
     - **Name**: `kabarindong`
     - **Database Password**: klik **`Generate a password`** → **SEGERA SALIN DAN SIMPAN PASSWORD INI** di pengelola catatan aman tim (misal grup/file lokal yang TIDAK masuk Git)! Password ini tidak bisa dilihat ulang nanti.
     - **Region**: pilih **`Southeast Asia (Singapore)`** (`ap-southeast-1`) agar akses dari Indonesia paling cepat!
   - Klik **`Create new project`** dan tunggu ±2 menit sampai statusnya hijau (*Active*).
3. **Catat 2 Alamat Database (PENTING: ada 2 port berbeda!)**:
   - Di menu atas klik tombol **`Connect`** (atau menu kiri **`Project Settings`** → **`Database`**).
   - Cari bagian **Connection String** → pilih tab **`URI`** → pastikan opsi **Method** dipilih **`Transaction pooler`** (port **`6543`**).
     - Salin alamat ini sebagai **`DATABASE_URL`** (ganti `[YOUR-PASSWORD]` dengan password database Anda, dan ubah awalan `postgresql://` menjadi `postgresql+psycopg://` lalu tambahkan `?sslmode=require` di akhir). *Ini dipakai saat aplikasi jalan.*
   - Sekarang ubah Method ke **`Session pooler`** (port **`5432`**).
     - Salin alamat ini sebagai **`DATABASE_MIGRATION_URL`** (sama, ubah jadi `postgresql+psycopg://...`). *Ini dipakai khusus saat menjalankan migrasi tabel Alembic.*
4. **Catat Alamat API & Kunci Supabase**:
   - Klik menu kiri **`Project Settings`** (ikon roda gigi di bawah) → klik **`API`** (atau **`Data API`** & **`API Keys`**).
   - Catat 3 nilai ini:
     - **Project URL** (`https://<kode-acak>.supabase.co`) → simpan sebagai `SUPABASE_URL` & `NEXT_PUBLIC_SUPABASE_URL` *(aman untuk publik)*.
     - **anon / publishable key** → simpan sebagai `SUPABASE_ANON_KEY` & `NEXT_PUBLIC_SUPABASE_ANON_KEY` *(aman untuk Frontend)*.
     - **service_role / secret key** → simpan sebagai `SUPABASE_SERVICE_ROLE_KEY` *(**SANGAT RAHASIA!** Hanya untuk Backend `.env` & HF Space Secrets, DILARANG ditaruh di Frontend atau GitHub!)*.
   - Di menu **`Project Settings`** → **`JWT Keys`** (atau di bagian bawah halaman API), salin juga **JWKS URL** (`https://<kode-acak>.supabase.co/auth/v1/.well-known/jwks.json`) dan/atau **JWT Secret** (`SUPABASE_JWT_SECRET`).
5. **Aktifkan Login Email dengan Verifikasi Email**:
   - Klik menu kiri **`Authentication`** (ikon orang/gembok) → **`Providers`** → klik **`Email`**.
   - Pastikan sakelar **`Enable Email provider`** = **ON** dan **`Confirm email`** = **ON** (wajib aktif agar 3 kredit gratis tidak diakali akun email palsu!). Klik **`Save`**.
   - Klik menu **`URL Configuration`** (di bawah *Authentication*):
     - **Site URL**: sementara isi `http://localhost:3000` *(nanti di Hari 2/10 ubah ke URL Cloudflare Pages `https://kabarindong.pages.dev`)*.
     - **Redirect URLs**: klik **`Add URL`** lalu tambahkan:
       - `http://localhost:3000/auth/callback/`
       - `https://*.pages.dev/auth/callback/`
     - Klik **`Save`**.
6. **Buat 2 Bucket Penyimpanan Gambar Privat (QRIS & Bukti Bayar)**:
   - Klik menu kiri **`Storage`** (ikon folder/kotak) → klik **`New bucket`**.
   - Bucket 1: Name = `qris-assets`, **MATIKAN** (*OFF*) sakelar **`Public bucket`** (biarkan privat) → klik **`Create bucket`**.
   - Buka bucket `qris-assets` → klik **`Upload files`** → unggah 1 file gambar PNG contoh sementara bernama `qris-static.png` *(Anda bisa buat cepat gambar kotak tulisan "CONTOH QRIS KABARINDONG - SEMENTARA" di Canva/Paint; nanti diganti gambar QRIS UMI asli sebelum Hari 10!)*.
   - Klik **`New bucket`** lagi untuk Bucket 2: Name = `payment-proofs`, **MATIKAN** (*OFF*) **`Public bucket`**, atur *File size limit* = `2 MB`, *Allowed MIME types* = `image/jpeg, image/png, image/webp` → klik **`Create bucket`**.

**Cara Cek Berhasil:** Proyek Supabase berstatus *Active*, Anda punya catatan lengkap 7 variabel rahasia di file `.env` lokal (tidak masuk Git), Email Auth aktif, dan 2 bucket privat (`qris-assets` berisi `qris-static.png` & `payment-proofs`) sudah muncul.

---

### 3.3 Google Cloud Console + Supabase: Pasang Tombol "Masuk dengan Google"

- **Pelaksana**: **Jalur 5**
- **Waktu**: Hari 1, ~20–25 menit

#### Apa yang sedang Anda kerjakan & kenapa ini penting?
Supaya pengguna bisa klik tombol **"Masuk dengan Google"** di website Kabarindong (seperti di aplikasi modern lainnya), kita harus mendaftarkan aplikasi Kabarindong ke **Google** agar Google memberi kita "kartu izin" bernama **Client ID** dan **Client Secret**, lalu kartu izin itu diberikan ke **Supabase**.

#### Langkah Klik-per-Klik:
1. **Ambil Alamat Callback dari Supabase dulu**:
   - Di dashboard **Supabase** → **`Authentication`** → **`Providers`** → klik **`Google`**.
   - Anda akan melihat kolom **`Callback URL (for OAuth)`** berisi alamat seperti:
     `https://<kode-proyek-anda>.supabase.co/auth/v1/callback`
   - Klik ikon **Copy** di sebelahnya. Jangan tutup tab Supabase ini!
2. **Buka Google Cloud Console & Buat Proyek Baru**:
   - Buka tab browser baru → pergi ke [console.cloud.google.com](https://console.cloud.google.com) → login memakai akun Google tim/Anda.
   - Di pojok kiri atas (sebelah logo Google Cloud), klik dropdown pemilih proyek → klik **`NEW PROJECT`** di pojok kanan pop-up.
   - **Project name**: ketik `Kabarindong Auth` → klik **`CREATE`**. Tunggu beberapa detik lalu pastikan proyek **`Kabarindong Auth`** terpilih di dropdown kiri atas.
3. **Atur Layar Persetujuan Login (*OAuth Consent Screen*)**:
   - Di kotak pencarian paling atas, ketik `Google Auth Platform` (atau klik menu garis tiga kiri atas → **`APIs & Services`** → **`OAuth consent screen`**).
   - Jika muncul tombol **`Get Started`**, klik itu:
     - **App name**: ketik `Kabarindong`
     - **User support email**: pilih email Google Anda
     - **Audience**: pilih **`External`** *(penting agar siapa saja yang punya akun Gmail bisa login!)*
     - **Contact Information**: masukkan email Google Anda → centang persetujuan → klik **`Create`**.
   - *(Catatan: Pada mode "Testing" di Google Auth Platform, sementara hanya email yang ditambahkan di bagian **Test users** yang bisa login Google. Anda bisa menambahkan 7 email Gmail anggota tim di menu **Audience → Test users → Add users**, atau klik **Publish App** agar semua Gmail umum bisa login tanpa harus didaftarkan satu-satu.)*
4. **Buat Kartu Izin (*OAuth Client ID & Secret*)**:
   - Di menu kiri, klik **`Clients`** (atau **`APIs & Services`** → **`Credentials`** → klik **`+ CREATE CREDENTIALS`** → pilih **`OAuth client ID`**).
   - **Application type**: pilih **`Web application`**.
   - **Name**: ketik `Kabarindong Web Auth`.
   - Di bagian **Authorized JavaScript origins**, klik **`+ ADD URI`** dan masukkan:
     - `http://localhost:3000`
   - Di bagian **Authorized redirect URIs**, klik **`+ ADD URI`** lalu **paste (tempel)** alamat Callback URL dari Supabase Langkah 1 tadi (`https://<kode-proyek-anda>.supabase.co/auth/v1/callback`).
   - Klik **`CREATE`**.
5. **Tempelkan Kartu Izin ke Supabase**:
   - Akan muncul jendela berisi **Client ID** dan **Client Secret** — salin keduanya!
   - Kembali ke tab **Supabase** (`Authentication → Providers → Google`):
     - Nyalakan sakelar **`Enable Sign in with Google`** = **ON**.
     - Tempel **Client ID** ke kolom **`Client IDs`**.
     - Tempel **Client Secret** ke kolom **`Client Secret (for OAuth)`**.
     - Klik tombol hijau **`Save`**.

**Cara Cek Berhasil:** Di Supabase `Authentication → Providers`, status **`Google`** berubah menjadi hijau (**Enabled**). Nanti di Hari ke-2 (`T08`), Jalur 6 akan langsung mengetes klik tombol "Masuk dengan Google" di browser dan melihat akun Gmail masuk ke Supabase!

---

### 3.4 Hugging Face Spaces: Daftar Akun & Smoke-Test Server Docker Gratis

- **Pelaksana**: **Jalur 7**
- **Waktu**: Hari 1, ~30 menit *(**WAJIB dikerjakan di Hari ke-1** untuk menjawab `OQ-07`!)*

#### Apa yang sedang Anda kerjakan & kenapa ini penting?
**Hugging Face Spaces** adalah tempat gratis (2 CPU, 16 GB RAM!) untuk menjalankan server Backend FastAPI + model SVM kita. Namun aturan akun gratis layanan cloud kadang berubah. Jadi di Hari ke-1 kita melakukan ***Smoke-Test*** (tes nyala api) dengan mengunggah server mini kosong dulu: kalau langsung menyala hijau di internet, artinya aman! Kalau akun gratis ternyata dibatasi, kita langsung tahu di Hari ke-1 dan pindah ke **Rencana Cadangan (Render / Koyeb)** tanpa membuang waktu.

#### Langkah Klik-per-Klik:
1. **Daftar Akun Gratis**:
   - Buka [huggingface.co/join](https://huggingface.co/join) → daftar dengan email atau akun GitHub → verifikasi email Anda.
2. **Buat Space Baru Berbasis Docker**:
   - Setelah login, klik foto profil di pojok kanan atas → klik **`+ New Space`**.
   - Isi formulir:
     - **Space name**: `kabarindong-api`
     - **License**: pilih `mit`
     - **Select the Space SDK**: klik kotak **`Docker`** → pilih template **`Blank`**.
     - **Space hardware**: pastikan terpilih **`CPU basic · 2 vCPU · 16 GB RAM · Free`**.
     - **Visibility**: pilih **`Public`**.
   - Klik **`Create Space`**.
   - *(Jika tombol Docker terkunci/meminta kartu kredit, JANGAN panik — langsung lewati ke catatan **Plan B Render** di bawah kotak ini!)*
3. **Uji Nyala Server Mini (*Smoke-Test*)**:
   - Di halaman Space yang baru terbuat, klik tab **`Files`** → klik **`+ Contribute`** → **`Create a new file`**.
   - Buat file 1 bernama `Dockerfile` dengan isi mini sementara:
     ```dockerfile
     FROM python:3.11-slim
     RUN useradd -m -u 1000 appuser
     WORKDIR /app
     RUN pip install --no-cache-dir fastapi uvicorn
     COPY main.py .
     USER appuser
     EXPOSE 7860
     CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "7860"]
     ```
     Klik **`Commit new file to main`**.
   - Buat file 2 bernama `main.py`:
     ```python
     from fastapi import FastAPI
     app = FastAPI()

     @app.get("/v1/health")
     def health():
         return {"status": "ok", "stage": "smoke-test-hari-1"}
     ```
     Klik **`Commit new file to main`**.
4. **Cek Hasilnya**:
   - Tunggu 2–4 menit (lihat tulisan status di atas berubah dari `Building` → `Running` berwarna hijau).
   - Klik menu titik tiga di kanan atas Space → klik **`Embed this Space`** → salin **Direct URL** (bentuknya `https://<username>-kabarindong-api.hf.space`).
   - Buka alamat `https://<username>-kabarindong-api.hf.space/v1/health` di tab browser baru!
   - Catat Direct URL ini — inilah alamat backend publik kita (`NEXT_PUBLIC_API_BASE_URL`)!

> [!WARNING]
> **Rencana Cadangan (Plan B) Jika Akun Gratis HF Spaces Tidak Bisa Docker:**
> Daftar gratis di [render.com](https://render.com) (klik *Sign in with GitHub*) → **`New +`** → **`Web Service`** → pilih repo GitHub `kabarindong` → Root Directory: `backend` → Runtime: **`Docker`** → Instance Type: **`Free (512 MB RAM)`** → klik **`Deploy Web Service`**. Model Linear SVM kita hanya butuh RAM `< 200 MB`, jadi tetap jalan nyaman di Render!

**Cara Cek Berhasil:** Membuka `https://<url-server>/v1/health` di browser menampilkan `{"status":"ok","stage":"smoke-test-hari-1"}`.

---

### 3.5 Cloudflare Pages: Daftar Akun & Hubungkan Website Next.js

- **Pelaksana**: **Jalur 6** (daftar akun di Hari 1) & **Jalur 7** (hubungkan repo setelah `T08` selesai di Hari 2)
- **Waktu**: ~20 menit

#### Apa yang sedang Anda kerjakan & kenapa ini penting?
**Cloudflare Pages** adalah tempat gratis untuk menayangkan halaman website (Frontend Next.js) agar bisa dibuka publik di HP dan laptop. Kita memilih Cloudflare Pages (bukan Vercel gratis) karena paket gratis Cloudflare **mengizinkan proyek yang memiliki fitur pembayaran/kredit**.

#### Langkah Klik-per-Klik:
1. **Daftar Akun Gratis**:
   - Buka [dash.cloudflare.com/sign-up](https://dash.cloudflare.com/sign-up) → daftar dengan email atau akun GitHub → verifikasi email.
2. **Hubungkan Repositori GitHub `kabarindong`** *(lakukan di Hari 2 setelah Jalur 6 me-merge proyek awal Next.js `T08` ke `main`!)*:
   - Di menu sebelah kiri dashboard Cloudflare, klik **`Workers & Pages`** → klik tombol biru **`Create`** → pilih tab **`Pages`** → klik **`Connect to Git`**.
   - Klik **`Connect GitHub`** → pilih akun & repositori **`kabarindong`** → klik **`Begin setup`**.
3. **Isi Pengaturan Build (HARUS PERSIS SEPERTI INI)**:
   - **Project name**: `kabarindong` (nanti alamat websitenya menjadi `https://kabarindong.pages.dev`)
   - **Production branch**: `main`
   - **Framework preset**: pilih `None` (agar kita bisa isi perintah `pnpm` secara persis)
   - **Build command**: `pnpm install --frozen-lockfile && pnpm run build`
   - **Build output directory**: `out`
   - Klik **`Root directory (advanced)`** → ketik: `frontend`
4. **Tambahkan 4 Environment Variables** (klik panah **`Environment variables (advanced)`** → **`Add variable`**):
   - `NODE_VERSION` = `20`
   - `NEXT_PUBLIC_API_BASE_URL` = *(Direct URL HF Spaces / Render dari Bagian 3.4)*
   - `NEXT_PUBLIC_SUPABASE_URL` = *(Project URL Supabase dari Bagian 3.2)*
   - `NEXT_PUBLIC_SUPABASE_ANON_KEY` = *(anon key Supabase dari Bagian 3.2)*
5. Klik **`Save and Deploy`** dan tunggu 2–3 menit sampai muncul centang hijau **`Success`**!
6. **Langkah Penutup Penting**: Kembali ke **Supabase** (`Authentication → URL Configuration`) dan tambahkan URL `https://kabarindong.pages.dev/auth/callback/` ke *Redirect URLs*, serta ke **Google Cloud Console** (*Authorized JavaScript origins*: `https://kabarindong.pages.dev`).

**Cara Cek Berhasil:** Membuka `https://kabarindong.pages.dev` di browser HP/laptop langsung menampilkan halaman awal Kabarindong tanpa error.

---

### 3.6 Google Sheets: Buat 4 Tab Anotasi untuk Sprint 7 Orang

- **Pelaksana**: **Jalur 2** (mengisi data dari hasil skrip `T04`) & **Jalur 1** (mengisi Tab Panduan)
- **Waktu**: Hari 2, ~30 menit

#### Apa yang sedang Anda kerjakan & kenapa ini penting?
Model SVM kita harus belajar dari ribuan kalimat berita berbahasa Indonesia yang sudah diberi label oleh manusia (Positif / Netral / Negatif). Supaya **7 orang bisa memberi label bersamaan dari browser tanpa menginstal aplikasi apa pun**, kita memakai Google Sheets yang dibagi menjadi 4 tab rapi.

#### Langkah Klik-per-Klik:
1. Buka [sheets.new](https://sheets.new) (pastikan login akun Google).
2. Di pojok kiri atas, ganti judul *"Untitled spreadsheet"* menjadi **`Dataset Anotasi Kabarindong`**.
3. Buat 4 tab di bagian bawah (klik tanda **`+`** di pojok kiri bawah, klik ganda nama tab untuk mengganti nama):
   - Tab 1: **`1_Panduan_Contoh`** → Jalur 1 menempelkan ringkasan 20 aturan `R1–R20` & 40 contoh kalimat dari `docs/panduan-anotasi-v1.md`.
   - Tab 2: **`2_Kalibrasi_100`** → Klik menu **`File`** → **`Import`** → **`Upload`** → pilih file `kalibrasi_100.csv` hasil skrip `T04` → pilih **`Replace current sheet`** → **`Import data`**. Tambahkan 7 kolom kosong di kanan: `label_A1` s.d. `label_A7`.
   - Tab 3: **`3_Train_Val_2500`** → Import file `train_val_2500.csv` (sudah berisi kolom `prelabel_auto` dan `assigned_to` dibagi rata 7 nama anggota!). Tambahkan kolom kosong: `gold_label`, `confidence`, `notes`.
   - Tab 4: **`4_Test_600_dan_Artikel`** → Import file `test_600.csv` (**WAJIB TANPA kolom `prelabel_auto`** agar anotator menilai murni tanpa terpengaruh model!). Buat juga bagian atau tab ke-5 `5_Artikel_160` untuk 160 artikel evaluasi.
4. **Pasang Dropdown Anti Salah Ketik** (di kolom label Tab 2, 3, 4):
   - Blok seluruh kolom label (misal kolom `gold_label` dari baris 2 sampai akhir).
   - Klik menu atas **`Data`** → **`Data validation`** → klik **`+ Add rule`**.
   - Pada *Criteria*, pilih **`Dropdown`**, lalu masukkan 4 pilihan persis (huruf besar semua):
     - `POSITIF` (beri warna hijau muda)
     - `NEGATIF` (beri warna merah muda)
     - `NETRAL` (beri warna abu-abu)
     - `BUANG` (beri warna kuning)
   - Klik **`Done`**.
5. **Bekukan Baris Judul** agar nyaman digulir: klik menu **`View`** → **`Freeze`** → **`1 row`**.
6. **Bagikan ke 7 Anggota Tim**: klik tombol biru **`Share`** di pojok kanan atas → masukkan 6 email Gmail teman satu tim → pastikan hak akses **`Editor`** → klik **`Send`**.

**Cara Cek Berhasil:** Ketujuh anggota bisa membuka Google Sheets, memilih dropdown label `POSITIF/NEGATIF/NETRAL/BUANG` dengan 1 klik, dan kolom `raw_text` masih utuh tidak berubah.

---

## 4. Panduan Tugas Detail per Jalur — Hari 1 & Hari 2 (`T01` s.d. `T09`)

> **Ingat Aturan Git (Bagian 3 di [IMPLEMENTATION-PLAN-kabarindong.md](IMPLEMENTATION-PLAN-kabarindong.md))**: Sebelum mulai menulis file kode, selalu buat cabang pribadi (`git checkout -b feat/j<nomor>-t<id>-<nama>`), edit **HANYA** file di daftar **File Target**, lalu ajukan Pull Request ke `main`!

---

### JALUR 1 — Kontrak API, Koordinasi Dosen & Mitra (`T01` & `T02`)

#### `T01` (Hari 1 — 3,5 jam): Konfirmasi Dosen, Dokumen Kickoff, Panduan Anotasi & GitHub Projects
- **Apa yang sedang dikerjakan**: Memastikan dosen menyetujui pendekatan SVM-First + QRIS manual sejak hari pertama (menutup `OQ-01`), menyiapkan bahan anotasi, dan memindahkan semua tugas ke papan GitHub Projects.
- **File Target**: `docs/keputusan-kickoff.md`, `docs/panduan-anotasi-v1.md`, `docs/uat/proposal-mitra.md`
- **Langkah Kerja**:
  1. Kirim pesan sopan ke dosen pengampu (Pengenalan Pola, NLP, Desain API) — Anda bisa menyesuaikan template berikut:
     > *"Selamat pagi/siang Pak/Bu, kami tim PjBL Kabarindong (7 orang) izin mengonfirmasi rencana implementasi proyek analisis sentimen berita online Bahasa Indonesia. Pada Tahap 0 ini kami menerapkan strategi SVM-First (TF-IDF + Linear SVM terkalibrasi dengan 5 eksperimen sistematis E1–E5, 3 baseline pembanding, uji McNemar, dan benchmark kompleksitas Big-O), pembayaran manual via QRIS usaha mikro, serta hosting Rp0, dengan 7 fondasi arsitektur modular yang siap di-upgrade ke IndoBERT. Seluruh artefak wajib 6 mata kuliah tetap terpenuhi. Mohon arahan dan persetujuan Bapak/Ibu."*
  2. Tulis `docs/keputusan-kickoff.md` berisi: nama 7 anggota & jalurnya, tanggal kalender Hari 1–21, catatan persetujuan dosen, daftar harga sementara Tahap 0 (`Paket Hemat Rp10.000 = 10 kredit`, `Paket Reguler Rp35.000 = 50 kredit`; API Sandbox gratis `100 req/bln`, Basic `Rp149.000/2.000 req`), serta jam operasional verifikasi QRIS (misal `08.00–21.00 WIB, maks. 1×24 jam`).
  3. Salin Panduan Anotasi v1.0 Tugas 1 (Definisi, 20 aturan R1–R20, pohon keputusan, 40 contoh) dari [jawaban-analisis-lanjutan-pjbl.md](../panduan-prroyek/jawaban-analisis-lanjutan-pjbl.md#L1040-L1211) ke `docs/panduan-anotasi-v1.md`.
  4. Buat papan **GitHub Projects** + 40 issue (`T01`–`T32` & `T40`–`T47`) mengikuti [Bagian 3.1](#31-github-buat-repo-public-upload-awal-undang-tim--github-projects).
  5. Tulis proposal ringkas 2 halaman (`docs/uat/proposal-mitra.md`) dan kirim ke kandidat mitra (Humas kampus, Prodi Ilmu Komunikasi, LPM, atau Diskominfo).
- **Cara Cek Berhasil**: PR ter-merge ke `main`; papan GitHub Projects terisi; pesan ke dosen & proposal mitra sudah terkirim.

#### `T02` (Hari 2 — 3,5 jam): Kunci Kontrak API (`docs/openapi.yaml`)
- **Apa yang sedang dikerjakan**: Membuat "perjanjian bentuk data" resmi antara Frontend dan Backend dalam standar OpenAPI 3.1.
- **File Target**: `docs/openapi.yaml`
- **Langkah Kerja**:
  1. Susun `docs/openapi.yaml` mengacu penuh pada [TRD-kabarindong.md §5](../panduan-prroyek/TRD-kabarindong.md#L626-L768) mencakup seluruh endpoint `/v1/*` (`health`, `analyses`, `analyses/text`, `analyses` list, `analyses/{id}`, `usage`), `/me`, `/plans`, `/orders/*`, `/partner/*`, `/admin/*`, 17 error RFC 7807, serta header `X-API-Key` & `X-RateLimit-*`.
  2. Validasi file memakai perintah:
     ```powershell
     npx @redocly/cli lint docs/openapi.yaml
     ```
  3. Adakan review cepat 15 menit bersama Jalur 4, 5, 6, 7 lalu merge ke `main`.
- **Cara Cek Berhasil**: Perintah `redocly lint` melaporkan **0 error** dan file `docs/openapi.yaml` sudah ter-merge di `main`.

---

### JALUR 2 — Pengumpulan Korpus Berita & Google Sheets Anotasi (`T03` & `T04`)

#### `T03` (Hari 1 — 3,5 jam): Cek Lisensi, Ambil 4.000+ Kalimat Berita & Deduplikasi MinHash
- **Apa yang sedang dikerjakan**: Mengumpulkan bahan mentah kalimat berita lintas 7 kategori dari korpus publik Hugging Face & RSS portal berita Indonesia, lalu membuang kalimat ganda/sindikasi supaya data latih dan data uji tidak bocor.
- **File Target**: `ml/data/licenses.md`, `ml/data/collect_corpus.py`, `ml/data/dedup_minhash.py`
- **Langkah Kerja**:
  1. Buka halaman Hugging Face dari dataset `indonlp/indonlu` (subset `smsa`), `IndoNLP/nusax`, `indonesian-nlp/id_newspapers_2018`, dan `iqballx/indonesian_news_datasets`; catat lisensi & tautan sitasinya di `ml/data/licenses.md`.
  2. Tulis skrip `ml/data/collect_corpus.py` (jalankan dengan `uv run --with datasets --with feedparser --with trafilatura python ml/data/collect_corpus.py`) untuk mengambil sampel bertingkat lintas 7 kategori (Politik 20%, Ekonomi 15%, Hukum 15%, Bencana/Lingkungan/Kesehatan 15%, Pendidikan 10%, Olahraga 10%, Teknologi/Internasional 15%) + 150–300 berita terbaru dari RSS resmi portal Indonesia.
  3. Tulis `ml/data/dedup_minhash.py` (`datasketch` MinHash LSH, ambang kemiripan 0,8) untuk membuang artikel/kalimat duplikat, lalu simpan hasilnya ke `ml/data/raw_candidates.csv` (**WAJIB mempertahankan kolom `raw_text` utuh tanpa stemming/stopword removal!**).
- **Cara Cek Berhasil**: File `ml/data/raw_candidates.csv` terbentuk dengan minimal **≥ 4.000 kalimat unik** dari minimal **≥ 300 artikel berbeda** dan seluruh 7 kategori terwakili.

#### `T04` (Hari 2 — 3,5 jam): Pre-Labeling Otomatis & Isi 4 Tab Google Sheets Anotasi
- **Apa yang sedang dikerjakan**: Memberi "saran label otomatis" pada data latih (mempercepat kerja tim 3× lipat!) dan memasukkannya ke Google Sheets agar Hari ke-3 pagi semua 7 orang langsung bisa mulai anotasi.
- **File Target**: `ml/data/prelabel_to_sheets.py`
- **Langkah Kerja**:
  1. Tulis `ml/data/prelabel_to_sheets.py` untuk membagi `raw_candidates.csv` **berdasarkan `article_id`** (kalimat dari 1 artikel tidak boleh terpecah antar split!) menjadi:
     - `kalibrasi_100.csv` (100 kalimat acak)
     - `train_val_2500.csv` (2.500 kalimat, tambahkan kolom `assigned_to` dibagi rata ke 7 nama anggota)
     - `test_600.csv` (600 kalimat, tambahkan kolom `anotator_1` & `anotator_2` berpasangan berbeda orang)
     - `artikel_160.csv` (160 artikel utuh untuk evaluasi agregasi tingkat artikel)
  2. Jalankan *pre-labeling* otomatis (memakai leksikon InSet dan/atau model publik `w11wo/indonesian-roberta-base-sentiment-classifier`) **HANYA untuk `train_val_2500.csv`** (isi kolom `prelabel_auto`). **DILARANG** memasukkan `prelabel_auto` ke `test_600.csv`!
  3. Ikuti panduan klik-per-klik [Bagian 3.6](#36-google-sheets-buat-4-tab-anotasi-untuk-sprint-7-orang) untuk mengimpor 4 file CSV ke Google Sheets dan membagikan link Editor ke 7 anggota.
- **Cara Cek Berhasil**: Seluruh 7 anggota sudah membuka Google Sheets dan mengonfirmasi melihat nama & jatah baris masing-masing.

---

### JALUR 3 — Fondasi ML & Model Tiruan (`T05`)

#### `T05` (Hari 1–2 — total 6 jam): Antarmuka `SentimentPredictor`, `DummySentimentPredictor` & Hybrid Loader
- **Apa yang sedang dikerjakan**: Membuat "colokan standar" mesin prediksi sentimen plus **model tiruan sementara (`DummySentimentPredictor`)** agar Backend (Jalur 4) bisa langsung jalan di Hari ke-3 tanpa menunggu model SVM asli selesai dilatih di Hari ke-8!
- **File Target**: `backend/app/ml/predictor.py`, `backend/app/ml/dummy_predictor.py`, `backend/app/ml/loader.py`, `backend/tests/unit/test_dummy_predictor.py`
- **Langkah Kerja**:
  1. **Hari 1**: Implementasikan `backend/app/ml/predictor.py` persis mengikuti kontrak di [TRD-kabarindong.md §8.2](../panduan-prroyek/TRD-kabarindong.md#L938-L976) (`TermContribution`, `SentencePrediction`, `ArticleExplainability`, dan kelas abstrak `SentimentPredictor`).
  2. **Hari 1**: Implementasikan `backend/app/ml/dummy_predictor.py` (`DummySentimentPredictor`) yang membaca kata kunci sederhana (positif: `berhasil`, `aman`, `turun`, `juara`, `bantuan`; negatif: `naik`, `banjir`, `korupsi`, `keluh`, `anjlok`, `tewas`) lalu mengembalikan probabilitas 3 kelas (berjumlah 1,0), `score`, `margins`, dan `top_terms` yang konsisten.
  3. **Hari 2**: Implementasikan `backend/app/ml/loader.py` dengan fungsi `load_predictor()` yang membaca env `MODEL_BACKEND` (`dummy` / `svm`) dan `MODEL_SOURCE` (`local` / `hf_hub`) lengkap dengan fungsi utilitas cek checksum SHA-256.
  4. **Hari 2**: Tulis unit test `backend/tests/unit/test_dummy_predictor.py` untuk memastikan output selalu valid (3 kelas berjumlah `1.0`, `score` di rentang `[-1, 1]`, tidak error jika input kosong).
- **Cara Cek Berhasil**:
  ```powershell
  cd backend
  uv run pytest tests/unit/test_dummy_predictor.py
  ```
  Semua tes berwarna hijau (`passed`).

---

### JALUR 4 — Kerangka Backend FastAPI & Kontrak Error RFC 7807 (`T06`)

#### `T06` (Hari 1–2 — total 7 jam): Setup Python `uv`, Logging JSON, Error RFC 7807, Schemas & `main.py`
- **Apa yang sedang dikerjakan**: Menyiapkan "rangka utama" server Backend FastAPI (daftar library di `pyproject.toml`, format log JSON, format 17 pesan error standar RFC 7807, skema validasi Pydantic, dan aplikasi `main.py` yang sudah bisa dinyalakan).
- **File Target**: `backend/pyproject.toml`, `backend/requirements.txt`, `backend/app/core/logging.py`, `backend/app/core/errors.py`, `backend/app/schemas/analysis.py`, `backend/app/schemas/common.py`, `backend/app/main.py`
- **Langkah Kerja**:
  1. **Hari 1**: Di folder `backend/`, inisialisasi proyek Python 3.11 memakai `uv` dan pasang dependensi utama (`fastapi`, `uvicorn[standard]`, `pydantic-settings`, `sqlalchemy`, `psycopg[binary]`, `alembic`, `httpx`, `trafilatura`, `lingua-language-detector`, `sastrawi`, `scikit-learn`, `joblib`, `pyjwt[crypto]`, `python-multipart`) serta dependensi dev (`pytest`, `pytest-cov`, `ruff`, `mypy`). Ekspor juga ke `backend/requirements.txt` (`uv export --no-dev --no-hashes -o requirements.txt`) untuk Docker.
  2. **Hari 1**: Buat `app/core/logging.py` (structured JSON log dengan `request_id`, dilarang log token/password/teks penuh) dan `app/core/errors.py` (`AppProblemException` berisi katalog 17 kode error standar RFC 7807 + `"credit_charged": false`).
  3. **Hari 2** *(setelah `T02` `openapi.yaml` final)*: Buat `app/schemas/analysis.py` dan `app/schemas/common.py` sesuai [TRD-kabarindong.md §5.3](../panduan-prroyek/TRD-kabarindong.md#L668-L725).
  4. **Hari 2**: Buat `app/main.py` (lifespan memanggil `load_predictor()` dengan default `MODEL_BACKEND=dummy`, CORS ketat dari `CORS_ALLOWED_ORIGINS`, middleware `X-Request-Id`, handler RFC 7807, dan route awal `GET /v1/health`).
- **Cara Cek Berhasil**:
  ```powershell
  cd backend
  uv run ruff check app
  uv run uvicorn app.main:app --host 127.0.0.1 --port 7860
  ```
  Buka `http://127.0.0.1:7860/docs` (Swagger UI muncul) dan `http://127.0.0.1:7860/v1/health` mengembalikan `200 OK` dengan `"model_backend": "dummy"`.

---

### JALUR 5 — Supabase, Google OAuth, Migrasi 14 Tabel & Trigger 3 Kredit (`T07`)

#### `T07` (Hari 1–2 — total 7 jam): Setup Supabase + Google OAuth + Alembic 14 Tabel + Seed Harga Sementara
- **Apa yang sedang dikerjakan**: Menyiapkan seluruh infrastruktur data dan autentikasi di Supabase, membuat 14 tabel PostgreSQL secara otomatis lewat Alembic, memasang Trigger agar setiap akun baru terverifikasi otomatis menerima 3 kredit gratis, dan mengunci keamanan database (RLS).
- **File Target**: `backend/.env.example`, `backend/alembic.ini`, `backend/alembic/env.py`, `backend/alembic/versions/0001_initial_schema.py`, `backend/app/core/config.py`, `backend/app/db/session.py`, `backend/app/db/models.py`, `backend/app/db/seed.py`
- **Langkah Kerja**:
  1. **Hari 1 (Manual Klik-per-Klik)**: Ikuti [Bagian 3.2 (Supabase)](#32-supabase-daftar-akun-buat-proyek-catat-kunci--bucket-storage) dan [Bagian 3.3 (Google Cloud Console OAuth)](#33-google-cloud-console--supabase-pasang-tombol-masuk-dengan-google). Kirim nilai `SUPABASE_URL` dan `SUPABASE_ANON_KEY` (yang aman publik) ke Jalur 6 & Jalur 7.
  2. **Hari 2** *(setelah `T06` menyediakan `pyproject.toml`)*: Buat `backend/.env.example` (template kosong tanpa password asli — aman masuk Git!) dan simpan nilai asli di `backend/.env` lokal Anda (otomatis diabaikan Git).
  3. **Hari 2**: Implementasikan `app/core/config.py` (Pydantic `BaseSettings` untuk 25 env vars + Feature Flags), `app/db/session.py` (Supavisor port `6543`, **`prepare_threshold=None`**), dan `app/db/models.py` (14 model ORM SQLAlchemy 2.0).
  4. **Hari 2**: Buat migrasi `alembic/versions/0001_initial_schema.py` memakai DDL lengkap 14 tabel, partial unique index `uq_orders_active_payable_amount`, **Trigger `trg_auth_user_verified`**, dan **RLS deny-all** dari [TRD-kabarindong.md §4.2–4.4](../panduan-prroyek/TRD-kabarindong.md#L329-L625).
  5. **Hari 2**: Jalankan migrasi & seed harga sementara (Paket Hemat Rp10.000/10 kredit, Paket Reguler Rp35.000/50 kredit, API Sandbox gratis 100 req, API Basic Rp149.000/2.000 req):
     ```powershell
     cd backend
     uv run alembic upgrade head
     uv run python -m app.db.seed
     ```
- **Cara Cek Berhasil**:
  1. Di Supabase Dashboard → **Table Editor**, muncul seluruh 14 tabel (`users`, `plans`, `organizations`, dst.) dan tabel `plans` sudah terisi 4 paket awal.
  2. Di Supabase → **Authentication → Users**, coba buat 1 user uji email terverifikasi → cek tabel `public.users` langsung muncul baris baru dengan `credit_balance = 3` dan `public.credit_transactions` berisi `+3 SIGNUP_BONUS`!

---

### JALUR 6 — Setup Frontend Next.js Static Export, Login Email/Google & `mockData.ts` (`T08`)

#### `T08` (Hari 1–2 — total 7 jam): Inisialisasi Next.js (`pnpm`), Auth PKCE, `apiClient` & Data Tiruan
- **Apa yang sedang dikerjakan**: Menyiapkan proyek website Next.js yang siap di-export statis ke Cloudflare Pages, memasang login Email + Google nyata lewat Supabase, menyiapkan komponen Navbar/Cold-Start, dan membuat file `mockData.ts` supaya di Hari ke-3 Anda dan Jalur 1 langsung bisa membangun seluruh halaman tampilan secara paralel!
- **File Target**: `frontend/package.json`, `frontend/next.config.mjs`, `frontend/.env.example`, `frontend/src/lib/supabase.ts`, `frontend/src/lib/apiClient.ts`, `frontend/src/lib/types.ts`, `frontend/src/lib/mockData.ts`, `frontend/src/hooks/useAuth.ts`, `frontend/src/hooks/useHealthWarmup.ts`, `frontend/src/app/layout.tsx`, `frontend/src/app/auth/callback/page.tsx`, `frontend/src/components/Navbar.tsx`, `frontend/src/components/ColdStartBanner.tsx`
- **Langkah Kerja**:
  1. **Hari 1**: Daftar akun gratis **Cloudflare** ([Bagian 3.5 Langkah 1](#35-cloudflare-pages-daftar-akun--hubungkan-website-nextjs)), lalu inisialisasi Next.js di dalam `frontend/`:
     ```powershell
     cd frontend
     pnpm create next-app . --ts --tailwind --eslint --app --src-dir --import-alias "@/*" --use-pnpm
     pnpm add @supabase/supabase-js recharts wordcloud lucide-react
     pnpm add -D @types/wordcloud
     ```
  2. **Hari 1**: Atur `frontend/next.config.mjs` dengan `output: "export"`, `trailingSlash: true`, `images: { unoptimized: true }`. Bangun `Navbar.tsx` (tautan ke `/`, `/history`, `/pricing`, `/developer`, `/admin` khusus admin, dan tombol Login/Logout) serta `layout.tsx`.
  3. **Hari 2** *(setelah Jalur 5 selesai `T07a` & Jalur 1 selesai `T02`)*:
     - Isi `frontend/.env.local` (tidak masuk Git!) dengan `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, dan `NEXT_PUBLIC_API_BASE_URL` (URL smoke-test HF Spaces).
     - Bangun `lib/supabase.ts`, `hooks/useAuth.ts`, halaman login sederhana + `/auth/callback/page.tsx` untuk menangani **Login Email + Password** DAN **Masuk dengan Google (PKCE)**.
     - Bangun `lib/apiClient.ts` (otomatis kirim header `Authorization: Bearer` + parsing error RFC 7807) dan `ColdStartBanner.tsx` (cek `/v1/health` saat dibuka).
     - Buat `lib/types.ts` dan **`lib/mockData.ts`** persis mengikuti skema JSON `docs/openapi.yaml` (2 contoh artikel analisis K1–K8: 1 cukup kalimat ≥ 3, 1 kelas positif `< 3` kalimat; plus 5 item contoh Riwayat dan 1 contoh Order QRIS).
- **Cara Cek Berhasil**:
  1. Jalankan `pnpm run dev` → buka `http://localhost:3000` → uji **Daftar/Login Email** DAN uji klik **"Masuk dengan Google"** → berhasil masuk dan nama/email tampil di Navbar!
  2. Jalankan `pnpm run build` → sukses tanpa error dan terbentuk folder `frontend/out/`.

---

### JALUR 7 — Repo GitHub, Smoke-Test HF Spaces, Cloudflare Pages, CI & HTML Fixtures (`T09`)

#### `T09` (Hari 1–2 — total 7 jam): Fondasi DevOps Rp0 & Bahan Uji Offline
- **Apa yang sedang dikerjakan**: Menjadi pembuka jalur di Hari ke-1 pagi (membuat repo GitHub), membuktikan sejak dini bahwa server gratis HF Spaces bisa menjalankan Docker (`OQ-07`), menghubungkan website ke Cloudflare Pages, memasang robot CI otomatis, dan mengumpulkan salinan HTML portal berita agar pengetesan nanti tidak tergantung internet.
- **File Target**: `backend/Dockerfile`, `.github/workflows/ci.yml`, `.github/workflows/maintenance-cron.yml`, `backend/tests/fixtures/html/*`
- **Langkah Kerja**:
  1. **Hari 1 Pagi (Prioritas #1)**: Ikuti [Bagian 3.1](#31-github-buat-repo-public-upload-awal-undang-tim--github-projects) (buat repo Public `kabarindong`, push struktur folder awal, undang 6 teman, proteksi `main`).
  2. **Hari 1 Siang**: Ikuti [Bagian 3.4](#34-hugging-face-spaces-daftar-akun--smoke-test-server-docker-gratis) untuk *smoke-test* **Hugging Face Spaces Docker** (atau aktifkan Plan B Render bila HF dibatasi). Bagikan URL server aktif ke Jalur 6 & Jalur 1.
  3. **Hari 2**: Tulis `backend/Dockerfile` produksi (port `7860`, non-root UID `1000`, sesuai [TRD-kabarindong.md §11.1](../panduan-prroyek/TRD-kabarindong.md#L1186-L1217)), `.github/workflows/ci.yml`, dan `.github/workflows/maintenance-cron.yml` (tambahkan secrets `BACKEND_BASE_URL` & `INTERNAL_CRON_SECRET` di GitHub repo **Settings → Secrets and variables → Actions**).
  4. **Hari 2** *(setelah Jalur 6 merge `T08`)*: Ikuti [Bagian 3.5](#35-cloudflare-pages-daftar-akun--hubungkan-website-nextjs) untuk menayangkan website di Cloudflare Pages (`*.pages.dev`).
  5. **Hari 2**: Simpan 8–10 halaman HTML uji offline di `backend/tests/fixtures/html/`:
     - `valid_detik.html`, `valid_kompas.html` (artikel berita normal ≥ 200 kata)
     - `homepage_index.html` (halaman beranda/banyak link → harus jadi `NOT_AN_ARTICLE`)
     - `video_page.html` (halaman `/video/` → `NOT_AN_ARTICLE`)
     - `too_short.html` (teks < 100 kata → `CONTENT_TOO_SHORT`)
     - `english_news.html` (berita Inggris → `NOT_INDONESIAN`)
     - `paywall_page.html` (JSON-LD `isAccessibleForFree: false` → `PAYWALLED`)
     - `js_shell.html` (halaman React kosong `<div id="root"></div>` → `JS_REQUIRED`)
- **Cara Cek Berhasil**:
  - URL server backend (`/v1/health`) menjawab `200 OK`.
  - URL Cloudflare Pages (`*.pages.dev`) terbuka di browser.
  - Tab **Actions** di GitHub menunjukkan centang hijau pada workflow CI.
  - 8 file HTML tersimpan rapi di `backend/tests/fixtures/html/`.

---

## 5. Checklist Penutupan: Rapat Checkpoint 1 (Akhir Hari ke-2)

Di malam **Hari ke-2 (rapat 30 menit semua 7 orang)**, pastikan seluruh **8 kotak berikut tercentang hijau** sebelum melangkah ke **Hari ke-3 (Kerja Paralel Penuh + Sprint Anotasi)**:

- [ ] **1. GitHub & Tim Siap (`T01`, `T09`)**: Repo Public `kabarindong` aktif, seluruh 7 orang sudah berhasil `git clone` dan membuat minimal 1 Pull Request; 40 issue tampil di papan GitHub Projects; `.agents/` dan `.env` terabaikan di `.gitignore`.
- [ ] **2. Konfirmasi Dosen & Kickoff (`T01`)**: Konfirmasi dosen (SVM-First + QRIS manual + Rp0) sudah dikirim/dicatat di `docs/keputusan-kickoff.md`; proposal mitra sudah dikirim.
- [ ] **3. Kontrak API Terkunci (`T02`)**: `docs/openapi.yaml` lolos lint (`0 error`) dan ter-merge di `main`.
- [ ] **4. Supabase + Login Email & Google Jalan (`T07`, `T08`)**: 14 tabel aktif, RLS deny-all aktif, Trigger auto-provision **3 kredit gratis** teruji, dan Login Email maupun **Masuk dengan Google** sukses dites dari browser!
- [ ] **5. Server Backend & Hosting Web Hidup (`T09`)**: Smoke-test HF Spaces (atau Plan B Render) menjawab `200 OK` di `/v1/health`; Cloudflare Pages menayangkan situs awal Next.js; CI GitHub Actions hijau.
- [ ] **6. Model Tiruan Siap (`T05`, `T06`)**: `DummySentimentPredictor` terpasang di FastAPI (`MODEL_BACKEND=dummy`), Swagger UI `/docs` jalan, dan unit test dummy hijau.
- [ ] **7. Data Tiruan Frontend Siap (`T08`)**: `frontend/src/lib/mockData.ts`, `apiClient.ts`, dan `Navbar.tsx` ter-merge di `main` (Jalur 1 & Jalur 6 siap bangun semua halaman di Hari 3!).
- [ ] **8. Google Sheets Anotasi Siap (`T03`, `T04`)**: 4 tab di `Dataset Anotasi Kabarindong` sudah terisi (100 Kalibrasi, 2.500 Train/Val ber-prelabel, 600 Test Set buta, 160 Artikel) dan semua 7 anggota bisa mengeditnya mulai besok pagi Hari ke-3!

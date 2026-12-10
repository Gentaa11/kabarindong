# Technical Requirements Document (TRD) — Kabarindong (v1.0 / Tahap 0)

## Spesifikasi Arsitektur, Basis Data, API, Pipeline ML/NLP, Keamanan, Infrastruktur Rp0 & Pengujian

| Atribut Dokumen | Detail |
|---|---|
| **Nama Produk** | **Kabarindong** — Sistem Analisis Sentimen Berita Online Bahasa Indonesia Berbasis Polaritas Peristiwa Tingkat Kalimat Menggunakan Support Vector Machine melalui Web dan REST API |
| **Versi Dokumen** | `1.0` (Engineering-Ready TRD — Rilis Tahap 0: SVM-First & Tanpa Anggaran) |
| **Tanggal Penyusunan** | 9 Desember 2026 |
| **Status** | Final Draft — Siap Eksekusi Tim Engineering (7 Orang / 21 Hari) |
| **PRD Acuan** | [PRD-kabarindong.md](PRD-kabarindong.md) (v1.0) |
| **Dokumen Referensi** | [rencana-final-svm-first-pjbl.md](rencana-final-svm-first-pjbl.md) (v4), [revisi-rencana-tanpa-anggaran-pjbl.md](revisi-rencana-tanpa-anggaran-pjbl.md) (v3), [jawaban-analisis-lanjutan-pjbl.md](jawaban-analisis-lanjutan-pjbl.md) (v2), [analisis-ide-proyek-pjbl.md](analisis-ide-proyek-pjbl.md) (v1) |

---

## Daftar Isi

1. [Ringkasan Teknis & Matriks Keterlacakan PRD](#1-ringkasan-teknis--matriks-keterlacakan-prd)
2. [Arsitektur Sistem & Topologi Jaringan](#2-arsitektur-sistem--topologi-jaringan)
3. [Struktur Monorepo, Standar Kode & Katalog Environment Variables](#3-struktur-monorepo-standar-kode--katalog-environment-variables)
4. [Spesifikasi Basis Data PostgreSQL (DDL, Indeks, Trigger & RLS)](#4-spesifikasi-basis-data-postgresql-ddl-indeks-trigger--rls)
5. [Spesifikasi REST API `/v1`, Skema Pydantic & Rate Limiting](#5-spesifikasi-rest-api-v1-skema-pydantic--rate-limiting)
6. [Keamanan, Autentikasi JWT, API Key & Anti-SSRF](#6-keamanan-autentikasi-jwt-api-key--anti-ssrf)
7. [Mesin Validasi URL 8 Lapis, Scraping & Caching](#7-mesin-validasi-url-8-lapis-scraping--caching)
8. [Rekayasa Pipeline NLP 3 Jalur & Model Linear SVM](#8-rekayasa-pipeline-nlp-3-jalur--model-linear-svm)
9. [Rekayasa Billing QRIS Manual, Kredit Atomik & Maintenance Jobs](#9-rekayasa-billing-qris-manual-kredit-atomik--maintenance-jobs)
10. [Arsitektur Frontend Next.js (Static Export — Cloudflare Pages)](#10-arsitektur-frontend-nextjs-static-export--cloudflare-pages)
11. [Deployment, Dockerfile HF Spaces, CI/CD & Observabilitas](#11-deployment-dockerfile-hf-spaces-cicd--observabilitas)
12. [Strategi Pengujian Teknis, Keamanan, ML & Benchmark Kompleksitas](#12-strategi-pengujian-teknis-keamanan-ml--benchmark-kompleksitas)
13. [Titik Ekstensi Modular (Kesiapan Upgrade 1–3 Tanpa Bongkar Ulang)](#13-titik-ekstensi-modular-kesiapan-upgrade-13-tanpa-bongkar-ulang)
14. [Checklist Kesiapan Engineering](#14-checklist-kesiapan-engineering)

---

## 1. Ringkasan Teknis & Matriks Keterlacakan PRD

Dokumen ini menerjemahkan seluruh kebutuhan produk pada [PRD-kabarindong.md](PRD-kabarindong.md) menjadi spesifikasi rekayasa siap bangun untuk tim **7 orang** dengan anggaran **Rp0**.

### 1.1 Keputusan Teknis Utama yang Dikunci

| Area | Keputusan Teknis Final | Alasan Engineering |
|---|---|---|
| **Repositori & Tooling** | **1 Monorepo** (`backend/`, `frontend/`, `ml/`, `docs/`, `tests/`, `.github/`); Python **`uv`** (+ ekspor `requirements.txt` untuk Docker); Frontend **`pnpm`** | Sinkronisasi `openapi.yaml`, CI terpadu, build cepat, dan kemudahan audit 6 mata kuliah |
| **Frontend Rendering** | **Next.js App Router — Static Export (`output: 'export'`, CSR murni)** di **Cloudflare Pages** | 100% kompatibel paket gratis komersial Cloudflare Pages tanpa kompleksitas Edge SSR adapter |
| **Backend Gateway** | **FastAPI (Python 3.11+)** di **Hugging Face Spaces (Docker, CPU Basic 2 vCPU / 16 GB RAM, port `7860`)** sebagai **satu-satunya gateway data** | Isolasi bisnis & keamanan terpusat; frontend tidak pernah query PostgreSQL langsung |
| **Database & Koneksi** | **Supabase PostgreSQL 15+** via **SQLAlchemy 2 (sync, driver `psycopg` v3)** lewat **Supabase Transaction Pooler (port `6543`, IPv4)** + **RLS deny-all** pada PostgREST | Kompatibel dengan container IPv4-only di HF Spaces; `prepare_threshold=None` mencegah konflik Supavisor |
| **Autentikasi & Provisioning** | **Supabase Auth** (Google OAuth / Email terverifikasi); verifikasi **JWT lokal (JWKS / secret)** di FastAPI; **PostgreSQL Trigger** pada `auth.users` untuk auto-provision `public.users` + 3 kredit gratis | Nol latensi jaringan saat verifikasi JWT; pemberian 3 kredit gratis dijamin atomik & idempoten |
| **Distribusi Model SVM** | **Hybrid `MODEL_SOURCE=local|hf_hub`** (`local` default Tahap 0 di-bundle dalam Docker image + verifikasi SHA-256; `hf_hub` siap untuk Upgrade 3 IndoBERT) | *Cold start* instan tanpa unduh eksternal (model 2–20 MB), namun siap model besar di masa depan |
| **Cleanup & Expiry Jobs** | **Lazy expiration on-the-fly** saat query/transaksi + **GitHub Actions cron harian** ke `POST /internal/maintenance/cleanup` | Andal walau HF Spaces tidur saat idle, tanpa Redis/Celery, sekaligus mencegah *auto-pause* 7 hari Supabase |
| **Validasi Bahasa & Panjang** | **`lingua-py`** (khusus Bahasa Indonesia vs bahasa internasional utama, mengecualikan Melayu untuk cegah *false positive*); panjang teks **seragam ≥ 100 kata s.d. 10.000 kata** untuk URL maupun teks manual | Menutup `OQ-05` di PRD secara konsisten tanpa file model 126 MB (`fastText`) |
| **Retensi Teks & Hak Cipta** | **`text_snippet` maks. 240 karakter/kalimat** di `analyses.result` (akses privat pemilik akun); **TTL cache 24 jam** untuk cache analisis & teks penuh | Patuh hak cipta berita dan menjaga pemakaian database tetap jauh di bawah batas 500 MB Supabase |

### 1.2 Matriks Keterlacakan PRD → TRD

| Referensi PRD | Modul / Bagian TRD |
|---|---|
| `US-01`, `US-02` (URL 8 lapis, SSRF, scraping, input teks manual) | [Bagian 6.4](#64-anti-ssrf--dns-pinning), [Bagian 7](#7-mesin-validasi-url-8-lapis-scraping--caching) |
| `US-03`–`US-07` (8 Konten Inti K1–K8, rumus Net Tone v2 §8.3, cuplikan privat) | [Bagian 5.3](#53-skema-respons-json-dan-pydantic-v2), [Bagian 8](#8-rekayasa-pipeline-nlp-3-jalur--model-linear-svm) |
| `US-08`, `US-09`, `US-10` (Auth, 3 kredit gratis, kredit atomik, Riwayat) | [Bagian 4](#4-spesifikasi-basis-data-postgresql-ddl-indeks-trigger--rls), [Bagian 6.1](#61-verifikasi-jwt-supabase-lokal), [Bagian 9.1](#91-mekanisme-kredit-atomik-reserve--commit--release) |
| `US-11`–`US-13` (QRIS manual, kode unik, WA, dashboard admin & audit) | [Bagian 4](#4-spesifikasi-basis-data-postgresql-ddl-indeks-trigger--rls), [Bagian 9.2](#92-adapter-paymentprovider--alur-manualqrisprovider) |
| `US-14`–`US-16` (Partner API *by approval*, `X-API-Key`, rate limit, OpenAPI) | [Bagian 5](#5-spesifikasi-rest-api-v1-skema-pydantic--rate-limiting), [Bagian 6.2](#62-manajemen-api-key-sha-256--otorisasi-rbacabac) |
| `US-17`, `US-18` (Legal, `model_version`, 6 MK & E1–E5) | [Bagian 8.4](#84-kontrak-artefak-model-joblib--metadatajson), [Bagian 10](#10-arsitektur-frontend-nextjs-static-export--cloudflare-pages), [Bagian 12](#12-strategi-pengujian-teknis-keamanan-ml--benchmark-kompleksitas) |
| `NFR-01`–`NFR-08` (Latensi, RAM, keamanan, ACID, privasi, *cold start*, WCAG) | [Bagian 2](#2-arsitektur-sistem--topologi-jaringan), [Bagian 6](#6-keamanan-autentikasi-jwt-api-key--anti-ssrf), [Bagian 10](#10-arsitektur-frontend-nextjs-static-export--cloudflare-pages), [Bagian 11](#11-deployment-dockerfile-hf-spaces-cicd--observabilitas), [Bagian 12](#12-strategi-pengujian-teknis-keamanan-ml--benchmark-kompleksitas) |

---

## 2. Arsitektur Sistem & Topologi Jaringan

### 2.1 Diagram Kontainer & Batas Jaringan

```mermaid
flowchart TB
    subgraph Clients["Klien Publik (HTTPS TLS 1.3)"]
        B["Browser Pengguna Web & Admin"]
        P["Klien Sistem Mitra B2B / Postman"]
    end

    subgraph Edge["Cloudflare Pages (Static CDN, Rp0)"]
        FE["Next.js App Router Static Export (HTML/JS/CSS)"]
    end

    subgraph Compute["Hugging Face Spaces Docker (2 vCPU, 16 GB RAM, Port 7860)"]
        API["FastAPI + Uvicorn (2 workers max)"]
        MW["Middleware: Request-ID, CORS, Auth JWT/API-Key, Rate Limit"]
        SCR["Scraper & 8-Layer URL Guard (httpx + trafilatura + lingua-py)"]
        NLP["NLP 3-Path + Sastrawi lru_cache"]
        ML["SvmSentimentPredictor (Local .joblib / HF Hub)"]
        ANL["Analysis Engine (Net Tone AG-3, K1-K8)"]
        BIL["Billing Service (ManualQrisProvider + Atomic Ledger)"]
    end

    subgraph DataPlane["Supabase Platform (Rp0)"]
        AUTH["Supabase Auth (Google OAuth / Email PKCE)"]
        POOL["Supavisor Transaction Pooler (Port 6543, IPv4)"]
        DB[("PostgreSQL 15+ (500 MB, RLS Deny-All untuk PostgREST)")]
        ST["Supabase Storage (Bucket Privat: qris-assets, payment-proofs)"]
    end

    subgraph External["Eksternal"]
        NEWS["Portal Berita Online (HTTP/HTTPS Publik Only)"]
        GHA["GitHub Actions (CI pytest/Newman + Daily Maintenance Cron)"]
    end

    B -->|"HTTPS"| FE
    B -->|"OAuth/Email PKCE"| AUTH
    FE -->|"HTTPS + Bearer JWT"| MW
    P -->|"HTTPS + X-API-Key"| MW
    MW --> API
    API --> SCR -->|"DNS-pinned HTTPS"| NEWS
    API --> NLP --> ML --> ANL
    API --> BIL
    API -->|"psycopg v3 (prepare_threshold=None)"| POOL --> DB
    AUTH -.->|"Trigger AFTER INSERT/UPDATE"| DB
    BIL -->|"Service Role Signed URL"| ST
    GHA -->|"POST /internal/maintenance/cleanup"| MW
```

### 2.2 Siklus Permintaan End-to-End (`POST /v1/analyses`)

```mermaid
sequenceDiagram
    participant C as Klien (Web JWT / Mitra API Key)
    participant API as FastAPI Router & Auth MW
    participant RL as Postgres Rate Limiter
    participant DB as Supabase PostgreSQL
    participant SCR as URL Validator + Scraper
    participant ML as NLP + SvmSentimentPredictor

    C->>API: POST /v1/analyses {url}
    API->>API: Verifikasi JWT lokal (JWKS) atau SHA-256 X-API-Key
    API->>RL: Cek & increment rate_limit_buckets (atomik)
    alt Melebihi batas
        RL-->>C: 429 RATE_LIMITED + Retry-After
    end
    API->>SCR: L1-L4 sintaks, skema, normalisasi URL kanonik, blokir domain
    API->>DB: Cek riwayat akun sama <= 24 jam (url_hash)
    alt Cache hit akun sama (<= 24 jam)
        DB-->>C: 200 OK {cached: true, ...} (0 kredit)
    else Analisis baru
        API->>DB: Lazy release stale reservations (> 5 mnt) lalu RESERVE 1 kredit atomik
        alt Saldo/kuota habis
            DB-->>C: 402 INSUFFICIENT_CREDIT
        end
        API->>SCR: L5-L8 DNS-pinning anti-SSRF, fetch <= 5 MB, trafilatura, skor artikel, lingua-py >= 100 kata
        alt Validasi/scraping gagal
            API->>DB: RELEASE 1 kredit atomik
            API-->>C: 422/502/504 RFC 7807 {credit_charged: false}
        else Ekstraksi sukses
            API->>ML: Segmentasi -> Jalur SVM + Jalur Viz -> LinearSVC -> Net Tone AG-3 -> K1-K8
            API->>DB: COMMIT kredit + INSERT analyses (JSONB snippet <= 240 char) + UPSERT analysis_cache (TTL 24 jam) + INSERT usage_logs
            API-->>C: 200 OK + X-RateLimit-* + X-Quota-Remaining
        end
    end
```

### 2.3 Batasan Konkurensi & Portabilitas Infrastruktur

- **Uvicorn Worker**: Jalankan `uvicorn app.main:app --host 0.0.0.0 --port 7860 --workers 2` (model SVM < 20 MB per worker, total RAM 2 worker ±150–220 MB, nyaman di HF Spaces 16 GB maupun fallback Render/Koyeb 512 MB dengan `--workers 1`).
- **CORS**: Hanya mengizinkan origin dari `CORS_ALLOWED_ORIGINS` (mis. `https://kabarindong.pages.dev`, `http://localhost:3000`) dengan `allow_credentials=False` (karena autentikasi memakai header `Authorization: Bearer` dan `X-API-Key`, bukan cookie lintas-domain — lebih aman terhadap CSRF).
- **TLS**: Disediakan otomatis oleh Cloudflare Pages (frontend) dan Hugging Face Spaces proxy (backend).

---

## 3. Struktur Monorepo, Standar Kode & Katalog Environment Variables

### 3.1 Struktur Direktori Monorepo

```text
kabarindong/
├── .github/
│   └── workflows/
│       ├── ci.yml                        # Lint, pytest + coverage >= 75%, Newman contract test, Next.js build
│       ├── maintenance-cron.yml          # Cron harian 19:00 UTC (02:00 WIB) -> /internal/maintenance/cleanup
│       └── deploy-hf-space.yml           # Push folder backend/ ke Hugging Face Spaces pada tag/main
├── backend/
│   ├── Dockerfile                        # Multi-stage Python 3.11-slim, non-root UID 1000, port 7860
│   ├── pyproject.toml                    # Konfigurasi uv, pytest, ruff, mypy
│   ├── uv.lock
│   ├── requirements.txt                  # Diekspor dari uv lock untuk kompatibilitas Docker
│   ├── alembic.ini
│   ├── alembic/
│   │   └── versions/                     # Skrip migrasi DDL PostgreSQL terversi
│   ├── artifacts/
│   │   └── svm/
│   │       ├── model.joblib              # Bundel model LinearSVC terkalibrasi + word_coef_matrix + params
│   │       └── metadata.json             # model_version, sha256, metrik evaluasi, tanggal
│   ├── app/
│   │   ├── main.py                       # App factory FastAPI, lifespan (load model), exception handlers RFC 7807
│   │   ├── core/
│   │   │   ├── config.py                 # Pydantic BaseSettings + Feature Flags
│   │   │   ├── logging.py                # Structured JSON logger + request_id contextvar
│   │   │   ├── errors.py                 # AppProblemException -> RFC 7807 response builder
│   │   │   └── security.py               # Verifikasi JWT JWKS/HS256, SHA-256 API key, constant-time compare
│   │   ├── db/
│   │   │   ├── session.py                # SQLAlchemy engine (psycopg v3, prepare_threshold=None)
│   │   │   └── models.py                 # ORM SQLAlchemy 2.0 (14 tabel)
│   │   ├── api/
│   │   │   ├── deps.py                   # Dependency injection: auth principal, DB session, rate limiter
│   │   │   ├── v1/
│   │   │   │   ├── health.py             # GET /v1/health
│   │   │   │   ├── analyses.py           # POST /v1/analyses, /text, GET /v1/analyses, /{id}
│   │   │   │   └── usage.py              # GET /v1/usage
│   │   │   ├── web/
│   │   │   │   ├── me.py                 # GET /me, GET /plans
│   │   │   │   ├── orders.py             # POST/GET /orders, POST /orders/{id}/confirm-payment
│   │   │   │   └── partner.py            # /partner/applications, /partner/keys
│   │   │   ├── admin/
│   │   │   │   ├── orders.py             # GET /admin/orders, approve, reject
│   │   │   │   ├── partners.py           # GET /admin/partners, approve, reject
│   │   │   │   └── audit.py              # GET /admin/audit-logs
│   │   │   └── internal/
│   │   │       └── maintenance.py        # POST /internal/maintenance/cleanup
│   │   ├── scraper/
│   │   │   ├── validator.py              # L1-L5 normalizer, blocklist, DNS-pinned anti-SSRF
│   │   │   ├── fetcher.py                # httpx client, manual redirect loop <= 5, streaming <= 5 MB
│   │   │   ├── extractor.py              # trafilatura + pembersihan boilerplate + L7 skor artikel
│   │   │   └── language.py               # lingua-py detektor Bahasa Indonesia
│   │   ├── nlp/
│   │   │   ├── segmenter.py              # Segmentasi kalimat Indonesia (tangani singkatan & angka)
│   │   │   ├── preprocess.py             # preprocess_for_svm(), preprocess_for_viz(), Sastrawi lru_cache
│   │   │   └── resources/                # Daftar stopword (tanpa negasi), stopword berita, kamus baku
│   │   ├── ml/
│   │   │   ├── predictor.py              # Abstract Base Class SentimentPredictor
│   │   │   ├── svm_predictor.py          # Implementasi SvmSentimentPredictor + explainability + margin
│   │   │   └── loader.py                 # Factory local | hf_hub + verifikasi SHA-256
│   │   ├── analysis/
│   │   │   ├── aggregator.py             # Rumus Net Tone AG-3 (v2 §8.3) + guard + mixed + low_confidence
│   │   │   ├── lexical.py                # Counter + heapq.nlargest (Top 15, bigram, trigram, wordcloud, >= 3)
│   │   │   └── pipeline.py               # Orkestrator analyze_article() terpisah dari HTTP router
│   │   └── billing/
│   │       ├── provider.py               # Interface PaymentProvider
│   │       ├── manual_qris.py            # Implementasi ManualQrisProvider + kode unik 1-99
│   │       ├── credits.py                # Atomic reserve/commit/release + lazy sweeper
│   │       └── rate_limit.py             # Postgres sliding-window counter rate limiter
│   └── tests/
│       ├── conftest.py                   # TestClient, test DB, mock HTTP server lokal
│       ├── fixtures/html/                # Salinan HTML berita, indeks, paywall, non-ID untuk uji stabil
│       ├── unit/                         # Preprocessing, aggregator, lexical, validator, unique_code
│       ├── integration/                  # End-to-end API, kredit atomik, concurrency race test, QRIS flow
│       ├── security/                     # Suite anti-SSRF (IP privat, metadata cloud, redirect loop) & IDOR
│       └── ml/                           # Behavioral test CheckList (MFT, Invariance, Directional)
├── frontend/
│   ├── package.json                      # pnpm, Next.js 15, React 19, TypeScript, Tailwind, Recharts
│   ├── pnpm-lock.yaml
│   ├── next.config.mjs                   # output: 'export', images: { unoptimized: true }
│   ├── public/_redirects                 # Aturan rewrite opsional untuk Cloudflare Pages
│   └── src/
│       ├── app/                          # App Router pages (/, /analyses/detail, /history, /pricing, ...)
│       ├── components/                   # Komponen K1-K8, ColdStartBanner, ErrorBannerWithFallback, Nav
│       ├── lib/                          # apiClient.ts, supabase.ts, formatters.ts, types.ts
│       └── hooks/                        # useAuth, useHealthWarmup, useCreditBalance
├── ml/
│   ├── data/                             # Skrip pengumpulan korpus, MinHash LSH dedup, pre-labeling
│   ├── notebooks/                        # Eksperimen E1-E5, baseline, McNemar, kalibrasi, AG-1..AG-5
│   ├── benchmarks/                       # Benchmark empiris Big-O (200-5.000 kata)
│   └── train_svm.py                      # Skrip training reproduksibel -> ekspor model.joblib + metadata.json
├── docs/
│   ├── openapi.yaml                      # Kontrak OpenAPI 3.1 (API-first)
│   ├── panduan-anotasi-v1.md             # Salinan resmi Panduan Anotasi Tugas 1 (R1-R20)
│   ├── datasheet.md                      # Datasheet for Dataset
│   ├── model-card.md                     # Model Card Linear SVM v1.0
│   ├── postman/                          # Postman Collection + environment template
│   └── examples/                         # Contoh klien Python (httpx) & JavaScript (fetch)
└── tests/
    └── contract/                         # Skrip eksekusi Newman terhadap docs/openapi.yaml & Postman
```

### 3.2 Standar Kode & Alur Git (Tim 7 Orang)

- **Python**: `ruff` (linter + formatter, max line length 100), type hints wajib di seluruh fungsi publik, Pydantic v2 strict validation, `mypy` pada paket `app/core`, `app/billing`, `app/ml`.
- **TypeScript/Next.js**: `eslint` + `prettier`, TypeScript `strict: true`, komponen modular per konten K1–K8.
- **Git Branching**: `main` (terproteksi, wajib CI hijau & minimal 1 review PR) ← `feat/<scope>-<desc>`, `fix/<desc>`, `ml/<exp>`.
- **Conventional Commits**: `feat:`, `fix:`, `docs:`, `test:`, `chore:`, `refactor:`.

### 3.3 Katalog Environment Variables

| Variabel | Layanan | Wajib | Contoh / Default | Keterangan |
|---|---|---|---|---|
| `APP_ENV` | Backend | Ya | `production` / `staging` / `test` | Mode runtime aplikasi |
| `DATABASE_URL` | Backend | Ya | `postgresql+psycopg://postgres.<ref>:<pw>@aws-0-ap-southeast-1.pooler.supabase.com:6543/postgres?sslmode=require` | Koneksi runtime via Supavisor Transaction Pooler (IPv4) |
| `DATABASE_MIGRATION_URL` | CI / Dev | Ya | `postgresql+psycopg://...@...pooler.supabase.com:5432/postgres?sslmode=require` | Session Pooler port `5432` khusus migrasi Alembic |
| `SUPABASE_URL` | Backend & FE | Ya | `https://<project-ref>.supabase.co` | Base URL proyek Supabase |
| `SUPABASE_ANON_KEY` | Frontend | Ya | `eyJ...` | Kunci publik Supabase Auth (hanya di frontend) |
| `SUPABASE_SERVICE_ROLE_KEY` | Backend | Ya | `eyJ...` | Rahasia server khusus Storage signed URL & operasi admin |
| `SUPABASE_JWT_SECRET` | Backend | Opsional | `<hs256-secret>` | Fallback verifikasi HS256 bila proyek memakai symmetric JWT |
| `SUPABASE_JWKS_URL` | Backend | Ya | `https://<ref>.supabase.co/auth/v1/.well-known/jwks.json` | Endpoint JWKS untuk verifikasi JWT lokal (cache 1 jam) |
| `CORS_ALLOWED_ORIGINS` | Backend | Ya | `https://kabarindong.pages.dev` | Daftar origin frontend diizinkan (pisahkan koma) |
| `MODEL_BACKEND` | Backend | Ya | `svm` | Pilihan predictor (`svm` di Tahap 0; `indobert` di Upgrade 3) |
| `MODEL_SOURCE` | Backend | Ya | `local` | `local` (bundle Docker) atau `hf_hub` (unduh saat startup) |
| `MODEL_LOCAL_DIR` | Backend | Ya | `/app/artifacts/svm` | Path lokal `model.joblib` & `metadata.json` |
| `HF_MODEL_REPO` | Backend | Opsional | `kabarindong/svm-news-id` | Repo Hugging Face Hub saat `MODEL_SOURCE=hf_hub` |
| `HF_TOKEN` | Backend | Opsional | `hf_...` | Token baca untuk repo model privat (jika ada) |
| `INTERNAL_CRON_SECRET` | Backend & CI | Ya | `<32-byte-hex>` | Rahasia autentikasi `POST /internal/maintenance/cleanup` |
| `QRIS_MERCHANT_NAME` | Backend | Ya | `Kabarindong Digital` | Nama merchant resmi yang ditampilkan di halaman checkout |
| `QRIS_IMAGE_STORAGE_PATH` | Backend | Ya | `qris-assets/qris-static.png` | Path gambar QRIS statis di Supabase Storage |
| `ADMIN_WHATSAPP_NUMBER` | Backend & FE | Ya | `628xxxxxxxxxx` | Nomor WA khusus admin untuk tautan `wa.me` |
| `ADMIN_OPERATIONAL_HOURS` | Backend & FE | Ya | `08.00–21.00 WIB (maks. 1×24 jam)` | Informasi jam verifikasi manual |
| `ENABLE_ENTITIES` | Backend | Opsional | `false` | Feature flag Upgrade 1/3 |
| `ENABLE_BATCH` | Backend | Opsional | `false` | Feature flag Upgrade 1 |
| `ENABLE_TITLE_VS_BODY` | Backend | Opsional | `false` | Feature flag Upgrade 1 |
| `NEXT_PUBLIC_API_BASE_URL` | Frontend | Ya | `https://<space>.hf.space` | URL publik backend FastAPI |
| `NEXT_PUBLIC_SUPABASE_URL` | Frontend | Ya | `https://<ref>.supabase.co` | URL Supabase Auth |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Frontend | Ya | `eyJ...` | Kunci anon Supabase Auth |

---

## 4. Spesifikasi Basis Data PostgreSQL (DDL, Indeks, Trigger & RLS)

### 4.1 Konfigurasi SQLAlchemy untuk Supabase Pooler

```python
# backend/app/db/session.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    pool_size=5,
    max_overflow=5,
    pool_pre_ping=True,
    pool_recycle=300,
    connect_args={
        "prepare_threshold": None,  # WAJIB untuk Supabase Supavisor Transaction Pooler (port 6543)
        "connect_timeout": 10,
    },
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
```

### 4.2 Skema DDL PostgreSQL Lengkap (14 Tabel)

Skrip berikut menjadi migrasi awal Alembic (`0001_initial_schema.py`):

```sql
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- 1. USERS (disinkronkan dari auth.users via trigger setelah email terverifikasi)
CREATE TABLE public.users (
    id              UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email           TEXT NOT NULL UNIQUE,
    name            TEXT NOT NULL DEFAULT '',
    auth_provider   TEXT NOT NULL DEFAULT 'email',
    role            TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
    credit_balance  INTEGER NOT NULL DEFAULT 3 CHECK (credit_balance >= 0),
    credit_reserved INTEGER NOT NULL DEFAULT 0 CHECK (credit_reserved >= 0),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. PLANS (paket kredit sekali beli B2C & paket kuota B2B)
CREATE TABLE public.plans (
    id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code               TEXT NOT NULL UNIQUE,
    name               TEXT NOT NULL,
    channel            TEXT NOT NULL CHECK (channel IN ('web', 'api')),
    price_idr          INTEGER NOT NULL CHECK (price_idr >= 0),
    credits_or_quota   INTEGER NOT NULL CHECK (credits_or_quota > 0),
    validity_days      INTEGER NULL CHECK (validity_days IS NULL OR validity_days > 0),
    rate_limit_per_min INTEGER NOT NULL DEFAULT 10 CHECK (rate_limit_per_min > 0),
    description        TEXT NOT NULL DEFAULT '',
    is_active          BOOLEAN NOT NULL DEFAULT TRUE,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. ORGANIZATIONS (siap B2B & by-approval onboarding)
CREATE TABLE public.organizations (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name             TEXT NOT NULL,
    org_type         TEXT NOT NULL CHECK (org_type IN ('humas', 'kampus', 'media', 'riset', 'swasta', 'lainnya')),
    use_case_summary TEXT NOT NULL,
    pic_contact      TEXT NOT NULL,
    status           TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED', 'SUSPENDED')),
    rejection_reason TEXT NULL,
    plan_id          UUID NULL REFERENCES public.plans(id),
    api_quota_total  INTEGER NOT NULL DEFAULT 0 CHECK (api_quota_total >= 0),
    api_quota_used   INTEGER NOT NULL DEFAULT 0 CHECK (api_quota_used >= 0),
    quota_expires_at TIMESTAMPTZ NULL,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. ORG_MEMBERS (keanggotaan multi-peran organisasi)
CREATE TABLE public.org_members (
    user_id    UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    org_id     UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    role       TEXT NOT NULL DEFAULT 'owner' CHECK (role IN ('owner', 'developer', 'viewer')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, org_id)
);

-- 5. API_KEYS (hanya simpan hash SHA-256; siap environment test/live & scopes)
CREATE TABLE public.api_keys (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id       UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    created_by   UUID NOT NULL REFERENCES public.users(id),
    label        TEXT NOT NULL DEFAULT 'Default Key',
    environment  TEXT NOT NULL DEFAULT 'live' CHECK (environment IN ('test', 'live')),
    key_prefix   TEXT NOT NULL,
    key_hash     CHAR(64) NOT NULL UNIQUE,
    scopes       TEXT[] NOT NULL DEFAULT ARRAY['analyses:write', 'analyses:read', 'usage:read'],
    revoked_at   TIMESTAMPTZ NULL,
    last_used_at TIMESTAMPTZ NULL,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_api_keys_org_active ON public.api_keys(org_id) WHERE revoked_at IS NULL;

-- 6. ORDERS (adapter-agnostic untuk ManualQrisProvider & nanti MidtransProvider)
CREATE TABLE public.orders (
    id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_code         TEXT NOT NULL UNIQUE,
    user_id            UUID NOT NULL REFERENCES public.users(id),
    org_id             UUID NULL REFERENCES public.organizations(id),
    plan_id            UUID NOT NULL REFERENCES public.plans(id),
    provider           TEXT NOT NULL DEFAULT 'manual_qris' CHECK (provider IN ('manual_qris', 'midtrans')),
    provider_reference TEXT NULL,
    base_amount        INTEGER NOT NULL CHECK (base_amount > 0),
    unique_code        INTEGER NOT NULL DEFAULT 0 CHECK (unique_code BETWEEN 0 AND 99),
    payable_amount     INTEGER NOT NULL CHECK (payable_amount > 0),
    status             TEXT NOT NULL DEFAULT 'MENUNGGU_PEMBAYARAN' CHECK (
                           status IN ('MENUNGGU_PEMBAYARAN', 'MENUNGGU_VERIFIKASI', 'DISETUJUI', 'DITOLAK', 'KEDALUWARSA')
                       ),
    proof_storage_path TEXT NULL,
    rejection_reason   TEXT NULL,
    expires_at         TIMESTAMPTZ NOT NULL,
    confirmed_by_user_at TIMESTAMPTZ NULL,
    reviewed_at        TIMESTAMPTZ NULL,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
-- Mencegah dua pesanan aktif memiliki payable_amount identik (anti bentrok mutasi QRIS)
CREATE UNIQUE INDEX uq_orders_active_payable_amount
    ON public.orders(payable_amount)
    WHERE status IN ('MENUNGGU_PEMBAYARAN', 'MENUNGGU_VERIFIKASI');
CREATE INDEX idx_orders_status_created ON public.orders(status, created_at ASC);
CREATE INDEX idx_orders_user_created ON public.orders(user_id, created_at DESC);

-- 7. CREDIT_RESERVATIONS (pelacakan eksak TTL 5 menit per penahanan kredit)
CREATE TABLE public.credit_reservations (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id    UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    status     TEXT NOT NULL DEFAULT 'RESERVED' CHECK (status IN ('RESERVED', 'COMMITTED', 'RELEASED')),
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at TIMESTAMPTZ NULL
);
CREATE INDEX idx_credit_res_active_exp
    ON public.credit_reservations(expires_at)
    WHERE status = 'RESERVED';

-- 8. CREDIT_TRANSACTIONS (buku besar append-only — dilarang UPDATE/DELETE)
CREATE TABLE public.credit_transactions (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id      UUID NOT NULL REFERENCES public.users(id),
    amount       INTEGER NOT NULL CHECK (amount <> 0),
    reason       TEXT NOT NULL CHECK (reason IN ('SIGNUP_BONUS', 'ANALYSIS_USAGE', 'ORDER_TOPUP', 'ADMIN_ADJUSTMENT', 'REFUND')),
    reference_id TEXT NULL,                       -- UUID order::text atau ULID analyses.id (anl_01J...)
    note         TEXT NULL,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_credit_tx_user_created ON public.credit_transactions(user_id, created_at DESC);

-- 9. AUDIT_LOGS (jejak audit permanen untuk approval QRIS & Partner API)
CREATE TABLE public.audit_logs (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    actor_id    UUID NOT NULL REFERENCES public.users(id),
    action      TEXT NOT NULL,
    target_type TEXT NOT NULL,
    target_id   TEXT NOT NULL,                    -- UUID order/org::text atau ID target lain
    note        TEXT NULL,
    metadata    JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_audit_logs_created ON public.audit_logs(created_at DESC);

-- 10. ANALYSES (hasil terstruktur JSONB berversi + indeks riwayat per akun/org)
CREATE TABLE public.analyses (
    id             TEXT PRIMARY KEY,              -- Format ULID/prefixed: anl_01J...
    user_id        UUID NULL REFERENCES public.users(id),
    org_id         UUID NULL REFERENCES public.organizations(id),
    api_key_id     UUID NULL REFERENCES public.api_keys(id),
    channel        TEXT NOT NULL CHECK (channel IN ('web', 'api')),
    input_type     TEXT NOT NULL CHECK (input_type IN ('url', 'text')),
    canonical_url  TEXT NULL,
    url_hash       CHAR(64) NULL,
    portal         TEXT NULL,
    title          TEXT NOT NULL,
    label          TEXT NOT NULL CHECK (label IN ('positive', 'neutral', 'negative')),
    confidence     REAL NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
    net_tone       REAL NOT NULL CHECK (net_tone >= -1 AND net_tone <= 1),
    intensity      REAL NOT NULL CHECK (intensity >= 0 AND intensity <= 1),
    is_mixed       BOOLEAN NOT NULL DEFAULT FALSE,
    low_confidence BOOLEAN NOT NULL DEFAULT FALSE,
    result         JSONB NOT NULL,
    schema_version TEXT NOT NULL DEFAULT '1.0',
    model_version  TEXT NOT NULL,
    processing_ms  INTEGER NOT NULL CHECK (processing_ms >= 0),
    created_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_analyses_owner CHECK (user_id IS NOT NULL OR org_id IS NOT NULL)
);
CREATE INDEX idx_analyses_user_created ON public.analyses(user_id, created_at DESC);
CREATE INDEX idx_analyses_org_created ON public.analyses(org_id, created_at DESC);
CREATE INDEX idx_analyses_user_urlhash_created ON public.analyses(user_id, url_hash, created_at DESC) WHERE url_hash IS NOT NULL;
CREATE INDEX idx_analyses_org_urlhash_created ON public.analyses(org_id, url_hash, created_at DESC) WHERE url_hash IS NOT NULL;
CREATE INDEX idx_analyses_user_label ON public.analyses(user_id, label, created_at DESC);

-- 11. ANALYSIS_CACHE (TTL ketat 24 jam — tidak menyimpan arsip permanen teks penuh)
CREATE TABLE public.analysis_cache (
    url_hash        CHAR(64) PRIMARY KEY,
    canonical_url   TEXT NOT NULL,
    model_version   TEXT NOT NULL,
    result_snapshot JSONB NOT NULL,
    expires_at      TIMESTAMPTZ NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_analysis_cache_exp ON public.analysis_cache(expires_at);

-- 12. JOBS (fondasi arsitektur siap Upgrade 1: proses asinkron & batch API)
CREATE TABLE public.jobs (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID NULL REFERENCES public.users(id),
    org_id      UUID NULL REFERENCES public.organizations(id),
    job_type    TEXT NOT NULL DEFAULT 'single_analysis',
    status      TEXT NOT NULL DEFAULT 'QUEUED' CHECK (status IN ('QUEUED', 'RUNNING', 'COMPLETED', 'FAILED')),
    payload     JSONB NOT NULL DEFAULT '{}'::jsonb,
    analysis_id TEXT NULL REFERENCES public.analyses(id),
    error_code  TEXT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 13. RATE_LIMIT_BUCKETS (rate limiting di Postgres tanpa Redis)
CREATE TABLE public.rate_limit_buckets (
    bucket_key   TEXT NOT NULL,
    window_start TIMESTAMPTZ NOT NULL,
    request_count INTEGER NOT NULL DEFAULT 1,
    PRIMARY KEY (bucket_key, window_start)
);
CREATE INDEX idx_rl_window_start ON public.rate_limit_buckets(window_start);

-- 14. USAGE_LOGS (telemetri request API & latensi)
CREATE TABLE public.usage_logs (
    id          BIGSERIAL PRIMARY KEY,
    user_id     UUID NULL REFERENCES public.users(id),
    api_key_id  UUID NULL REFERENCES public.api_keys(id),
    endpoint    TEXT NOT NULL,
    status_code SMALLINT NOT NULL,
    error_code  TEXT NULL,
    latency_ms  INTEGER NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_usage_logs_created ON public.usage_logs(created_at DESC);
```

### 4.3 PostgreSQL Trigger Auto-Provisioning Akun & 3 Kredit Gratis

Trigger berjalan atomik saat akun baru terverifikasi di `auth.users` (langsung untuk Google OAuth, atau saat tautan verifikasi email diklik):

```sql
CREATE OR REPLACE FUNCTION public.handle_verified_auth_user()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_provider TEXT;
    v_name     TEXT;
    v_inserted UUID;
BEGIN
    -- Hanya provision akun yang sudah terverifikasi emailnya
    IF NEW.email_confirmed_at IS NULL THEN
        RETURN NEW;
    END IF;

    v_provider := COALESCE(NEW.raw_app_meta_data ->> 'provider', 'email');
    v_name := COALESCE(
        NEW.raw_user_meta_data ->> 'full_name',
        NEW.raw_user_meta_data ->> 'name',
        split_part(NEW.email, '@', 1)
    );

    INSERT INTO public.users (id, email, name, auth_provider, role, credit_balance, credit_reserved)
    VALUES (NEW.id, lower(NEW.email), v_name, v_provider, 'user', 3, 0)
    ON CONFLICT (id) DO NOTHING
    RETURNING id INTO v_inserted;

    -- Catat buku besar SIGNUP_BONUS tepat 1 kali jika baris baru benar-benar dibuat
    IF v_inserted IS NOT NULL THEN
        INSERT INTO public.credit_transactions (user_id, amount, reason, note)
        VALUES (v_inserted, 3, 'SIGNUP_BONUS', '3 kredit gratis aktivasi akun baru');
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_auth_user_verified ON auth.users;
CREATE TRIGGER trg_auth_user_verified
    AFTER INSERT OR UPDATE OF email_confirmed_at ON auth.users
    FOR EACH ROW
    EXECUTE FUNCTION public.handle_verified_auth_user();
```

### 4.4 Kebijakan Row Level Security (RLS) Supabase

Karena FastAPI bertindak sebagai **satu-satunya gateway data**, aktifkan RLS pada seluruh tabel di skema `public` **tanpa kebijakan permisif** untuk peran `anon` maupun `authenticated`:

```sql
DO $$
DECLARE
    tbl TEXT;
BEGIN
    FOREACH tbl IN ARRAY ARRAY[
        'users', 'plans', 'organizations', 'org_members', 'api_keys',
        'orders', 'credit_reservations', 'credit_transactions', 'audit_logs',
        'analyses', 'analysis_cache', 'jobs', 'rate_limit_buckets', 'usage_logs'
    ]
    LOOP
        EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY;', tbl);
        EXECUTE format('REVOKE ALL ON public.%I FROM anon, authenticated;', tbl);
    END LOOP;
END $$;
```

---

## 5. Spesifikasi REST API `/v1`, Skema Pydantic & Rate Limiting

### 5.1 Katalog Lengkap Endpoint

#### A. Endpoint Publik & Partner API (`/v1`)

| Method | Path | Auth | Rate Limit Default | Deskripsi |
|---|---|---|---|---|
| `GET` | `/v1/health` | Publik | 60 req/mnt per IP | Status API, koneksi DB, `model_backend`, `model_version`, `uptime_seconds` |
| `POST` | `/v1/analyses` | Bearer JWT / `X-API-Key` | Web: 10/mnt · API: sesuai paket | Analisis sentimen artikel berita dari URL (8 lapis validasi + K1–K8) |
| `POST` | `/v1/analyses/text` | Bearer JWT / `X-API-Key` | Web: 10/mnt · API: sesuai paket | Fallback analisis dari judul + teks berita manual (100–10.000 kata) |
| `GET` | `/v1/analyses` | Bearer JWT / `X-API-Key` | 30 req/mnt | Riwayat analisis milik akun/organisasi (`?page=1&page_size=20&label=negative&q=beras`) |
| `GET` | `/v1/analyses/{id}` | Bearer JWT / `X-API-Key` | 60 req/mnt | Detail lengkap K1–K8 dari `analyses.result` (**0 kredit**) |
| `GET` | `/v1/usage` | Bearer JWT / `X-API-Key` | 30 req/mnt | Saldo kredit & reserved (Web) atau sisa kuota, masa aktif & rate limit (API) |

#### B. Endpoint Internal Web, Billing, Partner & Admin

| Method | Path | Auth & Peran | Deskripsi |
|---|---|---|---|
| `GET` | `/me` | Bearer JWT | Profil user, peran (`user`/`admin`), saldo `credit_balance`, status organisasi |
| `GET` | `/plans` | Publik | Daftar paket aktif (`?channel=web` atau `api`) |
| `POST` | `/orders` | Bearer JWT | Buat pesanan QRIS (`{plan_id, org_id?}`) → nomor `ORD-...`, kode unik, URL gambar QRIS |
| `GET` | `/orders` | Bearer JWT | Daftar pesanan milik pengguna beserta statusnya |
| `GET` | `/orders/{id}` | Bearer JWT (pemilik) | Detail instruksi pembayaran QRIS + signed URL bukti (jika ada) + tautan `wa.me` |
| `POST` | `/orders/{id}/confirm-payment` | Bearer JWT (pemilik) | Ubah status ke `MENUNGGU_VERIFIKASI` + unggah bukti opsional (`multipart/form-data`, ≤ 2 MB) |
| `POST` | `/partner/applications` | Bearer JWT | Ajukan pendaftaran organisasi Partner API (`status = PENDING`) |
| `GET` | `/partner/applications/me` | Bearer JWT | Status pengajuan organisasi milik pengguna |
| `POST` | `/partner/keys` | Bearer JWT (`owner`/`developer`, org `APPROVED`) | Terbitkan API key baru (kunci mentah dikembalikan **tepat sekali**) |
| `GET` | `/partner/keys` | Bearer JWT (anggota org) | Daftar metadata API key (`id`, `label`, `environment`, `key_prefix`, `revoked_at`, `last_used_at`) |
| `DELETE` | `/partner/keys/{key_id}` | Bearer JWT (`owner`/`developer`) | Cabut (`revoke`) API key secara permanen |
| `GET` | `/admin/orders` | Bearer JWT (`role = admin`) | Antrean pesanan (`?status=MENUNGGU_VERIFIKASI`, terurut FIFO) |
| `POST` | `/admin/orders/{id}/approve` | Bearer JWT (`role = admin`) | Setujui pembayaran pasca cek mutasi → tambah kredit/kuota atomik + audit log |
| `POST` | `/admin/orders/{id}/reject` | Bearer JWT (`role = admin`) | Tolak pembayaran (`{reason}` wajib) + audit log |
| `GET` | `/admin/partners` | Bearer JWT (`role = admin`) | Daftar pengajuan organisasi (`?status=PENDING`) |
| `POST` | `/admin/partners/{org_id}/approve` | Bearer JWT (`role = admin`) | Setujui mitra + tetapkan `plan_id` / kuota awal + audit log |
| `POST` | `/admin/partners/{org_id}/reject` | Bearer JWT (`role = admin`) | Tolak pengajuan mitra (`{reason}` wajib) + audit log |
| `GET` | `/admin/audit-logs` | Bearer JWT (`role = admin`) | Daftar log audit terpaginasi |
| `POST` | `/internal/maintenance/cleanup` | Header `X-Internal-Cron-Secret` | Eksekusi pembersihan harian (stale reservations, order expired, cache TTL, rate limit buckets) |

### 5.2 Header Standar Respons

Setiap respons sukses pada `/v1/*` menyertakan:
- `X-Request-Id`: UUID korelasi log backend.
- `X-RateLimit-Limit`: batas permintaan per menit.
- `X-RateLimit-Remaining`: sisa kuota rate limit pada jendela berjalan.
- `X-RateLimit-Reset`: UNIX timestamp (detik) reset jendela rate limit.
- `X-Quota-Remaining`: sisa kredit akun (Web) atau sisa kuota organisasi (API).
- Pada `429 Too Many Requests`: wajib sertakan `Retry-After` (detik).

### 5.3 Skema Request & Response Pydantic v2

```python
# backend/app/schemas/analysis.py (ringkasan kontrak inti)
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field

SentimentLabel = Literal["positive", "neutral", "negative"]

class UrlAnalysisRequest(BaseModel):
    url: str = Field(..., min_length=4, max_length=2048)

class TextAnalysisRequest(BaseModel):
    title: str = Field(..., min_length=5, max_length=500)
    content: str = Field(..., min_length=100, max_length=120_000)  # Validasi eksak: 100-10.000 kata
    portal: str | None = Field(default=None, max_length=120)
    source_url: str | None = Field(default=None, max_length=2048)

class SentimentSummary(BaseModel):
    label: SentimentLabel
    confidence: float = Field(..., ge=0.0, le=1.0)
    net_tone: float = Field(..., ge=-1.0, le=1.0)
    intensity: float = Field(..., ge=0.0, le=1.0)
    mixed: bool
    low_confidence: bool
    probabilities: dict[SentimentLabel, float]

class SentenceResult(BaseModel):
    index: int
    is_title: bool
    text_snippet: str = Field(..., max_length=243)  # Maks 240 karakter + "..."
    label: SentimentLabel
    confidence: float
    score: float
    top_terms: list[dict[str, float | str]]

class AnalysisHistoryItem(BaseModel):
    id: str
    input_type: Literal["url", "text"]
    portal: str | None
    title: str
    label: SentimentLabel
    confidence: float
    mixed: bool
    low_confidence: bool
    created_at: datetime

class PaginatedHistoryResponse(BaseModel):
    items: list[AnalysisHistoryItem]
    page: int
    page_size: int
    total_items: int
    total_pages: int
```

### 5.4 Format Error Standar RFC 7807 (`application/problem+json`)

```json
{
  "type": "https://kabarindong.docs/errors/source-blocked",
  "title": "Portal membatasi akses otomatis",
  "status": 502,
  "detail": "Portal sumber mengembalikan HTTP 403 atau proteksi anti-bot. Gunakan tab Input Teks Manual.",
  "instance": "/v1/analyses",
  "code": "SOURCE_BLOCKED",
  "credit_charged": false,
  "request_id": "req_01JSVM9A2B3C"
}
```

Seluruh 17 kode error standar mengikuti katalog pada [PRD-kabarindong.md](PRD-kabarindong.md#L575-L593) (`INVALID_URL_FORMAT`, `UNSUPPORTED_SCHEME`, `BLOCKED_DOMAIN`, `PRIVATE_ADDRESS`, `DNS_FAILED`, `SOURCE_NOT_FOUND`, `SOURCE_UNREACHABLE`, `SOURCE_TIMEOUT`, `SOURCE_BLOCKED`, `NOT_HTML`, `NOT_AN_ARTICLE`, `CONTENT_TOO_SHORT`, `PAYWALLED`, `NOT_INDONESIAN`, `JS_REQUIRED`, `INSUFFICIENT_CREDIT`, `RATE_LIMITED`), seluruhnya menjamin `"credit_charged": false`.

### 5.5 Algoritma Rate Limiting di PostgreSQL (Sliding Window Counter)

Menggunakan 1 query upsert atomik tanpa Redis ($O(1)$ lookup indeks PK):

```sql
-- Increment counter untuk menit saat ini (bucket_key = 'api:<key_id>' atau 'user:<uid>' atau 'ip:<ip>')
INSERT INTO public.rate_limit_buckets (bucket_key, window_start, request_count)
VALUES (:bucket_key, date_trunc('minute', NOW()), 1)
ON CONFLICT (bucket_key, window_start)
DO UPDATE SET request_count = public.rate_limit_buckets.request_count + 1
RETURNING request_count;
```

Untuk memperhalus lonjakan batas menit (*sliding window approximation*):

$$\text{estimated\_count} = c_{\text{curr}} + c_{\text{prev}} \times \left(1 - \frac{\text{detik\_berjalan}}{60}\right)$$

Jika $\text{estimated\_count} > \text{limit}$, kembalikan `429 RATE_LIMITED` dengan `Retry-After = 60 - detik_berjalan`.

---

## 6. Keamanan, Autentikasi JWT, API Key & Anti-SSRF

### 6.1 Verifikasi JWT Supabase Lokal

- FastAPI memeriksa header `Authorization: Bearer <token>` secara lokal menggunakan `PyJWT`:
  1. Baca header JWT (`alg`, `kid`).
  2. Jika asimetris (`ES256`/`RS256`): ambil *signing key* dari `PyJWKClient(settings.SUPABASE_JWKS_URL, cache_jwk_set=True, lifespan=3600)`.
  3. Jika simetris (`HS256`): verifikasi dengan `settings.SUPABASE_JWT_SECRET`.
  4. Validasi klaim wajib: `aud == "authenticated"`, `exp` belum kedaluwarsa, `sub` berupa UUID valid.
  5. Muat profil `public.users` berdasar `sub`. Jika pengguna belum terverifikasi email (tidak ada baris di `public.users`), kembalikan `403 EMAIL_NOT_VERIFIED`.
- **Anti-Disposable Email**: Daftar domain email sekali pakai (mis. `mailinator.com`, `tempmail.com`, `guerrillamail.com`, `10minutemail.com`) diblokir di frontend sebelum signup dan dicek kembali di backend saat klaim/akses pertama.

### 6.2 Manajemen API Key SHA-256 & Otorisasi RBAC/ABAC

- **Generasi API Key**:
  - Format: `<prefix><random_32_bytes_urlsafe_base64>` dengan prefix `sk_test_` (`environment='test'`) atau `sk_live_` (`environment='live'`).
  - Entropi: `secrets.token_urlsafe(32)` (256-bit cryptographically secure).
  - Penyimpanan: hanya `key_prefix` (12 karakter pertama untuk tampilan UI) dan `key_hash = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()`.
- **Verifikasi Request `X-API-Key`**:
  - Hitung `SHA-256` dari nilai header → lookup indeks unik `api_keys.key_hash` → pastikan `revoked_at IS NULL`, `organizations.status == 'APPROVED'`, `scope` sesuai endpoint, dan `api_quota_used < api_quota_total` (serta `quota_expires_at IS NULL OR quota_expires_at > NOW()`).
  - Pemotongan kuota API dilakukan secara atomik (`UPDATE organizations SET api_quota_used = api_quota_used + 1 WHERE id = :org_id AND api_quota_used < api_quota_total RETURNING api_quota_total - api_quota_used`).
- **Isolasi Objek (*Object-Level Authorization* / Anti-IDOR)**:
  - Query `GET /v1/analyses/{id}` wajib menyertakan klausa kepemilikan: `WHERE id = :id AND user_id = :uid` (untuk Web) atau `WHERE id = :id AND org_id = :org_id` (untuk API). Jika tidak cocok, kembalikan `404` agar tidak membocorkan keberadaan ID milik pengguna lain.
  - Seluruh endpoint `/admin/*` memverifikasi `current_user.role == 'admin'` di dependency FastAPI.

### 6.3 Validasi Unggahan Bukti Pembayaran (Supabase Storage)

- Bucket Supabase Storage `payment-proofs` bersifat **privat** (`public = false`).
- Backend memvalidasi file unggahan di `/orders/{id}/confirm-payment`:
  1. Ukuran maksimum **2 MB** (dibaca secara *chunked* sebelum penulisan).
  2. Verifikasi **magic bytes** header file (`FF D8 FF` untuk JPEG, `89 50 4E 47` untuk PNG, `52 49 46 46 ... 57 45 42 50` untuk WebP) — tidak hanya percaya ekstensi atau `Content-Type`.
  3. Nama file diacak (`payment-proofs/{order_id}/{uuid}.{ext}`) untuk mencegah *path traversal*.
  4. Admin melihat bukti melalui **Signed URL berdurasi 5 menit** yang dibuat backend menggunakan `SUPABASE_SERVICE_ROLE_KEY`.

### 6.4 Anti-SSRF & DNS Pinning (Pencegahan *DNS Rebinding*)

Serangan *DNS rebinding* dapat lolos bila resolusi DNS dilakukan dua kali (sekali saat validasi, sekali lagi saat `httpx` membuka koneksi). Karena itu, `scraper/fetcher.py` menerapkan **DNS pinning**:

```python
# Konsep implementasi aman anti-SSRF pada setiap hop redirect (maks 5 hop)
import ipaddress, socket
from urllib.parse import urlsplit, urljoin
import httpx

MAX_REDIRECTS = 5
MAX_BYTES = 5 * 1024 * 1024  # 5 MB

def resolve_and_validate_public_ip(host: str) -> str:
    try:
        infos = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise AppProblemException("DNS_FAILED", status=422) from exc

    valid_ips: list[str] = []
    for info in infos:
        ip_str = info[4][0]
        ip = ipaddress.ip_address(ip_str)
        if (
            not ip.is_global
            or ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_multicast
            or ip.is_reserved
            or ip.is_unspecified
        ):
            raise AppProblemException("PRIVATE_ADDRESS", status=422)
        valid_ips.append(ip_str)
    if not valid_ips:
        raise AppProblemException("DNS_FAILED", status=422)
    return valid_ips[0]
```

**Aturan Fetcher:**
1. Gunakan `httpx.Client(follow_redirects=False, timeout=httpx.Timeout(connect=5.0, read=10.0, write=5.0, pool=5.0))`.
2. Pada setiap hop (0 s.d. `MAX_REDIRECTS`): normalisasi URL (L1–L4) → panggil `resolve_and_validate_public_ip(host)` → gunakan custom transport / `sni_hostname` + header `Host` ke IP tervalidasi (atau validasi socket peer IP sebelum membaca body).
3. Batasi ukuran respons secara *streaming* (`iter_bytes()`): hentikan paksa dan tutup koneksi segera jika akumulasi byte `> 5 MB`.
4. Validasi `Content-Type` diawali `text/html` atau `application/xhtml+xml`; selain itu kembalikan `NOT_HTML` (`422`).
5. Jika status `403`, `429`, atau halaman berisi tanda proteksi anti-bot (mis. `cf-chl-bypass`, `g-recaptcha`, `hcaptcha`), **dilarang mencoba mengakali** — langsung kembalikan `SOURCE_BLOCKED` (`502`).

---

## 7. Mesin Validasi URL 8 Lapis, Scraping & Caching

### 7.1 Pipeline 8 Lapis Validasi

| Lapis | Modul | Spesifikasi Eksak | Error Code |
|---|---|---|---|
| **L1** | `validator.py` | Trim whitespace, panjang ≤ 2.048 char, tambahkan `https://` jika skema belum ditulis, parse via `urllib.parse.urlsplit` | `INVALID_URL_FORMAT` |
| **L2** | `validator.py` | Skema ∈ `{"http", "https"}`, port ∈ `{None, 80, 443}`, tolak `username`/`password` di URL | `UNSUPPORTED_SCHEME` / `INVALID_URL_FORMAT` |
| **L3** | `validator.py` | Host dikonversi via IDNA + lowercase, hapus parameter pelacak (`utm_*`, `fbclid`, `gclid`, `_ga`, `ref`, `s`, `m`), hapus `#fragment` | – (normalisasi) |
| **L4** | `validator.py` | Cocokkan host & subdomain terhadap `BLOCKED_DOMAINS` (medsos, video, marketplace) | `BLOCKED_DOMAIN` |
| **L5** | `validator.py` + `fetcher.py` | Resolusi DNS + blokir IP non-global pada request awal dan **tiap redirect (≤ 5 hop)** | `PRIVATE_ADDRESS` / `DNS_FAILED` |
| **L6** | `fetcher.py` | Status 2xx (404/410 → `SOURCE_NOT_FOUND`, 403/anti-bot → `SOURCE_BLOCKED`, 5xx/conn err → `SOURCE_UNREACHABLE`, timeout → `SOURCE_TIMEOUT`), `Content-Type` HTML, body ≤ 5 MB | `SOURCE_*` / `NOT_HTML` |
| **L7** | `extractor.py` | Ekstraksi metadata + `trafilatura.bare_extraction(..., include_comments=False, include_tables=False, favor_precision=True)`; hitung skor deteksi artikel (`JSON-LD NewsArticle +3`, `og:type=article +2`, `published_time +2`, `>=150 kata +2`, `>=5 kalimat +1`, `slug/ID path +1`, `link_density>0.5 -3`, path `/video/|/foto/|/galeri/|/tag/|/indeks/|/live/ -3`). Skor `<= 2` → tolak | `NOT_AN_ARTICLE` |
| **L8** | `extractor.py` + `language.py` | Deteksi paywall (`isAccessibleForFree: false` pada JSON-LD atau pola paywall umum) → `PAYWALLED`; deteksi halaman kosong/JS shell (`<noscript>` dominan + teks < 50 kata) → `JS_REQUIRED`; batas panjang **100–10.000 kata** → `CONTENT_TOO_SHORT`; deteksi Bahasa Indonesia via `lingua-py` → `NOT_INDONESIAN` | `PAYWALLED` / `JS_REQUIRED` / `CONTENT_TOO_SHORT` / `NOT_INDONESIAN` |

### 7.2 Konfigurasi Deteksi Bahasa (`lingua-py`)

Bahasa Indonesia dan Bahasa Melayu memiliki kemiripan leksikal tinggi sehingga detektor multi-bahasa penuh sering mengklasifikasikan kalimat berita formal Indonesia sebagai Melayu. Konfigurasi resmi di `scraper/language.py`:

```python
from lingua import Language, LanguageDetectorBuilder

# Muat sekali saat startup aplikasi (singleton)
# Bahasa Melayu sengaja dikecualikan agar berita formal Indonesia tidak salah terdeteksi sebagai Melayu
detector = (
    LanguageDetectorBuilder.from_languages(
        Language.INDONESIAN,
        Language.ENGLISH,
        Language.CHINESE,
        Language.JAPANESE,
        Language.ARABIC,
        Language.SPANISH,
        Language.FRENCH,
        Language.GERMAN,
    )
    .with_minimum_relative_distance(0.15)
    .build()
)

def is_indonesian(text: str) -> bool:
    sample = text[:2000]  # Cukup 2.000 karakter pertama untuk kecepatan O(1)
    confidences = detector.compute_language_confidence_values(sample)
    if not confidences:
        return False
    top = confidences[0]
    return top.language == Language.INDONESIAN and top.value >= 0.50
```

### 7.3 Kebijakan Canonical URL & Cache TTL 24 Jam

1. Setelah HTML diambil, periksa `<link rel="canonical">`. Jika valid dan berada pada domain/portal yang sama, jadikan sebagai `canonical_url` (setelah normalisasi L3).
2. Hitung `url_hash = SHA256(canonical_url)`.
3. **Cache Hit Akun/Org Sama (≤ 24 jam)**: Cek tabel `analyses` milik `user_id`/`org_id` yang sama dengan `url_hash` sama dan `created_at > NOW() - INTERVAL '24 hours'` dan `model_version == current_model_version`. Jika ada, langsung kembalikan dengan `"cached": true` (**0 kredit dipotong**).
4. **Cache Hit Lintas Pengguna (≤ 24 jam)**: Cek tabel `analysis_cache` (`url_hash`, `expires_at > NOW()`, `model_version`). Jika ada, **tetap potong 1 kredit** (sesuai kebijakan PRD §4.4 v2), salin `result_snapshot` ke baris baru `analyses` milik pengguna tersebut agar masuk ke Riwayat Analisis pribadinya, tanpa perlu scraping ulang ke portal berita.
5. **Retensi Ketat**: Teks penuh hasil scraping **tidak pernah** disimpan permanen ke tabel `analyses`. Entri `analysis_cache` kedaluwarsa otomatis setelah **24 jam** dan dibersihkan oleh cron harian.

---

## 8. Rekayasa Pipeline NLP 3 Jalur & Model Linear SVM

### 8.1 Pemisahan Tiga Jalur Teks & Segmentasi Kalimat Indonesia

1. **Pembersihan Boilerplate**: Regex penghapus baris/pola khas portal berita Indonesia sebelum segmentasi (`Baca juga:.*`, `Simak video.*`, `ADVERTISEMENT`, `SCROLL TO CONTINUE WITH CONTENT`, `Halaman \d+`, `\(Foto:.*?\)`, `Editor:.*`, `Pewarta:.*`).
2. **Segmentasi Kalimat (`nlp/segmenter.py`)**: Rule-based splitter yang **melindungi titik** pada:
   - Singkatan gelar/umum Indonesia: `dr.`, `Dr.`, `Prof.`, `Ir.`, `H.`, `Hj.`, `KH.`, `St.`, `No.`, `Jl.`, `Rp.`, `PT.`, `CV.`, `Tbk.`, `dkk.`, `dll.`, `dsb.`, `yth.`, `a.n.`, `u.b.`, `s.d.`, `tgl.`, `hal.`.
   - Format angka ribuan/desimal Indonesia: `1.500`, `Rp2,5`, `3.2%`.
   - Judul artikel selalu ditempatkan pada **indeks `0`** (`is_title = True`), diikuti kalimat paragraf pertama (`lead`, indeks `1..3`) dan kalimat isi (`body`).
3. **Jalur 1 (`preprocess_for_svm`)**:
   - *Case folding* → hapus URL/mention/angka murni/tanda baca → normalisasi kata tidak baku via hash map (*Colloquial Indonesian Lexicon*, $O(n)$) → hapus stopword Tala/Sastrawi (`set` lookup $O(1)$) **dengan pengecualian wajib kata negasi** (`{"tidak", "bukan", "belum", "jangan", "tanpa", "tak", "kurang", "tiada"}`) → opsi *negation tagging* (diuji di Eksperimen E3) → stemming Sastrawi dibungkus `@lru_cache(maxsize=50_000)`.
4. **Jalur 2 (`preprocess_for_viz`)**:
   - *Case folding* → hapus URL/tanda baca/angka → hapus stopword umum (pertahankan negasi) + **stopword domain berita** (`kata`, `ujar`, `ujarnya`, `jelasnya`, `menurut`, `tuturnya`, `ungkapnya`, `detikcom`, `kompas`, `tribunnews`, `cnn`, `antara`, `jakarta`, `baca`, `juga`, `halaman`, `iklan`) → hitung stem via Sastrawi *cached* untuk mengelompokkan variasi morfologi (`mengeluh`, `keluhan`, `dikeluhkan` → grup stem `keluh`), tetapi **tampilkan bentuk kata asli (*surface form*) yang frekuensinya paling tinggi pada artikel tersebut**.
5. **Jalur 3 (Dataset Mentah untuk Upgrade 3)**:
   - Selama pembuatan dataset (offline di `ml/`), setiap kalimat disimpan **utuh tanpa stemming/stopword removal** agar langsung siap untuk *fine-tuning* IndoBERT.

### 8.2 Antarmuka Modular `SentimentPredictor`

```python
# backend/app/ml/predictor.py
from abc import ABC, abstractmethod
from dataclasses import dataclass

@dataclass(frozen=True)
class TermContribution:
    term: str
    contribution: float

@dataclass(frozen=True)
class SentencePrediction:
    index: int
    is_title: bool
    label: str                          # "positive" | "neutral" | "negative"
    probabilities: dict[str, float]     # {"negative": ..., "neutral": ..., "positive": ...}
    confidence: float                   # max(probabilities.values())
    score: float                        # p(pos) - p(neg) in [-1, 1]
    margins: dict[str, float]           # decision_function per class (untuk K6)
    top_terms: list[TermContribution]   # kontribusi kata pemicu kalimat (untuk K5)

@dataclass(frozen=True)
class ArticleExplainability:
    method: str                         # "linear_svm_coef"
    top_positive_features: list[TermContribution]
    top_negative_features: list[TermContribution]

class SentimentPredictor(ABC):
    @property
    @abstractmethod
    def model_version(self) -> str: ...

    @property
    @abstractmethod
    def model_backend(self) -> str: ...

    @abstractmethod
    def predict_sentences(
        self, sentences: list[str], *, has_title: bool = True
    ) -> tuple[list[SentencePrediction], ArticleExplainability]: ...
```

### 8.3 Spesifikasi Rumus Eksak K1, K5, K6 & K7

#### A. Agregasi Artikel Net Tone AG-3 + Guard + Kalibrasi (`analysis/aggregator.py`)

Untuk kalimat $i = 0, \dots, s-1$ dengan probabilitas terkalibrasi $(p_i(\text{neg}), p_i(\text{neu}), p_i(\text{pos}))$:

1. **Skor & Bobot**:
   - $s_i = p_i(\text{pos}) - p_i(\text{neg}) \in [-1, 1]$
   - $o_i = 1 - p_i(\text{neu}) \in [0, 1]$
   - Bobot posisi: $w_0 = w_{\text{judul}}$ (awal `2.0`), $w_{1..\min(3, s-1)} = w_{\text{lead}}$ (awal `1.5`), sisanya $w_i = w_{\text{body}}$ (`1.0`).
   - Bobot gabungan: $v_i = w_i \cdot o_i$; $V = \sum_{i=0}^{s-1} v_i$; $W = \sum_{i=0}^{s-1} w_i$.
2. **Guard Anti Pembagian Nol**:
   - Jika $W \le 10^{-9}$ atau $V \le 10^{-9}$: tetapkan $S = 0.0$, $I = 0.0$, `label = "neutral"`, `mixed = False`.
   - Selain itu:
     $$S = \frac{\sum_{i=0}^{s-1} v_i \cdot s_i}{V}, \qquad I = \frac{V}{W}$$
3. **Aturan Label & Lencana**:
   - Jika $I < \iota$ (awal `0.15`) → `"neutral"`; else jika $S \ge \tau$ (awal `0.20`) → `"positive"`; else jika $S \le -\tau$ → `"negative"`; else → `"neutral"`.
   - **Campuran (`mixed`)**: $W_{\text{pos}} = \sum_{i:\text{label}_i=\text{pos}} v_i$, $W_{\text{neg}} = \sum_{i:\text{label}_i=\text{neg}} v_i$. `mixed = (V > 0) and (W_pos / V >= 0.30) and (W_neg / V >= 0.30)`.
   - **Keyakinan Rendah (`low_confidence`)**: aktif jika (`label != "neutral"` dan $\lvert |S| - \tau \rvert < 0.05$) **atau** rata-rata $\max_c p_i(c) < 0.60$.
4. **Probabilitas & Skor Keyakinan Artikel**:
   - `probabilities`: rata-rata tertimbang posisi dari probabilitas terkalibrasi kalimat, $\bar{P}(c) = \frac{\sum w_i p_i(c)}{W}$ (terjamin berjumlah `1.0`).
   - `confidence`: jika kalibrator isotonik tingkat artikel (dilatih pada set dev 100 artikel dari fitur `[abs(S), I]`) tersedia di bundel `.joblib`, gunakan output kalibrator tersebut (`[0.50, 0.99]`); jika belum terkalibrasi, gunakan fallback deterministik:
     - Untuk kelas `positive`/`negative`: $\text{clamp}(0.50 + 0.50 \cdot |S| \cdot \min(1.0, I / 0.50),\ 0.50,\ 0.99)$.
     - Untuk kelas `neutral`: $\text{clamp}(\bar{P}(\text{neu}),\ 0.50,\ 0.99)$.

#### B. Explainability Koefisien Linear SVM (K5) & Kalimat Mewakili (K6)

- Saat training selesai, rata-ratakan matriks bobot `LinearSVC` dari seluruh fold `CalibratedClassifierCV`:
  $$W = \frac{1}{K} \sum_{k=1}^{K} W^{(k)}$$
  Simpan irisan `W_word` (hanya kolom milik `word_tfidf`) dan `word_vocab` di `model.joblib`.
- Saat inferensi:
  - Untuk setiap kalimat $i$ dengan vektor sparse `x_word_i`, kontribusi fitur $j$ terhadap kelas prediksi $c$: $\text{contrib}(j, c) = x_{i,j} \cdot W_{\text{word}}[c, j]$. Ambil top 3 fitur bernilai positif sebagai `sentences[i].top_terms`.
  - Di tingkat artikel, agregasikan jumlah kontribusi tiap fitur pada seluruh kalimat artikel; ambil top 10 fitur pendorong kelas `positive` dan top 10 pendorong kelas `negative` (`explainability.top_*_features`).
- **K6 (`representative_sentences`)**: Hitung rata-rata `decision_function(X)` dari seluruh fold estimator. Ambil maks. 3 kalimat berlabel `positive` dengan margin kelas positif tertinggi, dan maks. 3 kalimat berlabel `negative` dengan margin kelas negatif tertinggi. Potong `text_snippet` ≤ 240 karakter pada batas kata.

#### C. Visualisasi Leksikal Per Kelas (K7)

- Pisahkan kalimat berdasarkan label prediksi SVM: grup `positive` dan grup `negative`.
- Terapkan **ambang wajib `MIN_SENTENCES_THRESHOLD = 3`**:
  - Jika `len(group_sentences) < 3`: set `sufficient_sentences[cls] = False`, kembalikan list kosong pada `top_words`, `ngrams`, dan `wordcloud` untuk kelas tersebut.
  - Jika `>= 3`: jalankan Jalur 2 (`preprocess_for_viz`), hitung frekuensi unigram (dikelompokkan per stem, ditampilkan bentuk asli tersering), bigram, dan trigram memakai `collections.Counter`, lalu ambil Top 15 memakai `heapq.nlargest(15, counter.items(), key=lambda kv: kv[1])` ($O(V \log k)$).

### 8.4 Kontrak Artefak Model (`.joblib` & `metadata.json`) & Hybrid Loader

Isi bundel `backend/artifacts/svm/model.joblib`:
```python
{
    "schema_format": "kabarindong-svm-bundle-v1",
    "model_version": "svm-linear-tfidf-v1.0",
    "classes": ["negative", "neutral", "positive"],
    "pipeline": fitted_sklearn_pipeline,          # FeatureUnion(word+char) + CalibratedClassifierCV(LinearSVC)
    "word_vectorizer_name": "word_tfidf",
    "word_coef_matrix": mean_word_coef_ndarray,   # shape (3, n_word_features), float32
    "word_feature_names": word_vocab_list,
    "aggregation_params": {
        "w_title": 2.0,
        "w_lead": 1.5,
        "w_body": 1.0,
        "tau": 0.20,
        "iota": 0.15,
        "low_conf_margin": 0.05,
        "low_conf_max_prob": 0.60,
    },
    "article_confidence_calibrator": fitted_isotonic_or_none,
}
```

`metadata.json` menyimpan `model_version`, `sha256` dari `model.joblib`, `trained_at`, `dataset_version`, `metrics_news_test` (`f1_macro`, `ci_95`, `ece`, `brier`), dan `hyperparameters`. Saat `lifespan` startup FastAPI:
- Jika `MODEL_SOURCE == "local"`: muat dari `MODEL_LOCAL_DIR` dan **verifikasi SHA-256** terhadap `metadata.json` (gagal *fail-fast* jika korup).
- Jika `MODEL_SOURCE == "hf_hub"`: unduh `model.joblib` & `metadata.json` via `huggingface_hub.hf_hub_download` ke `/tmp/models`, lalu verifikasi SHA-256.

---

## 9. Rekayasa Billing QRIS Manual, Kredit Atomik & Maintenance Jobs

### 9.1 Mekanisme Kredit Atomik (`Reserve → Commit / Release`)

```sql
-- Langkah 0 (Lazy Sweeper khusus user ini sebelum reserve):
WITH expired AS (
    UPDATE public.credit_reservations
    SET status = 'RELEASED', resolved_at = NOW()
    WHERE user_id = :uid AND status = 'RESERVED' AND expires_at < NOW()
    RETURNING id
)
UPDATE public.users
SET credit_balance = credit_balance + (SELECT COUNT(*) FROM expired),
    credit_reserved = GREATEST(0, credit_reserved - (SELECT COUNT(*) FROM expired)),
    updated_at = NOW()
WHERE id = :uid AND EXISTS (SELECT 1 FROM expired);

-- Langkah 1 (Atomic Reserve — kebal race condition):
UPDATE public.users
SET credit_balance = credit_balance - 1,
    credit_reserved = credit_reserved + 1,
    updated_at = NOW()
WHERE id = :uid AND credit_balance >= 1
RETURNING credit_balance;
-- Dilanjutkan INSERT INTO public.credit_reservations (user_id, expires_at) VALUES (:uid, NOW() + INTERVAL '5 minutes') RETURNING id;
```

- **Saat Analisis Sukses (`COMMIT`)**: dalam 1 transaksi DB, cek `credit_reservations.status = 'RESERVED' FOR UPDATE` → ubah ke `'COMMITTED'`, kurangi `users.credit_reserved - 1`, dan `INSERT INTO credit_transactions (user_id, amount=-1, reason='ANALYSIS_USAGE', reference_id=analysis_id)`.
- **Saat Analisis Gagal (`RELEASE`)**: dalam 1 transaksi DB, cek `credit_reservations.status = 'RESERVED' FOR UPDATE` → ubah ke `'RELEASED'`, kembalikan `users.credit_balance + 1` dan `users.credit_reserved - 1` (idempoten).

### 9.2 Adapter `PaymentProvider` & Alur `ManualQrisProvider`

```python
# backend/app/billing/provider.py
from abc import ABC, abstractmethod
from dataclasses import dataclass
from uuid import UUID

@dataclass(frozen=True)
class PaymentInstructions:
    order_code: str
    merchant_name: str
    base_amount: int
    unique_code: int
    payable_amount: int
    qris_image_url: str
    whatsapp_confirm_url: str
    operational_hours: str
    expires_at_iso: str

class PaymentProvider(ABC):
    @abstractmethod
    def create_order(self, db, *, user_id: UUID, plan_id: UUID, org_id: UUID | None = None): ...

    @abstractmethod
    def get_payment_instructions(self, order, *, user_email: str, plan_name: str) -> PaymentInstructions: ...

    @abstractmethod
    def confirm(self, db, *, order_id: UUID, actor_id: UUID, note: str | None = None): ...
```

**Alokasi Kode Unik Anti-Bentrok (`ManualQrisProvider.create_order`)**:
1. Jalankan *lazy expiration* terlebih dahulu: `UPDATE orders SET status = 'KEDALUWARSA' WHERE status = 'MENUNGGU_PEMBAYARAN' AND expires_at < NOW()`.
2. Ambil `price_idr` langsung dari `plans` di server.
3. Pilih secara acak kode unik `1..99` yang menghasilkan `payable_amount = price_idr - unique_code` yang belum dipakai pesanan aktif lain (dilindungi oleh **partial unique index `uq_orders_active_payable_amount`** — bila terjadi *IntegrityError* akibat konkurensi, retry otomatis maks. 5 kali dengan kode unik lain).
4. Format nomor pesanan: `ORD-YYYYMMDD-XXXX` (4 karakter alfanumerik kriptografis acak uppercase).
5. Bangun tautan WhatsApp resmi: `https://wa.me/{ADMIN_WHATSAPP_NUMBER}?text={quote(pesan)}` berisi `order_code`, `payable_amount`, nama paket, dan email akun.
6. **Tidak ada pemberian kredit bonus sementara** saat pengguna menekan *"Saya Sudah Bayar"*.

**Persetujuan Admin Atomik & Idempoten (`confirm`)**:
```sql
-- Dieksekusi dalam 1 transaksi DB tunggal:
SELECT id, user_id, org_id, plan_id, status
FROM public.orders
WHERE id = :order_id
FOR UPDATE;
-- Validasi di kode: wajib status == 'MENUNGGU_VERIFIKASI' (selain itu kembalikan 409 CONFLICT, mencegah double-credit)
-- 1) UPDATE orders SET status = 'DISETUJUI', reviewed_at = NOW() WHERE id = :order_id;
-- 2) Jika channel == 'web': UPDATE users SET credit_balance = credit_balance + :credits WHERE id = :user_id;
--    INSERT INTO credit_transactions (user_id, amount, reason, reference_id, note) VALUES (...);
--    Jika channel == 'api': UPDATE organizations SET api_quota_total = api_quota_total + :quota, quota_expires_at = ... WHERE id = :org_id;
-- 3) INSERT INTO audit_logs (actor_id, action, target_type, target_id, note) VALUES (:admin_id, 'ORDER_APPROVED', 'order', :order_id, :note);
```

### 9.3 Strategi Cleanup & Maintenance Jobs (Tanpa Redis/Celery)

1. **Lazy Expiration (Real-Time)**: Setiap aksi sensitif (buat pesanan, konfirmasi bayar, tahan kredit, baca cache) otomatis memfilter/menyapu baris kedaluwarsa yang relevan sehingga konsistensi bisnis tidak pernah bergantung pada cron.
2. **Endpoint Maintenance Internal (`POST /internal/maintenance/cleanup`)**:
   - Diproteksi header `X-Internal-Cron-Secret` (`hmac.compare_digest`).
   - Menjalankan 4 tugas pembersihan atomik dalam < 1 detik:
     1. Lepas semua `credit_reservations` dengan `status = 'RESERVED' AND expires_at < NOW()` dan kembalikan ke `users.credit_balance`.
     2. Tandai semua `orders` dengan `status = 'MENUNGGU_PEMBAYARAN' AND expires_at < NOW()` menjadi `'KEDALUWARSA'`.
     3. Hapus baris `analysis_cache` dengan `expires_at < NOW()`.
     4. Hapus baris `rate_limit_buckets` dengan `window_start < NOW() - INTERVAL '1 hour'`.
   - Dipicu setiap hari oleh **GitHub Actions Cron** (02:00 WIB) — secara bersamaan menjaga database Supabase tetap aktif dan menghindari *auto-pause* 7 hari.

---

## 10. Arsitektur Frontend Next.js (Static Export — Cloudflare Pages)

### 10.1 Konfigurasi Next.js Static Export (`frontend/next.config.mjs`)

```javascript
/** @type {import('next').NextConfig} */
const nextConfig = {
  output: "export",
  trailingSlash: true,
  images: {
    unoptimized: true,
  },
};

export default nextConfig;
```

**Penanganan Rute Dinamis pada Static Export**:
Karena `output: "export"` tidak dapat membangkitkan rute `[id]` untuk ID analisis/pesanan yang baru dibuat saat runtime, halaman detail memakai **halaman statis + query string** (didukung `_redirects` opsional):
- Detail hasil analisis: `/analyses/detail/?id=anl_01J...`
- Detail checkout QRIS: `/orders/detail/?id=<uuid>`
- Callback OAuth Supabase: `/auth/callback/` (PKCE code exchange di browser).

### 10.2 Daftar Komponen Utama & Pustaka Visualisasi

| Modul UI | Pustaka / Implementasi | Persyaratan Teknis & Aksesibilitas |
|---|---|---|
| **Auth & Session** | `@supabase/supabase-js` | `persistSession: true`, auto-refresh token, injeksi `Authorization: Bearer` di `lib/apiClient.ts` |
| **Cold Start Warm-Up** | `hooks/useHealthWarmup.ts` | Ping `GET /v1/health` saat app mount (timeout 60 dtk); tampilkan banner informatif jika > 2,5 dtk |
| **K1 (Kartu Sentimen Utama)** | Komponen custom Tailwind | Warna + ikon + teks eksplisit (`[+] Positif`, `[-] Negatif`, `[=] Netral`), skor keyakinan %, Net Tone, Intensitas, lencana *Campuran* & *Keyakinan Rendah* + tooltip penjelasan |
| **K2 (Distribusi Kalimat)** | `recharts` (`PieChart` Donut) | Kontras warna WCAG 2.1 AA (`#15803d`, `#64748b`, `#b91c1c`) + legenda persentase & jumlah absolut |
| **K3 (Alur Sentimen)** | `recharts` (`LineChart` + `ReferenceLine y={0}`) | Tooltip interaktif menampilkan indeks kalimat, label, skor, dan `text_snippet` |
| **K5 (Explainability)** | `recharts` (`BarChart` horizontal) | Dua sisi Positif vs Negatif + sorotan kata pemicu di daftar kalimat K4 |
| **K6 (Top Kalimat)** | Kartu kutipan Tailwind | Maks. 3 kalimat per sisi; *empty state* jelas bila kelas kosong |
| **K7 (Wordcloud & N-Gram)** | `wordcloud2.js` (via canvas ref) + `recharts` | Tab `Top 15 Kata | Bigram | Trigram`; cek `sufficient_sentences[cls]` (`>= 3`) sebelum render |
| **K4 (Highlight Privat) & K8** | Daftar terfilter + bar statistik | Filter `Semua | Positif | Netral | Negatif`, badge warna + ikon, tautan `rel="noopener noreferrer"` ke portal sumber |
| **Riwayat Analisis (`/history`)** | Tabel responsif + paginasi | Panggil `GET /v1/analyses`, filter label & pencarian judul/portal, link ke `/analyses/detail/?id=...` (0 kredit) |
| **Error & Fallback CTA** | `ErrorBannerWithFallback.tsx` | Membaca payload RFC 7807 (`code`, `detail`, `credit_charged`), tampilkan badge `"Kredit tidak dipotong"` + tombol pindah tab Input Teks Manual |

---

## 11. Deployment, Dockerfile HF Spaces, CI/CD & Observabilitas

### 11.1 Dockerfile Backend (Hugging Face Spaces — Port `7860`, Non-Root)

```dockerfile
# backend/Dockerfile
FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    MODEL_SOURCE=local \
    MODEL_LOCAL_DIR=/app/artifacts/svm

# Hugging Face Spaces menjalankan container dengan UID 1000
RUN useradd -m -u 1000 appuser
WORKDIR /app

# Dependensi sistem minimal untuk lxml / trafilatura / psycopg
RUN apt-get update && apt-get install -y --no-install-recommends \
    libxml2 libxslt1.1 ca-certificates curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt
RUN pip install --upgrade pip && pip install -r /app/requirements.txt

COPY --chown=appuser:appuser app /app/app
COPY --chown=appuser:appuser artifacts /app/artifacts
COPY --chown=appuser:appuser alembic /app/alembic
COPY --chown=appuser:appuser alembic.ini /app/alembic.ini

USER appuser
EXPOSE 7860

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD curl -f http://localhost:7860/v1/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860", "--workers", "2"]
```

### 11.2 Spesifikasi Build Cloudflare Pages (Frontend)

- **Root directory**: `frontend`
- **Build command**: `pnpm install --frozen-lockfile && pnpm run build`
- **Build output directory**: `out`
- **Node.js version**: `20` (via `NODE_VERSION=20`)
- **Environment variables**: `NEXT_PUBLIC_API_BASE_URL`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`.

### 11.3 GitHub Actions CI & Daily Maintenance Cron

**A. Pipeline CI (`.github/workflows/ci.yml`)**:
```yaml
name: CI — Kabarindong

on:
  push:
    branches: [main]
  pull_request:

jobs:
  backend-test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_USER: postgres
          POSTGRES_PASSWORD: testpassword
          POSTGRES_DB: kabarindong_test
        ports: ["5432:5432"]
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
      - name: Install backend deps
        working-directory: backend
        run: uv sync --dev
      - name: Lint with ruff
        working-directory: backend
        run: uv run ruff check app tests
      - name: Run pytest with coverage >= 75%
        working-directory: backend
        env:
          APP_ENV: test
          DATABASE_URL: postgresql+psycopg://postgres:testpassword@localhost:5432/kabarindong_test
        run: uv run pytest --cov=app --cov-fail-under=75

  frontend-build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: pnpm/action-setup@v4
        with:
          version: 9
      - uses: actions/setup-node@v4
        with:
          node-version: 20
          cache: pnpm
          cache-dependency-path: frontend/pnpm-lock.yaml
      - name: Install, lint & static export build
        working-directory: frontend
        env:
          NEXT_PUBLIC_API_BASE_URL: https://example.hf.space
          NEXT_PUBLIC_SUPABASE_URL: https://example.supabase.co
          NEXT_PUBLIC_SUPABASE_ANON_KEY: dummy-key-for-build
        run: |
          pnpm install --frozen-lockfile
          pnpm run lint
          pnpm run build

  contract-test-newman:
    runs-on: ubuntu-latest
    needs: [backend-test]
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_USER: postgres
          POSTGRES_PASSWORD: testpassword
          POSTGRES_DB: kabarindong_test
        ports: ["5432:5432"]
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
      - uses: actions/setup-node@v4
        with:
          node-version: 20
      - name: Boot ephemeral FastAPI server & run Newman
        env:
          APP_ENV: test
          DATABASE_URL: postgresql+psycopg://postgres:testpassword@localhost:5432/kabarindong_test
        run: |
          cd backend
          uv sync
          uv run alembic upgrade head
          uv run uvicorn app.main:app --host 127.0.0.1 --port 7860 &
          SERVER_PID=$!
          for i in $(seq 1 30); do
            curl -sf http://127.0.0.1:7860/v1/health && break
            sleep 1
          done
          cd ..
          npx newman run docs/postman/kabarindong.postman_collection.json --env-var baseUrl=http://127.0.0.1:7860
          kill $SERVER_PID || true
```

**B. Daily Maintenance Cron (`.github/workflows/maintenance-cron.yml`)**:
```yaml
name: Daily Maintenance Cleanup

on:
  schedule:
    - cron: "0 19 * * *"  # Setiap hari 02:00 WIB (19:00 UTC)
  workflow_dispatch:

jobs:
  cleanup:
    runs-on: ubuntu-latest
    steps:
      - name: Trigger backend cleanup & keep Supabase active
        run: |
          curl --fail --silent --show-error --max-time 90 \
            -X POST "${{ secrets.BACKEND_BASE_URL }}/internal/maintenance/cleanup" \
            -H "X-Internal-Cron-Secret: ${{ secrets.INTERNAL_CRON_SECRET }}"
```

### 11.4 Observabilitas, Logging & Kontingensi Plan B

- **Structured JSON Logging**: Setiap request mencetak 1 baris JSON ke `stdout` (tertangkap otomatis di log Hugging Face Spaces) berisi: `timestamp`, `level`, `request_id`, `method`, `path`, `status_code`, `latency_ms`, `error_code`, `model_version`, `principal_type` (`web`/`api`/`anon`). **Dilarang** mencatat token JWT, raw API key, password, atau teks berita penuh di log.
- **Health Endpoint (`GET /v1/health`)**: Menjalankan `SELECT 1` ke Postgres dan memeriksa objek `predictor` telah ter-load di memori; mengembalikan `200 OK` jika sehat atau `503 Service Unavailable` jika DB/model gagal.
- **Plan B Failover (Jika HF Spaces Gratis Membatasi Docker SDK saat *Smoke-Test* Hari ke-1)**:
  1. **Opsi B1 (Rp0)**: Deploy `backend/Dockerfile` yang sama ke **Render** atau **Koyeb** free tier (512 MB RAM) dengan `--workers 1` (konsumsi RAM SVM < 200 MB).
  2. **Opsi B2 (Rp0 Mahasiswa)**: Deploy di VM **Azure for Students** (kredit USD 100 tanpa kartu kredit) + Caddy reverse proxy HTTPS (menghilangkan *cold start* sepenuhnya).

---

## 12. Strategi Pengujian Teknis, Keamanan, ML & Benchmark Kompleksitas

### 12.1 Piramida Pengujian Otomatis (`pytest` + Newman)

| Level | Lokasi Test | Target & Test Case Kunci |
|---|---|---|
| **Unit Test** | `backend/tests/unit/` | Segmentasi kalimat Indonesia (`dr.`, `Rp2,5`, `1.500`), negasi dipertahankan (`tidak baik` → bigram `tidak baik`), stopword domain berita terhapus, pengelompokan stem → *surface form*, ambang K7 (`< 3` vs `>= 3` kalimat), rumus Net Tone AG-3 + guard `sum(v_i) = 0` + lencana `mixed` & `low_confidence`, normalisasi URL L1–L4, generator kode unik QRIS |
| **Integration Test** | `backend/tests/integration/` | Trigger auto-provision 3 kredit gratis, alur penuh URL & teks manual dengan **server HTTP tiruan lokal** + `fixtures/html/`, cache 24 jam akun sama (0 kredit) vs akun berbeda (1 kredit), halaman Riwayat paginasi & filter, alur QRIS `MENUNGGU_PEMBAYARAN` → `MENUNGGU_VERIFIKASI` → `DISETUJUI`/`DITOLAK` + idempotensi klik ganda admin, Partner API *by approval* + cabut API key |
| **Concurrency Test** | `backend/tests/integration/test_concurrency.py` | 2 request `POST /v1/analyses` paralel pada akun dengan `credit_balance = 1` → tepat 1 sukses (`200`) dan 1 ditolak (`402`); 2 request admin `approve` paralel pada pesanan sama → kredit bertambah tepat 1 kali |
| **Security Test** | `backend/tests/security/` | **SSRF Matrix**: `127.0.0.1`, `localhost`, `10.0.0.1`, `192.168.1.1`, `169.254.169.254`, `::1`, `ftp://`, redirect dari URL publik ke `127.0.0.1`, redirect loop > 5 hop, respons > 5 MB; **IDOR**: User A mengakses `GET /v1/analyses/{id_user_B}` → `404`; non-admin mengakses `/admin/*` → `403`; unggahan file `.php`/spoofed MIME → ditolak |
| **API Contract Test** | `tests/contract/` | Newman menjalankan Postman Collection terhadap seluruh endpoint `/v1`, memverifikasi kesesuaian skema JSON, header `X-RateLimit-*`, status `401`/`402`/`422`/`429`, dan struktur RFC 7807 (target **100% pass**) |
| **ML Behavioral Test (CheckList)** | `backend/tests/ml/test_checklist.py` | **MFT**: kalimat berita jelas positif (prestasi/bantuan) & jelas negatif (bencana/korupsi) lulus ≥ 85%; **Invariance (INV)**: mengganti nama tokoh/kota (`Budi` → `Andi`, `Bandung` → `Surabaya`) tidak mengubah label prediksi; **Directional (DIR)**: menambahkan negasi/peristiwa buruk menurunkan skor polaritas $s_i$ |

### 12.2 Spesifikasi Harness Benchmark Kompleksitas (Mata Kuliah Analisis Algoritma)

Skrip reproduksibel di `ml/benchmarks/run_benchmarks.py` mengukur waktu eksekusi rata-rata (10 repetisi, *warmed up*) pada artikel sintetis/nyata berukuran **200, 500, 1.000, 2.000, dan 5.000 kata**:

| Komponen Diuji | Perbandingan Algoritma | Kompleksitas Teoritis | Metrik Dicatat |
|---|---|---|---|
| **Inferensi Klasifikasi** | `LinearSVC` vs `SVC(kernel="rbf")` vs `SVC(kernel="poly")` | $O(\text{nnz})$ vs $O(n_{\text{sv}} \cdot d)$ | Latensi (ms/artikel), puncak RAM (MB) |
| **Stemming Sastrawi** | Tanpa cache vs `@lru_cache(maxsize=50_000)` | $O(n \cdot C_{\text{stem}})$ vs $O(V \cdot C_{\text{stem}} + n)$ | Latensi (ms), rasio percepatan (*speedup*) |
| **Stopword & Normalisasi** | `list` linear scan vs `set` / `dict` hash lookup | $O(n \cdot m)$ vs $O(n)$ | Latensi (ms) |
| **Top-15 Kata & N-Gram** | `heapq.nlargest` vs `sorted()` penuh | $O(V \log k)$ vs $O(V \log V)$ | Latensi (ms) pada berbagai ukuran $V$ |
| **Agregasi Artikel** | AG-1 (*majority*) vs AG-2 vs **AG-3 (Net Tone)** vs AG-4 vs AG-5 | $O(s)$ vs $O(1)$ | Latensi (ms) & F1-macro set evaluasi artikel |
| **Cache & Rate Limit** | SHA-256 lookup & Postgres upsert bucket | $O(1)$ | Latensi p50/p95 (ms) |

---

## 13. Titik Ekstensi Modular (Kesiapan Upgrade 1–3 Tanpa Bongkar Ulang)

Tabel berikut memetakan secara persis bagaimana setiap fitur Upgrade pada [PRD-kabarindong.md §7.2](PRD-kabarindong.md#L432-L443) dipasang ke arsitektur Tahap 0 tanpa memodifikasi kontrak inti:

| Target Upgrade | Fitur | Titik Ekstensi di Kode Tahap 0 | Dampak ke Skema / Kontrak Lama |
|---|---|---|---|
| **Upgrade 1** *(Tetap SVM, Rp0)* | Judul vs Isi, TextRank, YAKE, Kategori Berita, Entitas+Aspek Klasik | Tambah modul baru di `app/analysis/` & aktifkan via `.env` (`ENABLE_*=true`), lalu sisipkan kunci root baru (`title_vs_body`, `summary`, `keywords`, `category`, `entities`) di `analyses.result` (JSONB) | **0 migrasi tabel**; respons `/v1` tetap 100% aditif |
| **Upgrade 1** | Parser khusus Tier A (Detik, Kompas, CNN, dll.) | Tambah direktori `app/scraper/parsers/` dengan registri per domain; `extractor.py` memanggil parser khusus sebelum fallback ke `trafilatura` | **0 perubahan** di API/DB |
| **Upgrade 1** | Proses Asinkron (`202 Accepted`) & Batch API + Webhook | Tabel `jobs` dan `organizations` sudah ada; pisahkan pemanggilan `analysis/pipeline.py` ke FastAPI `BackgroundTasks` atau worker | **0 perombakan** tabel `analyses`/`users` |
| **Upgrade 2** *(Otomatisasi & Skala)* | Pembayaran Otomatis **Midtrans** | Tambah `app/billing/midtrans.py` (`MidtransProvider` mengimplementasikan `PaymentProvider`) + router `POST /webhooks/midtrans` (SHA-512 + double-check API status) | Tabel `orders` (`provider`, `provider_reference`) & `credit_transactions` **tetap sama** |
| **Upgrade 2** | Migrasi Cache & Rate Limit ke Upstash Redis | Ganti implementasi `app/billing/rate_limit.py` dan cache lookup di `analyses.py` ke klien Redis | **0 perubahan** di endpoint & frontend |
| **Upgrade 3** *(Deep Learning)* | **IndoBERT-base / IndoBERT-lite (ONNX INT8)** + NER/Entitas/Aspek | Latih dari **dataset teks mentah** Tahap 0 → tambah `app/ml/indobert_predictor.py` (`IndoBertPredictor` mengimplementasikan `SentimentPredictor`) → set `MODEL_BACKEND=indobert` dan `MODEL_SOURCE=hf_hub`; `SvmSentimentPredictor` tetap aktif sebagai *fallback* & tier Basic/Sandbox | **0 perubahan** pada router FastAPI, aggregator, maupun frontend |

---

## 14. Checklist Kesiapan Engineering

Sebelum menandai implementasi Tahap 0 siap memasuki **Gerbang Upgrade Hari ke-14**, tim engineering memastikan seluruh poin teknis berikut telah terverifikasi:

- [ ] **Hari ke-1 *Smoke-Test***: Container `backend/Dockerfile` berhasil build dan hidup di Hugging Face Spaces (port `7860`, `/v1/health` mengembalikan `200 OK`) — atau Plan B aktif.
- [ ] **Koneksi Supabase**: `alembic upgrade head` sukses di Session Pooler (`5432`), runtime API berjalan stabil di Transaction Pooler (`6543`) dengan `prepare_threshold=None`, RLS deny-all aktif di seluruh 14 tabel, dan Trigger auto-provision 3 kredit gratis lulus uji.
- [ ] **Keamanan & Anti-SSRF**: 100% suite `backend/tests/security/` hijau (SSRF DNS-pinning, redirect hop, batas 5 MB, anti-IDOR, validasi magic-bytes bukti bayar, API key SHA-256).
- [ ] **Integritas Kredit & Billing**: Uji konkurensi paralel (`test_concurrency.py`) menghasilkan **0 *race condition*** pada penahanan kredit maupun approval QRIS admin; partial unique index `uq_orders_active_payable_amount` aktif.
- [ ] **Model & Pipeline NLP**: `model.joblib` lolos cek SHA-256, inferensi SVM < 100 ms/artikel, RAM < 250 MB, guard `sum(v_i) = 0` & ambang K7 `>= 3` kalimat teruji, serta dataset teks mentah tersimpan aman untuk Upgrade 3.
- [ ] **Frontend & CI/CD**: `pnpm run build` (`output: 'export'`) sukses di Cloudflare Pages, halaman Riwayat Analisis (`/history`) dan detail (`/analyses/detail/?id=...`) berjalan dengan 0 kredit, `pytest --cov-fail-under=75` + Newman contract test hijau di GitHub Actions, dan `maintenance-cron.yml` teruji via `workflow_dispatch`.

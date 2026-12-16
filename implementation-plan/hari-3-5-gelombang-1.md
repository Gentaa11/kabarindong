# Implementation Plan Detail — Hari 3–5 (Gelombang 1: `T10`–`T16`)

## Panduan Eksekusi 7 PR Berurutan — Proyek PjBL Kabarindong

| Atribut | Detail |
|---|---|
| **Fase** | **Hari 3–5 (Gelombang 1)** dari 21 Hari Total ([IMPLEMENTATION-PLAN-kabarindong.md](IMPLEMENTATION-PLAN-kabarindong.md)) |
| **Tujuan Akhir (Checkpoint 2)** | Seluruh modul inti Backend (NLP, AG-3/K7, Scraper 8 Lapis, Auth/Kredit, Test Suite + CI Postgres) & Frontend (`T10` Legal/Harga/Riwayat, `T15` Beranda Form & K1–K8) selesai dan lulus CI hijau; skrip anotasi `compute_kappa_and_split.py` siap untuk 6 anotator + adjudikator |
| **Dokumen Acuan** | [PRD-kabarindong.md](../panduan-prroyek/PRD-kabarindong.md), [TRD-kabarindong.md](../panduan-prroyek/TRD-kabarindong.md), [openapi.yaml](../docs/openapi.yaml), [panduan-anotasi-v1.md](../docs/panduan-anotasi-v1.md) |
| **Pola Branch & PR** | 1 branch + 1 PR per tugas (**7 PR berurutan**: `T11` → `T12` → `T13` → `T14` → `T16` → `T10` → `T15`) |
| **Database Uji** | Service `postgres:15` di GitHub Actions CI + unit test mock lokal (integration test Postgres aktif di CI / saat `TEST_DATABASE_URL` lokal diset; Supabase produksi tidak disentuh) |
| **Tampilan Frontend Mock** | Polos tanpa banner pratinjau, menggunakan `mockData.ts` sampai integrasi API di Hari 6–9 |

---

## 1. Peta Urutan Eksekusi (7 PR)

```mermaid
flowchart LR
    P1["PR 1: T11\nNLP 3 Jalur + lingua-py\n+ Kappa & .gitignore *.xlsx"]
    P2["PR 2: T12\nMesin Analisis\nAG-3 + K7 + Pipeline"]
    P3["PR 3: T13\nScraper 8 Lapis\n+ DNS-Pinned Anti-SSRF"]
    P4["PR 4: T14\nAuth JWT/API Key\n+ Rate Limit + Kredit"]
    P5["PR 5: T16\nTest Suite + SSRF/IDOR\n+ CI Postgres + Test Plan"]
    P6["PR 6: T10\nFE Legal, Pricing\n& History (Mock)"]
    P7["PR 7: T15\nFE Home Form URL/Teks\n& Hasil K1-K8 (Mock)"]

    P1 --> P2 --> P3 --> P4 --> P5 --> P6 --> P7
```

---

## 2. Rincian Tugas & File Target per PR

### PR 1 — `T11` (`feat/j2-t11-nlp-language`)
- `ml/data/.gitignore` — tambah `*.xlsx` dan `*.json`
- `ml/data/compute_kappa_and_split.py` — hitung pairwise Cohen's Kappa & Fleiss' Kappa (auto-deteksi 6 kolom `label_*`), ekspor konflik adjudikasi, strict group split `article_id` (85% train / 15% val), jaga `raw_text` utuh untuk Upgrade 3 IndoBERT
- `backend/app/nlp/resources/stopwords_id.txt` — stopword Indonesia tanpa 8 kata negasi
- `backend/app/nlp/resources/stopwords_news.txt` — stopword domain berita Indonesia
- `backend/app/nlp/resources/slang_dict.json` — kamus normalisasi kata tidak baku
- `backend/app/nlp/segmenter.py` — pembersih boilerplate + segmentasi kalimat Indonesia (`dr.`, `H.`, `No.`, `Rp2,5`, `1.500`; indeks 0 = judul)
- `backend/app/nlp/preprocess.py` — `preprocess_for_svm()` (negasi terjaga, Sastrawi `@lru_cache(maxsize=50_000)`) & `preprocess_for_viz()` (stem grouping → tampilkan surface form tersering)
- `backend/app/scraper/language.py` — `lingua-py` 8 bahasa (mengecualikan Melayu, ambang `>= 0.50`)
- `backend/tests/unit/test_nlp_and_language.py`

### PR 2 — `T12` (`feat/j3-t12-analysis-engine`)
- `backend/app/analysis/aggregator.py` — Net Tone AG-3 (TRD §8.3), guard `V <= 1e-9`, `mixed`, `low_confidence`, kalibrasi `confidence`
- `backend/app/analysis/lexical.py` — K7 per kelas dengan ambang wajib `>= 3` kalimat, `Counter` + `heapq.nlargest` ($O(V \log k)$), Top 15 kata, bigram, trigram, wordcloud
- `backend/app/analysis/pipeline.py` — orkestrator `analyze_article()` independen dari HTTP router, `text_snippet` ≤ 240 karakter + `"..."`
- `backend/tests/unit/test_analysis_engine.py`

### PR 3 — `T13` (`feat/j4-t13-scraper-8-layers`)
- `backend/app/scraper/validator.py` — L1–L5 normalisasi URL, blocklist non-berita, anti-SSRF IP publik
- `backend/app/scraper/fetcher.py` — L5–L6 `httpx` + DNS pinning, manual redirect ≤ 5 hop, streaming ≤ 5 MB, deteksi anti-bot/CAPTCHA → `SOURCE_BLOCKED`
- `backend/app/scraper/extractor.py` — L7–L8 `trafilatura.bare_extraction()`, skor deteksi artikel, deteksi paywall & JS shell, panjang 100–10.000 kata, `is_indonesian()`, `<link rel="canonical">`
- `backend/tests/unit/test_scraper_8_layers.py` — uji ke seluruh 9 HTML fixtures offline

### PR 4 — `T14` (`feat/j5-t14-auth-ratelimit-credits`)
- `backend/app/core/security.py` — JWT Supabase lokal (JWKS `ES256`/`RS256` cache 1 jam + fallback `HS256`), API key `sk_test_`/`sk_live_` + SHA-256, cek disposable email
- `backend/app/billing/rate_limit.py` — sliding window counter atomik Postgres (`rate_limit_buckets`) + header `X-RateLimit-*` & `Retry-After`
- `backend/app/billing/credits.py` — lazy sweeper `> 5 menit`, `reserve_credit()`, `commit_credit()`, `release_credit()`, kuota API `organizations`
- `backend/app/api/deps.py` — `Principal` dual-channel (Web JWT / `X-API-Key`), `require_admin`, `require_scope`, `verify_internal_cron_secret`
- `backend/tests/unit/test_security_and_billing.py`

### PR 5 — `T16` (`feat/j7-t16-test-suite-security`)
- `docs/test-plan.md` — Test Plan standar ISO/IEC/IEEE 29119-3
- `backend/tests/conftest.py` — mock HTTP server lokal (9 HTML fixtures + error/redirect/oversize/timeout) + `pg_session` dengan guard anti-produksi & stub `auth.users`
- `backend/tests/security/test_ssrf.py` — 15+ skenario anti-SSRF & keamanan HTTP
- `backend/tests/security/test_idor_and_auth.py` — auth, RBAC admin, API key revoked, anti-IDOR, dan integration test Postgres (CI)
- `.github/workflows/ci.yml` — tambah `services: postgres:15` pada job `backend-test`

### PR 6 — `T10` (`feat/j1-t10-legal-pricing-history`)
- `frontend/src/lib/mockData.ts` — selaraskan kode `api_basic_2000`
- `frontend/src/app/terms/page.tsx` — Ketentuan Layanan
- `frontend/src/app/privacy/page.tsx` — Kebijakan Privasi (UU PDP No. 27/2022)
- `frontend/src/app/refund/page.tsx` — Kebijakan Pengembalian
- `frontend/src/app/pricing/page.tsx` — Katalog Paket B2C & Partner API B2B (fitur Tahap 0 saja)
- `frontend/src/app/history/page.tsx` — Riwayat Analisis (filter label, cari judul/portal, paginasi, responsif 360px & 1280px)

### PR 7 — `T15` (`feat/j6-t15-home-form-and-k1-k8`)
- `frontend/src/components/ErrorBannerWithFallback.tsx` — RFC 7807 + badge `"Kredit tidak dipotong"` + CTA Input Teks Manual
- `frontend/src/app/page.tsx` — Beranda dengan Form 2 Tab (Analisis URL + Input Teks Manual 100–10.000 kata)
- `frontend/src/app/analyses/detail/page.tsx` — Halaman detail (`<Suspense>`) merender 8 konten K1–K8
- `frontend/src/components/analysis/`: `SentimentHeroCard.tsx` (K1), `DistributionChart.tsx` (K2), `SentimentFlowChart.tsx` (K3), `HighlightedSentences.tsx` (K4), `ExplainabilityChart.tsx` (K5), `RepresentativeSentences.tsx` (K6), `LexicalPanel.tsx` (K7 + empty state `< 3` kalimat), `StatsBar.tsx` (K8)

---

## 3. Perintah Verifikasi Wajib

```powershell
# Backend (PR T11, T12, T13, T14, T16)
cd backend
uv run ruff check app tests
uv run mypy app
uv run pytest --cov=app --cov-fail-under=75

# Frontend (PR T10, T15)
cd frontend
pnpm run lint
pnpm run typecheck
pnpm run build
```

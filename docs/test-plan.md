# Test Plan — Kabarindong (Standar ISO/IEC/IEEE 29119-3)

| Atribut Dokumen | Detail |
|---|---|
| **Produk** | **Kabarindong** — Sistem Analisis Sentimen Berita Online Bahasa Indonesia (Web B2C & Partner REST API B2B) |
| **Versi Dokumen** | `1.0` (Tahap 0 — SVM-First) |
| **Standar Acuan** | **ISO/IEC/IEEE 29119-3** (*Software Testing — Test Documentation*) |
| **Dokumen Referensi** | [PRD-kabarindong.md](../panduan-prroyek/PRD-kabarindong.md), [TRD-kabarindong.md](../panduan-prroyek/TRD-kabarindong.md), [openapi.yaml](openapi.yaml) |
| **Penanggung Jawab** | Jalur 7 (QA Automation, Security & DevOps) |

---

## 1. Tujuan & Ruang Lingkup Pengujian

Dokumen ini menetapkan strategi, cakupan, teknik perancangan kasus uji, lingkungan pengujian, serta kriteria lulus untuk memverifikasi kualitas fungsional, keamanan, integritas transaksi, dan perilaku model ML pada **Kabarindong Tahap 0**.

### 1.1 Fitur yang Diuji (*In Scope*)
1. **Validasi URL 8 Lapis & Anti-SSRF (`L1–L8`)**: sintaks, skema/port, normalisasi tracking query, blocklist non-berita, DNS pinning & pemblokiran IP non-global pada request awal dan redirect (`<= 5` hop), streaming cap `<= 5 MB`, deteksi anti-bot (`SOURCE_BLOCKED`), skor artikel (`NOT_AN_ARTICLE`), paywall (`PAYWALLED`), JS shell (`JS_REQUIRED`), batas kata `100–10.000`, dan deteksi Bahasa Indonesia (`lingua-py`).
2. **Pipeline NLP & Mesin Analisis (`K1–K8`)**: pembersih boilerplate, segmentasi kalimat Indonesia, pemertahanan 8 kata negasi, Sastrawi `@lru_cache`, rumus Net Tone AG-3 + guard pembagian nol, lencana `mixed` & `low_confidence`, ambang K7 `>= 3` kalimat, dan pemotongan `text_snippet <= 243` karakter.
3. **Autentikasi, Otorisasi, Rate Limit & Kredit Atomik**: verifikasi JWT Supabase lokal (JWKS/HS256), API key SHA-256 + scopes, blokir disposable email, RBAC admin, anti-IDOR, sliding-window rate limiter PostgreSQL (`429 + Retry-After`), Trigger auto-provision 3 kredit gratis, dan siklus kredit atomik `reserve -> commit/release` + lazy sweeper.
4. **Kontrak REST API `/v1` & RFC 7807**: kepatuhan terhadap `docs/openapi.yaml` (Redocly lint + Postman/Newman pada Gelombang 2) dan jaminan `"credit_charged": false` pada setiap error validasi/scraping/kuota.
5. **Frontend Next.js Static Export**: lint, TypeScript strict check, build `output: "export"`, dan verifikasi responsif 360px & 1280px.

### 1.2 Fitur di Luar Cakupan Tahap 0 (*Out of Scope*)
- Model IndoBERT & NER/Aspek (Upgrade 3).
- Integrasi payment gateway otomatis Midtrans & Upstash Redis (Upgrade 2).
- Pengujian beban skala ribuan RPS (*load testing* di luar batas tier Rp0).

---

## 2. Strategi & Piramida Pengujian

| Level Uji | Lokasi Kode | Alat | Target |
|---|---|---|---|
| **Unit Test** | `backend/tests/unit/` | `pytest`, `pytest-cov` | Coverage kode `app/` `>= 75%` |
| **Security Test (SSRF & Auth/IDOR)** | `backend/tests/security/` | `pytest`, `ThreadingHTTPServer`, `TestClient` | **100% pass** (0 celah SSRF/IDOR) |
| **PostgreSQL Integration Test** | `backend/tests/security/` & `integration/` | `pytest` + service `postgres:15` (CI) | Trigger 3 kredit, rate limit, atomic reserve/commit/release |
| **Concurrency Test (Gelombang 2)** | `backend/tests/integration/test_concurrency.py` | `pytest` + thread/pool Postgres | 0 *race condition* pada saldo=1 & double approve |
| **Contract Test (Gelombang 2)** | `tests/contract/` | `@redocly/cli`, `newman` | 100% sinkron dengan `docs/openapi.yaml` |
| **ML Behavioral Test (Gelombang 3)** | `backend/tests/ml/test_checklist.py` | `pytest` (CheckList MFT/INV/DIR) | MFT `>= 85%`, INV & DIR lulus |
| **Frontend Static & UI Check** | `frontend/` | `eslint`, `tsc --noEmit`, `next build` | 0 error lint/type/build |

---

## 3. Teknik Perancangan Kasus Uji (*Equivalence Partitioning* & *Boundary Value Analysis*)

| Parameter / Domain | Partisi Valid | Partisi Tidak Valid | Nilai Batas (*BVA*) | Ekspektasi |
|---|---|---|---|---|
| **Panjang URL (`L1`)** | `4 .. 2.048` karakter | `< 4` atau `> 2.048` atau ada spasi | `3`, `4`, `2.048`, `2.049` | `INVALID_URL_FORMAT` (422) |
| **Skema & Port (`L2`)** | `http`/`https`, port `80`/`443` | `ftp`, `file`, `javascript`, port `8080` | `80`, `443`, `8080`, `22` | `UNSUPPORTED_SCHEME` (422) |
| **Jumlah Redirect (`L5–L6`)** | `0 .. 5` hop publik | `>= 6` hop atau hop menuju IP privat | `0`, `5`, `6` | Hop `6` → `SOURCE_UNREACHABLE`; IP privat → `PRIVATE_ADDRESS` |
| **Ukuran HTML (`L6`)** | `1 B .. 5 MB` | `> 5 MB` | `5.242.880 B`, `5.242.881 B` | `NOT_HTML` (422) |
| **Skor Artikel (`L7`)** | Skor `>= 3` | Skor `<= 2` | `2`, `3` | Skor `<= 2` → `NOT_AN_ARTICLE` |
| **Panjang Artikel (`L8`)** | `100 .. 10.000` kata | `< 100` atau `> 10.000` kata | `99`, `100`, `10.000`, `10.001` | `< 100` → `CONTENT_TOO_SHORT`; `> 10.000` → `VALIDATION_ERROR` |
| **Ambang K7 Leksikal** | `>= 3` kalimat per kelas | `0 .. 2` kalimat per kelas | `2`, `3` | `< 3` → `sufficient_sentences=false`, array kosong |
| **Panjang `text_snippet` (K4)** | `<= 240` char (+ `"..."` = `243`) | `> 243` char | `240`, `241`, `243` | Terpotong pada batas kata, `len <= 243` |
| **Kode Unik QRIS** | `1 .. 99` rupiah | `0` atau `>= 100` atau bentrok aktif | `1`, `99` | Unik terhadap `uq_orders_active_payable_amount` |

---

## 4. Matriks Risiko & Mitigasi Pengujian

| Risiko | Dampak | Mitigasi Pengujian |
|---|---|---|
| **SSRF / DNS Rebinding** | Akses jaringan internal / metadata cloud | Suite `test_ssrf.py` menguji IP privat, IPv6, IP desimal/hex/oktal, dual-record DNS, dan redirect ke `169.254.169.254` / `127.0.0.1` |
| **IDOR & Eskalasi Hak Akses** | Pengguna mengakses hasil/admin milik orang lain | Suite `test_idor_and_auth.py` menguji isolasi user/org (`404`), non-admin ditolak (`403`), API key revoked ditolak (`401`) |
| **Kontaminasi Database Produksi** | Data Supabase produksi terhapus oleh test | `conftest.py` menerapkan guard keras menolak `supabase.co` dan hanya mengizinkan Postgres lokal/CI (`127.0.0.1` / `localhost`) |
| **Double Credit Deduction** | Kredit terpotong ganda atau hilang saat error | Uji siklus `reserve -> commit/release` idempoten + lazy sweeper di Postgres 15 CI |

---

## 5. Lingkungan Uji & Kriteria Kelulusan (*Entry / Exit Criteria*)

### 5.1 Lingkungan Pengujian
- **Lokal**: Windows 11, Python 3.11 (`uv`), Node 20+/24 + `pnpm`, server HTTP tiruan lokal (`127.0.0.1:0`) menggunakan 9 HTML fixtures offline di `backend/tests/fixtures/html/`.
- **CI (GitHub Actions `ubuntu-latest`)**: Python 3.11 + service `postgres:15`, Node 20 + `pnpm`, Redocly OpenAPI linter.

### 5.2 Kriteria Lulus (*Exit Criteria*)
1. `uv run ruff check app tests` = 0 error.
2. `uv run mypy app` = 0 error.
3. `uv run pytest --cov=app --cov-fail-under=75` = 100% test lulus, coverage `>= 75%`.
4. `backend/tests/security/` = 100% lulus (termasuk uji Postgres 15 di CI).
5. `pnpm run lint`, `pnpm run typecheck`, `pnpm run build` = 0 error.
6. `@redocly/cli lint docs/openapi.yaml` = 0 error.

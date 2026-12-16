# Implementation Plan Detail — Hari 6–9 (Gelombang 2: `T17`–`T23`)

## Panduan Eksekusi 7 PR Berurutan (Tahap 2A + Tahap 2B) — Proyek PjBL Kabarindong

| Atribut | Detail |
|---|---|
| **Fase** | **Hari 6–9 (Gelombang 2)** dari 21 Hari Total ([IMPLEMENTATION-PLAN-kabarindong.md](IMPLEMENTATION-PLAN-kabarindong.md)) |
| **Tujuan Akhir (Checkpoint 3)** | Seluruh endpoint Backend hidup + teruji konkurensi & Newman CI, seluruh Frontend beralih dari `mockData.ts` ke API asli (termasuk QRIS, Partner API, dan Admin), lalu model Linear SVM asli (`model.joblib`) menggantikan `DummySentimentPredictor` setelah anotasi tim selesai |
| **Dokumen Acuan** | [PRD-kabarindong.md](../panduan-prroyek/PRD-kabarindong.md), [TRD-kabarindong.md](../panduan-prroyek/TRD-kabarindong.md), [openapi.yaml](../docs/openapi.yaml), [DESIGN.md](../.agents/skills/prd-generator/Design/DESIGN.md) |
| **Pola Branch & PR** | **1 branch + 1 PR per tugas** (`gh pr merge --squash --delete-branch --admin` setelah semua job CI hijau) |
| **Pembagian Eksekusi** | **Tahap 2A (Langsung dikerjakan sekarang — 5 PR)**: `T20` → `T21` → *(Checkpoint Manual 1)* → `T17` → `T22` → `T23`<br>**Tahap 2B (Setelah anotasi Google Sheets selesai & Kappa ≥ 0,61 — 2 PR)**: *(Checkpoint Manual 2)* → `T18` → `T19` |
| **Database Uji** | Service `postgres:15` di GitHub Actions CI + mock/Postgres lokal (`TEST_DATABASE_URL` hanya `127.0.0.1`/`localhost`; **dilarang** arahkan test ke Supabase produksi) |

---

## 1. Peta Urutan Eksekusi (7 PR + 2 Checkpoint Manual)

```mermaid
flowchart TD
    subgraph T2A["Tahap 2A — Langsung Dikerjakan Sekarang (Model Dummy)"]
        P1["PR 1: T20 (Backend)\nEndpoint /v1/health & /v1/analyses*\n+ Cache 24 Jam + Contoh Klien"]
        P2["PR 2: T21 (Backend)\nManualQrisProvider, Storage,\n/me, /plans, /orders, /partner, /admin, /internal"]
        M1(["CHECKPOINT MANUAL 1\n1. Isi WA Admin di .env\n2. Promosi Akun jadi Admin\n3. Cek Env & CORS di Render"])
        P3["PR 3: T17 (Frontend)\nSync /me di AuthProvider & Navbar,\n/orders, /orders/detail, sambung /pricing & /history"]
        P4["PR 4: T22 (Frontend)\nSambung / & /analyses/detail ke API,\nBangun /developer & /admin"]
        P5["PR 5: T23 (QA & CI)\nIntegration & Concurrency Tests,\nPostman Collection + Newman di CI"]
    end

    subgraph T2B["Tahap 2B — Setelah Anotasi Google Sheets Selesai (Kappa >= 0.61)"]
        M2(["CHECKPOINT MANUAL 2\nEkspor XLSX dari Google Sheets\n& jalankan compute_kappa_and_split.py"])
        P6["PR 6: T18 (NLP & Data)\nNotebook EDA, Filter kamus-alay,\nPoles Stopword, docs/datasheet.md"]
        P7["PR 7: T19 (ML & Integrasi SVM)\nEksperimen E1-E5 + 3 Baseline + McNemar,\nmodel.joblib + SvmSentimentPredictor + MODEL_BACKEND=svm"]
    end

    P1 --> P2 --> M1 --> P3 --> P4 --> P5 --> M2 --> P6 --> P7
```

---

## 2. Persiapan Singkat Sebelum PR 1

Sebelum membuat branch pertama (`T20`), bersihkan 1 baris kosong yang tidak sengaja berubah di `backend/app/analysis/aggregator.py` agar `main` 100% bersih:

```powershell
git checkout -- backend/app/analysis/aggregator.py
git status
```

*(Catatan: peringatan `LF will be replaced by CRLF` dari `core.autocrlf=true` di Windows bersifat normal, tidak mengubah isi kode.)*

---

## 3. Rincian Tugas Tahap 2A (5 PR — Dikerjakan Sekarang)

### PR 1 — `T20`: Endpoint Analisis `/v1`, Cache 24 Jam & Contoh Klien API
- **Branch**: `feat/j4-t20-analyses-api`
- **File Target**:
  - `backend/app/api/v1/health.py` *(baru)* — endpoint `GET /v1/health`
  - `backend/app/api/v1/analyses.py` *(baru)* — endpoint `POST /v1/analyses`, `POST /v1/analyses/text`, `GET /v1/analyses`, `GET /v1/analyses/{id}`
  - `backend/app/main.py` *(update)* — hapus stub `/v1/health` lama, daftarkan router `health` dan `analyses`
  - `docs/examples/client_python.py` *(baru)* — contoh klien Python memakai `X-API-Key`
  - `docs/examples/client_js.mjs` *(baru)* — contoh klien JavaScript (Node 20 `fetch`) memakai `X-API-Key`
  - `backend/tests/unit/test_main_and_errors.py` *(update bila perlu)* — sesuaikan mock DB untuk `/v1/health`
  - `backend/tests/unit/test_v1_analyses_api.py` *(baru)* — unit + API test lengkap untuk 5 endpoint `/v1/*`

- **Aturan Teknis Wajib (Mengacu `docs/openapi.yaml` & `TRD §5, §7.3, §9.1`)**:
  1. **`GET /v1/health`**:
     - Jalankan `SELECT 1` ke PostgreSQL + cek `request.app.state.predictor is not None`.
     - Jika DB terhubung dan predictor aktif → kembalikan HTTP `200` dengan `HealthResponse` (`status="ok"`, `database="connected"`, `model_backend`, `model_version`, `uptime_seconds`).
     - Jika DB gagal atau predictor belum termuat → kembalikan HTTP `503` dengan format RFC 7807 (`ProblemDetails`).
  2. **`POST /v1/analyses` (Analisis URL)**:
     - Autentikasi `Principal` (`require_scope("analyses:write")`) → jalankan `check_and_increment_rate_limit()`.
     - Validasi URL L1–L4 (`validate_and_normalize_url()`) **sebelum** menahan kredit agar format salah langsung ditolak `422` (`credit_charged: false`).
     - **Cek Cache 24 Jam Akun/Org Sama**: cari di `public.analyses` milik `user_id`/`org_id` yang sama (`url_hash` sama, `model_version` sama, `created_at > NOW() - 24 jam`). Jika ketemu → kembalikan langsung dengan `cached=True` dan **0 kredit dipotong**.
     - **Cek Cache 24 Jam Lintas Pengguna (`public.analysis_cache`)**: jika ketemu (`expires_at > NOW()` & `model_version` sama) → tetap tahan & potong **1 kredit/kuota**, salin `result_snapshot` ke baris baru `public.analyses` milik akun pemanggil (agar masuk Riwayat pribadinya) dengan `cached=True`, tanpa scraping ulang ke portal sumber.
     - **Jika Cache Miss**: tahan 1 kredit (`reserve_credit`) untuk Web atau potong 1 kuota (`consume_api_quota`) untuk API **sebelum** scraping (mencegah *race condition*), lalu jalankan `fetch_html()` → `extract_article_from_html()`.
     - Setelah dapat `<link rel="canonical">`, cek ulang cache akun sama memakai `extracted.url_hash` (bila ternyata sama dengan analisis < 24 jam lalu → `release_credit()` / `refund_api_quota()` dan kembalikan hasil cache 0 kredit).
     - Jalankan `analyze_article()`, simpan ke `public.analyses` (`JSONB` + `text_snippet <= 240` char, tanpa teks penuh) & upsert ke `public.analysis_cache` (TTL 24 jam), lalu `commit_credit()` (Web) dan catat `public.usage_logs`.
     - Jika terjadi error di langkah mana pun → panggil `release_credit()` / `refund_api_quota()`, catat `usage_logs`, dan kembalikan RFC 7807 dengan `credit_charged: false`.
     - Sertakan header respons wajib: `X-Request-Id`, `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`, `X-Quota-Remaining`.
  3. **`POST /v1/analyses/text` (Input Teks Manual)**:
     - Autentikasi `Principal` (`require_scope("analyses:write")`) → rate limit.
     - Validasi jumlah kata **100–10.000 kata** (`CONTENT_TOO_SHORT` / `VALIDATION_ERROR`) dan bahasa Indonesia via `is_indonesian()` (`NOT_INDONESIAN`) **sebelum** menahan kredit.
     - Tahan kredit/kuota → `analyze_article(..., input_type="text")` → simpan `public.analyses` → `commit_credit()` → catat `usage_logs` (release/refund bila gagal).
  4. **`GET /v1/analyses` (Riwayat Terpaginasi)**:
     - Autentikasi `Principal` (`require_scope("analyses:read")`) → rate limit `30/mnt`.
     - Isolasi kepemilikan ketat: filter `WHERE user_id = :uid` (Web) atau `WHERE org_id = :org_id` (API).
     - Dukung query param `page` (default 1), `page_size` (1–100, default 20), `label` (`positive|neutral|negative`), dan `q` (pencarian `ILIKE` pada `title` atau `portal`), urut terbaru (`created_at DESC`).
  5. **`GET /v1/analyses/{id}` (Detail K1–K8 — 0 Kredit)**:
     - Autentikasi `Principal` (`require_scope("analyses:read")`) → rate limit `60/mnt`.
     - Query wajib menyertakan `user_id` (Web) atau `org_id` (API). Jika tidak ada atau milik akun lain → kembalikan **`404 NOT_FOUND`** (anti-IDOR). **0 kredit dipotong**.
  6. **Contoh Klien (`docs/examples/`)**:
     - `client_python.py` dan `client_js.mjs` membaca `KABARINDONG_API_KEY` dan `KABARINDONG_BASE_URL` dari env, memanggil `/v1/health`, `/v1/analyses/text`, dan `/v1/usage`, serta menampilkan hasil K1–K8 ringkas.

- **Kriteria Selesai (DoD)**:
  - Semua 5 endpoint cocok 100% dengan `docs/openapi.yaml`.
  - `ruff`, `mypy`, `pytest --cov=app --cov-fail-under=75` lulus hijau di lokal dan CI (termasuk Postgres 15 di CI).

---

### PR 2 — `T21`: `ManualQrisProvider`, Storage Bukti, Endpoint Web/Partner/Admin & Maintenance Cleanup
- **Branch**: `feat/j5-t21-billing-partner-admin`
- **File Target**:
  - `backend/app/schemas/billing.py` *(baru)* — seluruh skema Pydantic untuk `/me`, `/plans`, `/orders/*`, `/partner/*`, `/admin/*`, `/internal/maintenance/cleanup`
  - `backend/app/billing/provider.py` *(baru)* — interface abstrak `PaymentProvider` + dataclass `PaymentInstructions` (siap upgrade ke Midtrans)
  - `backend/app/billing/storage.py` *(baru)* — klien ringan berbasis `httpx` ke Supabase Storage privat (`payment-proofs` & `qris-assets`) untuk upload bukti + pembuatan Signed URL 5 menit (dengan mode injeksi/mock untuk test offline)
  - `backend/app/billing/manual_qris.py` *(baru)* — implementasi `ManualQrisProvider`
  - `backend/app/api/v1/usage.py` *(baru)* — `GET /v1/usage`
  - `backend/app/api/web/account.py` *(baru)* — `GET /me`, `GET /plans`
  - `backend/app/api/web/orders.py` *(baru)* — `POST /orders`, `GET /orders`, `GET /orders/{id}`, `POST /orders/{id}/confirm-payment`
  - `backend/app/api/web/partner.py` *(baru)* — `POST /partner/applications`, `GET /partner/applications/me`, `POST /partner/keys`, `GET /partner/keys`, `DELETE /partner/keys/{key_id}`
  - `backend/app/api/admin/orders.py` *(baru)* — `GET /admin/orders`, `POST /admin/orders/{id}/approve`, `POST /admin/orders/{id}/reject`
  - `backend/app/api/admin/partners.py` *(baru)* — `GET /admin/partners`, `POST /admin/partners/{org_id}/approve`, `POST /admin/partners/{org_id}/reject`, `GET /admin/audit-logs`
  - `backend/app/api/internal/maintenance.py` *(baru)* — `POST /internal/maintenance/cleanup`
  - `backend/app/main.py` *(update)* — daftarkan seluruh router di atas
  - `backend/tests/unit/test_billing_partner_admin.py` *(baru)* — uji unit & API untuk semua endpoint di PR ini

- **Aturan Teknis Wajib (Mengacu `docs/openapi.yaml` & `TRD §5, §6.3, §9.2–9.3`)**:
  1. **`ManualQrisProvider`**:
     - Jalankan *lazy expiration* (`MENUNGGU_PEMBAYARAN` + `expires_at < NOW()` → `KEDALUWARSA`) sebelum membuat pesanan atau konfirmasi bayar.
     - Tolak pesanan untuk paket gratis (`price_idr <= 0`, misalnya `api_sandbox` diberikan lewat approval admin, bukan checkout QRIS).
     - Alokasi kode unik acak `1..99` (`payable_amount = price_idr - unique_code`) dengan retry otomatis maks. 5 kali jika terjadi `IntegrityError` pada `uq_orders_active_payable_amount`.
     - Format nomor pesanan: `ORD-YYYYMMDD-XXXX` (4 karakter alfanumerik kriptografis acak uppercase), kedaluwarsa 24 jam.
     - Tautan WhatsApp: `https://wa.me/{ADMIN_WHATSAPP_NUMBER}?text=...` memuat `order_code`, nominal persis, nama paket, dan email akun.
     - **Tidak ada bonus kredit sementara** saat pengguna klik "Saya Sudah Bayar".
  2. **Unggah Bukti Pembayaran (`POST /orders/{id}/confirm-payment`)**:
     - Cek kepemilikan pesanan (`404` jika bukan milik user) dan status wajib `MENUNGGU_PEMBAYARAN` & belum kedaluwarsa (jika status lain → `409 CONFLICT`).
     - File `proof` bersifat opsional; jika dikirim:
       - Baca maksimal `2 * 1024 * 1024 + 1` byte (tolak `> 2 MB` dengan `422 VALIDATION_ERROR`).
       - Validasi **magic bytes** header asli: JPEG (`FF D8 FF`), PNG (`89 50 4E 47 0D 0A 1A 0A`), WebP (`RIFF....WEBP`). Tolak file palsu/script dengan `422 VALIDATION_ERROR`.
       - Unggah ke Supabase Storage `payment-proofs/{order_id}/{uuid}.{ext}`.
     - Ubah status ke `MENUNGGU_VERIFIKASI` dan isi `confirmed_by_user_at = NOW()`.
  3. **Partner API (`/partner/*`)**:
     - `POST /partner/applications`: cegah pengajuan ganda jika user sudah punya organisasi (`409 CONFLICT`). Petakan ke tabel `public.organizations` (`org_type="lainnya"` default sesuai constraint DB, `pic_contact=contact_email`, simpan `use_case` + info opsional `website` ke `use_case_summary`, dan hubungkan `plan_id` jika `requested_plan_code` cocok dengan paket API aktif) + buat baris `org_members(role='owner')`.
     - `POST /partner/keys`: hanya untuk anggota organisasi berstatus `APPROVED` dengan role `owner`/`developer` (`403` bila belum `APPROVED` atau role `viewer`). Hasilkan `sk_test_...` / `sk_live_...` via `generate_api_key()`, simpan hanya `key_prefix` & `key_hash` (SHA-256), kembalikan `raw_key` **tepat sekali**.
     - `GET /partner/keys`: daftar metadata tanpa `raw_key` dan tanpa `key_hash`.
     - `DELETE /partner/keys/{key_id}`: set `revoked_at = NOW()` (isolasi kepemilikan organisasi).
  4. **Admin (`/admin/*` — wajib `Depends(require_admin)`)**:
     - `GET /admin/orders`: terurut FIFO (`confirmed_by_user_at ASC NULLS LAST, created_at ASC`), default filter `status=MENUNGGU_VERIFIKASI`, sertakan Signed URL 5 menit untuk `proof_url` bila ada.
     - `POST /admin/orders/{id}/approve`: `SELECT ... FROM public.orders WHERE id = :oid FOR UPDATE`; wajib `status == 'MENUNGGU_VERIFIKASI'` (selain itu `409 CONFLICT` — mencegah *double-credit*!). Dalam 1 transaksi: ubah status ke `DISETUJUI`, tambahkan `credit_balance` + catat `credit_transactions(reason='ORDER_TOPUP')` (untuk Web) atau tambahkan `api_quota_total` + `quota_expires_at` (untuk API), dan catat `audit_logs(action='ORDER_APPROVED')`.
     - `POST /admin/orders/{id}/reject`: wajib `reason` (5–500 karakter), ubah status ke `DITOLAK`, simpan `rejection_reason`, catat `audit_logs(action='ORDER_REJECTED')`.
     - `GET /admin/partners`, `POST /admin/partners/{org_id}/approve` (ubah status ke `APPROVED`, tetapkan `plan_id`, `api_quota_total`, `quota_expires_at`, catat `audit_logs`), `POST /admin/partners/{org_id}/reject` (alasan wajib + `audit_logs`), `GET /admin/audit-logs` (terpaginasi, `created_at DESC`, mapping `actor_id` → `actor_user_id`).
  5. **Internal Maintenance (`POST /internal/maintenance/cleanup`)**:
     - Wajib lolos `verify_internal_cron_secret`.
     - Jalankan 4 pembersihan atomik: (1) lepas `credit_reservations` `RESERVED` > 5 menit & kembalikan saldo user, (2) tandai `orders` `MENUNGGU_PEMBAYARAN` > 24 jam menjadi `KEDALUWARSA`, (3) hapus `analysis_cache` kedaluwarsa, (4) hapus `rate_limit_buckets` lebih lama dari 1 jam.

- **Kriteria Selesai (DoD)**:
  - Semua 19 endpoint baru di atas sesuai 100% dengan `docs/openapi.yaml`.
  - `ruff`, `mypy`, `pytest --cov=app --cov-fail-under=75` hijau di lokal dan CI.

---

### CHECKPOINT MANUAL 1 (Click-by-Click — Dilakukan Setelah PR `T21` Merge, SEBELUM PR `T17`)

> **Mengapa dilakukan di titik ini?**
> Setelah PR `T20` dan `T21` di-merge ke `main`, server backend publik di Render otomatis memiliki seluruh endpoint asli. Sebelum PR Frontend (`T17` & `T22`) menyambungkan website publik (`https://kabarindong.pages.dev`) ke backend asli, kita perlu menyelesaikan 3 langkah operasional singkat ini:

#### Langkah A — Isi Nomor WhatsApp Admin di Lokal (`backend/.env`)
*Apa yang sedang dikerjakan:* Menentukan nomor WhatsApp tujuan saat pengguna mengklik tombol **"Konfirmasi via WhatsApp"** setelah membayar QRIS.
1. Buka file `d:\pjbl-2\backend\.env` di editor Anda.
2. Cari baris: `ADMIN_WHATSAPP_NUMBER=628xxxxxxxxxx`.
3. Ganti `628xxxxxxxxxx` dengan nomor WhatsApp admin tim (format kode negara Indonesia `62` di depan, **tanpa `+`, tanpa `0`, tanpa spasi/strip**, contoh: `6281234567890`).
4. Simpan file (`Ctrl + S`). *(File `.env` sudah masuk `.gitignore`, jadi tidak akan ter-upload ke GitHub.)*

#### Langkah B — Ubah Akun Anda Menjadi Role `admin` di Database Supabase
*Apa yang sedang dikerjakan:* Mengubah kolom `role` pada akun Anda di tabel `public.users` dari `'user'` menjadi `'admin'`, agar nanti Anda bisa membuka halaman `/admin/` untuk menyetujui pembayaran QRIS dan pengajuan Partner API.
1. Pastikan akun email Anda **sudah pernah login minimal 1 kali** di website (`https://kabarindong.pages.dev/login/` atau `http://localhost:3000/login/`) supaya baris akun Anda sudah ada di tabel `public.users`.
2. Buka terminal di folder `d:\pjbl-2\backend`, lalu jalankan perintah ini (ganti dengan alamat email akun Anda):
   ```powershell
   uv run python -m app.db.seed --promote-admin email-anda@gmail.com
   ```
3. Pastikan muncul pesan: `Promoted email-anda@gmail.com to role='admin'.`

#### Langkah C — Cek & Lengkapi Pengaturan di Dashboard Render (Klik per Klik)
*Apa yang sedang dikerjakan:* Memastikan server API publik (`https://kabarindong-api.onrender.com`) mengizinkan website publik (`https://kabarindong.pages.dev`) memanggil API tanpa diblokir browser (**CORS**), serta memiliki kunci Supabase & pengaturan QRIS yang benar.
1. Buka browser dan masuk ke **https://dashboard.render.com**.
2. Klik layanan backend Anda: **`kabarindong-api`**.
3. Di menu sebelah kiri, klik **`Environment`**.
4. Periksa daftar **Environment Variables** satu per satu. Klik **`Edit`** / **`Add Environment Variable`** bila ada yang belum ada atau nilainya masih salah:
   - `APP_ENV` = `production`
   - `CORS_ALLOWED_ORIGINS` = `https://kabarindong.pages.dev,http://localhost:3000` *(wajib tepat seperti ini, tanpa garis miring `/` di akhir)*
   - `DATABASE_URL` = *(sama dengan `DATABASE_URL` port `6543` di `backend/.env` lokal Anda)*
   - `SUPABASE_URL` = *(sama dengan di `backend/.env` lokal)*
   - `SUPABASE_ANON_KEY` = *(sama dengan di `backend/.env` lokal)*
   - `SUPABASE_SERVICE_ROLE_KEY` = *(sama dengan di `backend/.env` lokal — dipakai backend untuk membuat Signed URL gambar QRIS & menyimpan bukti bayar)*
   - `SUPABASE_JWKS_URL` = *(sama dengan di `backend/.env` lokal)*
   - `SUPABASE_JWT_SECRET` = *(sama dengan di `backend/.env` lokal)*
   - `MODEL_BACKEND` = `dummy` *(nanti di `T19` baru kita ubah ke `svm`)*
   - `INTERNAL_CRON_SECRET` = *(sama dengan nilai Secret `INTERNAL_CRON_SECRET` di GitHub Secrets)*
   - `QRIS_MERCHANT_NAME` = `Kabarindong Digital` *(atau nama merchant resmi pada QRIS Anda)*
   - `QRIS_IMAGE_STORAGE_PATH` = `qris-assets/qris-static.png`
   - `ADMIN_WHATSAPP_NUMBER` = *(nomor WA format `628...` yang sama seperti Langkah A)*
   - `ADMIN_OPERATIONAL_HOURS` = `08.00-21.00 WIB (maks. 1x24 jam)`
5. Klik tombol **`Save Changes`** (Render akan otomatis restart / deploy ulang ±1–2 menit).
6. Setelah status di Render menjadi **`Live`**, buka di browser:
   **`https://kabarindong-api.onrender.com/v1/health`**
7. Pastikan tampil JSON seperti ini:
   `{"status":"ok","database":"connected","model_backend":"dummy",...}`
   *(Jika `"database":"connected"`, berarti Render + Supabase sudah 100% terhubung!)*

---

### PR 3 — `T17`: Halaman Checkout QRIS (`/orders`, `/orders/detail`) & Sambungkan `/pricing`, `/history` ke API Asli
- **Branch**: `feat/j1-t17-orders-and-api-wiring`
- **File Target**:
  - `frontend/src/components/AuthProvider.tsx` *(update)* — panggil `GET /me` saat sesi aktif untuk menyimpan `profile: UserProfileResponse | null`, `refreshProfile()`, serta menentukan `isAdmin` dari `profile?.role === "admin"` (fallback ke metadata Supabase bila API sedang *cold start*)
  - `frontend/src/components/Navbar.tsx` *(update)* — tampilkan badge sisa kredit (`profile.credit_balance kredit`) dan tautan menu **`Pesanan`** (`/orders/`) saat pengguna login
  - `frontend/src/app/orders/page.tsx` *(baru)* — daftar riwayat pesanan QRIS milik pengguna (`GET /orders`) dengan status badge berwarna jelas dan tombol ke `/orders/detail/?id=...`
  - `frontend/src/app/orders/detail/page.tsx` *(baru)* — halaman detail checkout QRIS (`<Suspense>`, `GET /orders/{id}`):
    - Gambar QRIS statis (`qris_image_url`), nama resmi merchant (`merchant_name`), nomor `ORD-...`
    - Nominal persis (`payable_amount_idr`) dengan rincian harga dasar dikurangi kode unik 1–99 + tombol **Salin Nominal**
    - Countdown 24 jam menuju `expires_at`
    - Unggah bukti opsional (validasi di browser: JPG/PNG/WebP ≤ 2 MB) + input catatan opsional + tombol **"Saya Sudah Bayar"** (`POST /orders/{id}/confirm-payment`)
    - Tombol **"Konfirmasi via WhatsApp"** mengarah ke `whatsapp_url` (`target="_blank" rel="noopener noreferrer"`)
    - Informasi jam operasional verifikasi admin (`operational_hours`) tanpa klaim bonus kredit sementara
    - Tampilan khusus untuk status `MENUNGGU_VERIFIKASI`, `DISETUJUI`, `DITOLAK` (tampilkan `rejection_reason`), dan `KEDALUWARSA`
  - `frontend/src/app/pricing/page.tsx` *(update)* — ganti `MOCK_PLANS` dengan `listPlans()` (`GET /plans`); klik tombol pilih paket Web memanggil `createOrder({ plan_id })` lalu redirect ke `/orders/detail/?id=...` (jika belum login, arahkan ke `/login/`)
  - `frontend/src/app/history/page.tsx` *(update)* — ganti `MOCK_HISTORY_RESPONSE` dengan `listAnalyses({ page, page_size, label, q })` (`GET /v1/analyses`), tangani status belum login, *loading*, kosong, dan error RFC 7807

- **Aturan UI Wajib (`DESIGN.md`)**:
  - Polos tanpa banner pratinjau, latar Paper White (`#FFFFFF`), kartu Mist Gray (`#F7F7F7`) radius `24px`, tombol pil (`rounded-full`), maksimal 1 aksen Blush Peach (`#FFDAD1`) per halaman, responsif di `360px` & `1280px`.

- **Kriteria Selesai (DoD)**:
  - `pnpm run lint`, `pnpm run typecheck`, `pnpm run build` lulus 100% (jumlah static pages bertambah menjadi 14/14 termasuk `/orders/` dan `/orders/detail/`).
  - Alur nyata di browser: pilih paket di `/pricing/` → masuk `/orders/detail/?id=...` → salin nominal → unggah bukti → klik "Saya Sudah Bayar" → status berubah `MENUNGGU_VERIFIKASI` → muncul di `/orders/`.

---

### PR 4 — `T22`: Panel Partner API (`/developer`), Dashboard Admin (`/admin`) & Integrasi Penuh `/` + `/analyses/detail/`
- **Branch**: `feat/j6-t22-developer-admin-and-analysis-wiring`
- **File Target**:
  - `frontend/src/lib/apiClient.ts` *(update)* — tambah fungsi helper untuk endpoint Partner (`/partner/applications`, `/partner/applications/me`, `/partner/keys`, `DELETE /partner/keys/{id}`) dan Admin (`/admin/orders`, `approve`, `reject`, `/admin/partners`, `approve`, `reject`, `/admin/audit-logs`)
  - `frontend/src/app/page.tsx` *(update)* — ganti redirect mock menjadi panggilan asli `createUrlAnalysis()` (`POST /v1/analyses`) & `createTextAnalysis()` (`POST /v1/analyses/text`):
    - Jika belum login → arahkan ke `/login/` dengan pesan jelas
    - Saat memproses → tampilkan tombol *loading* (cegah klik ganda)
    - Jika sukses → panggil `refreshProfile()` agar saldo kredit di Navbar langsung terbarui, lalu arahkan ke `/analyses/detail/?id=<result.id>`
    - Jika error (`ApiProblemError`) → tampilkan `ErrorBannerWithFallback` (khusus `INSUFFICIENT_CREDIT`, tampilkan tombol langsung ke `/pricing/`; untuk error scraping/paywall/anti-bot, tampilkan tombol pindah ke tab Input Teks Manual)
  - `frontend/src/app/analyses/detail/page.tsx` *(update)* — ganti `MOCK_ANALYSES_BY_ID` dengan `getAnalysisDetail(id)` (`GET /v1/analyses/{id}`, **0 kredit**), tangani status belum login, *loading*, `404` / tidak ditemukan, dan error RFC 7807
  - `frontend/src/app/developer/page.tsx` *(baru)* — Panel **Partner API**:
    - Cek status pengajuan via `GET /partner/applications/me`
    - Jika belum mengajukan (`404`): tampilkan form pengajuan *by approval* (`name`, `website`, `use_case`, `contact_email`, pilih paket yang diminta) → `POST /partner/applications`
    - Jika `PENDING` / `REJECTED` / `SUSPENDED`: tampilkan status jelas beserta `rejection_reason` bila ada
    - Jika `APPROVED`: tampilkan widget sisa kuota & rate limit (`GET /v1/usage` / data organisasi), form terbitkan `X-API-Key` (`label`, `environment: test | live`), **modal wajib** *"Salin sekarang — kunci ini hanya ditampilkan satu kali!"* dengan tombol Salin, daftar metadata key aktif/dicabut + tombol **Cabut Key**, serta tautan langsung ke Swagger UI (`${API_BASE_URL}/docs`) & ReDoc (`${API_BASE_URL}/redoc`)
  - `frontend/src/app/admin/page.tsx` *(baru)* — **Dashboard Admin**:
    - Guard akses khusus `profile?.role === "admin"` (pengguna biasa melihat halaman akses ditolak yang ramah)
    - **Tab 1 — Antrean Pesanan QRIS**: panggil `GET /admin/orders?status=...` (default `MENUNGGU_VERIFIKASI` terurut FIFO), tampilkan `order_code`, nominal unik, paket, tautan lihat gambar bukti transfer (`proof_url`), tombol **Setujui** (`POST /admin/orders/{id}/approve`) dengan konfirmasi, dan tombol **Tolak** dengan input alasan wajib (`POST /admin/orders/{id}/reject`)
    - **Tab 2 — Pengajuan Mitra API**: panggil `GET /admin/partners?status=...`, tampilkan detail organisasi & use case, form pilih paket API (`GET /plans?channel=api`) + kuota opsional untuk tombol **Setujui Mitra**, serta tombol **Tolak Mitra** dengan alasan wajib
    - **Tab 3 — Log Audit**: panggil `GET /admin/audit-logs` terpaginasi menampilkan tindakan admin (`action`, `target_type`, `target_id`, `metadata`, waktu)

- **Kriteria Selesai (DoD)**:
  - `pnpm run lint`, `pnpm run typecheck`, `pnpm run build` lulus 100% (seluruh 16/16 static pages terbangun tanpa error; tidak ada lagi halaman produksi yang membaca `mockData.ts`).
  - Alur penuh di browser berjalan nyata: Login → 3 kredit gratis → Analisis URL/Teks (K1–K8) → Riwayat (0 kredit) → Pesan QRIS → Konfirmasi → Admin Approve → Saldo bertambah → Partner API pengajuan & buat/cabut key.

---

### PR 5 — `T23`: Integration Test Penuh, Concurrency Race Test, Postman Collection & Newman CI
- **Branch**: `feat/j7-t23-integration-concurrency-newman`
- **File Target**:
  - `backend/tests/integration/__init__.py` *(baru)*
  - `backend/tests/integration/test_analyses_flow.py` *(baru)* — uji integrasi Postgres 15 + `mock_news_server`: URL valid, error scraping RFC 7807 `credit_charged=false`, cache 24 jam akun sama (0 kredit) vs lintas akun (1 kredit), Riwayat paginasi & filter, detail anti-IDOR (0 kredit), dan input teks manual
  - `backend/tests/integration/test_billing_and_partner.py` *(baru)* — uji integrasi Postgres 15: QRIS end-to-end (`MENUNGGU_PEMBAYARAN` → `MENUNGGU_VERIFIKASI` → `DISETUJUI`/`DITOLAK`), kode unik tidak bentrok, unggah file `.php`/spoofed MIME ditolak `422`, Partner API *by approval*, buat & pakai & cabut `X-API-Key`, dan `POST /internal/maintenance/cleanup`
  - `backend/tests/integration/test_concurrency.py` *(baru)* — uji konkurensi nyata memakai `ThreadPoolExecutor` pada Postgres 15:
    1. 2 request `POST /v1/analyses/text` bersamaan saat `credit_balance = 1` → tepat 1 `200 OK` & 1 `402 INSUFFICIENT_CREDIT`, `credit_balance = 0`, `credit_reserved = 0`
    2. 2 klik paralel `POST /admin/orders/{id}/approve` pada pesanan yang sama → tepat 1 `200 OK` & 1 `409 CONFLICT`, saldo kredit bertambah tepat 1 kali
  - `docs/postman/kabarindong.postman_collection.json` *(baru)* — Postman Collection lengkap untuk seluruh endpoint `/v1/*` + test script assertion (status code, RFC 7807, header `X-Request-Id`, `X-RateLimit-*`, `X-Quota-Remaining`, struktur K1–K8)
  - `tests/contract/seed_newman_fixture.py` *(baru)* — skrip kecil untuk menyiapkan akun uji + organisasi `APPROVED` + `X-API-Key` pada database uji CI sebelum Newman berjalan
  - `tests/contract/run_newman.sh` *(baru)* — skrip eksekusi Newman untuk CI / Linux
  - `.github/workflows/ci.yml` *(update)* — aktifkan job **`contract-test-newman`** (service `postgres:15`, migrasi Alembic, seed fixture, jalankan Uvicorn lokal, jalankan `npx newman run docs/postman/kabarindong.postman_collection.json`)

- **Kriteria Selesai (DoD)**:
  - Semua 4 job GitHub Actions CI hijau (`Backend`, `Frontend`, `OpenAPI Contract Lint`, `Contract Test Newman`).
  - Coverage backend tetap ≥ 75% dan 0 *race condition* pada `test_concurrency.py`.

---

## 4. Rincian Tugas Tahap 2B (2 PR — Setelah Anotasi Tim Selesai)

### CHECKPOINT MANUAL 2 (Setelah Anotasi Google Sheets 6 Orang Selesai)

*Apa yang sedang dikerjakan:* Mengambil hasil pelabelan kalimat berita dari Google Sheets tim, menghitung kekompakan label (**Cohen's Kappa** / **Fleiss' Kappa** target ≥ `0,61`), menyelesaikan kalimat yang berbeda label (adjudikasi), dan membagi data menjadi 4 file CSV bersih untuk pelatihan model AI.

1. Buka Google Sheets **Dataset Anotasi Kabarindong**.
2. Klik **`File` → `Download` → `Microsoft Excel (.xlsx)`**.
3. Simpan / timpa ke file lokal: `d:\pjbl-2\ml\data\Dataset_Anotasi_Kabarindong.xlsx`. *(File ini sudah diabaikan oleh `ml/data/.gitignore` sehingga tidak ikut ter-upload ke GitHub.)*
4. Jalankan perintah penghitung Kappa & split:
   ```powershell
   cd backend
   uv run python ../ml/data/compute_kappa_and_split.py --input ../ml/data/Dataset_Anotasi_Kabarindong.xlsx
   ```
5. Pastikan nilai **Kappa ≥ 0,61** dan file split (`train.csv`, `val.csv`, `test_news.csv`, `articles_eval.csv`) terbentuk dengan kolom `raw_text` tetap utuh.

---

### PR 6 — `T18`: EDA Dataset Berita, Impor Tersaring `kamus-alay`, Poles Stopword & Datasheet
- **Branch**: `feat/j2-t18-eda-lexicon-datasheet`
- **File Target**:
  - `ml/notebooks/01_eda_news_dataset.ipynb` *(baru)* — analisis eksploratif lengkap (distribusi kelas per portal & kategori, panjang kalimat, top unigram/bigram/trigram per kelas, deteksi boilerplate sisa)
  - `backend/app/nlp/resources/slang_dict.json` *(update)* — impor tersaring **Colloquial Indonesian Lexicon (`nasalsabila/kamus-alay`, Salsabila dkk., 2018)** dengan penyaringan ketat agar kata baku berita formal tidak salah diubah
  - `backend/app/nlp/resources/stopwords_news.txt` *(update)* — tambah kata boilerplate/domain berita hasil temuan EDA
  - `docs/datasheet.md` *(baru)* — **Datasheet for Dataset** lengkap untuk penilaian MK NLP (sumber, lisensi, sampling bertingkat, panduan anotasi, hasil Kappa, distribusi split, keterbatasan)
  - `backend/tests/unit/test_nlp_and_language.py` *(update)* — pastikan kata baku berita tidak rusak oleh `slang_dict.json` dan coverage `nlp/` ≥ 85%

- **Kriteria Selesai (DoD)**:
  - Notebook EDA berjalan bersih dari awal hingga akhir; `docs/datasheet.md` lengkap; seluruh tes `nlp/` hijau.

---

### PR 7 — `T19`: Eksperimen SVM (E1–E5), 3 Baseline, McNemar, `model.joblib` & `SvmSentimentPredictor`
- **Branch**: `feat/j3-t19-svm-experiments-and-predictor`
- **File Target**:
  - `ml/notebooks/02_svm_experiments_E1_E5.ipynb` *(baru)* — 5 eksperimen ilmiah (E1 kernel Linear/RBF/Poly, E2 TF-IDF Word/Char + InSet `ml/data/lexicon/`, E3 ablasi Sastrawi & negasi, E4 domain adaptation SmSA + Berita + `sample_weight`, E5 kalibrasi `sigmoid`/`isotonic` + agregator AG-1..AG-5) + 3 baseline (**InSet**, **Multinomial NB**, **Logistic Regression**) + uji **McNemar** + 95% bootstrap CI
  - `ml/train_svm.py` *(baru)* — skrip reproduksibel untuk melatih konfigurasi pemenang dan mengekspor bundel model
  - `backend/artifacts/svm/model.joblib` *(baru, ≤ 25 MB)* — bundel sesuai kontrak `TRD §8.4` (`pipeline`, `word_coef_matrix`, `word_feature_names`, `aggregation_params`, `article_confidence_calibrator`)
  - `backend/artifacts/svm/metadata.json` *(baru)* — versi model, checksum `sha256`, tanggal training, metrik test set berita (`f1_macro`, `ci_95`, `ece`, `brier`), dan hyperparameter
  - `backend/app/ml/svm_predictor.py` *(baru)* — implementasi `SvmSentimentPredictor` (K5 kontribusi koefisien linear + K6 rata-rata margin `decision_function` seluruh fold)
  - `backend/app/core/config.py` & `backend/app/ml/loader.py` *(update)* — ubah default `MODEL_BACKEND` menjadi `"svm"` (CI/test tetap dapat mengatur `MODEL_BACKEND=svm` atau `dummy` lewat env)
  - `backend/tests/unit/test_svm_predictor.py` *(baru)* — uji integritas SHA-256, prediksi 3 kelas, K5 `top_terms`, K6 `margins`, latensi < 100 ms/artikel, dan RAM < 200 MB

- **Langkah Penutup Manual Setelah PR `T19` Merge**:
  - Ubah env `MODEL_BACKEND` dari `dummy` menjadi `svm` di `backend/.env` lokal dan di Dashboard Render (`Environment` → `MODEL_BACKEND=svm` → `Save Changes`), lalu verifikasi `GET https://kabarindong-api.onrender.com/v1/health` menampilkan `"model_backend":"svm"`.

---

## 5. Perintah Verifikasi Wajib & Pola Merge per PR

### Verifikasi Backend (PR `T20`, `T21`, `T23`, `T18`, `T19`)
```powershell
cd backend
uv run ruff check app tests
uv run mypy app
uv run pytest --cov=app --cov-fail-under=75
```

### Verifikasi Frontend (PR `T17`, `T22`)
```powershell
cd frontend
pnpm run lint
pnpm run typecheck
pnpm run build
```

### Pola Git & Merge (Wajib untuk Setiap PR)
```powershell
git checkout main
git pull origin main
git checkout -b <nama-branch-tugas>
# ... kerjakan & jalankan verifikasi lokal ...
git push -u origin <nama-branch-tugas>
gh pr create --base main --head <nama-branch-tugas> --title "<judul>" --body "<ringkasan>"
# Tunggu SEMUA check CI GitHub Actions hijau
gh pr merge <nomor-pr> --squash --delete-branch --admin
```

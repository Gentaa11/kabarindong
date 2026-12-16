"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  ArrowRight,
  BookOpen,
  Check,
  CheckCircle2,
  Clock,
  Code2,
  Copy,
  ExternalLink,
  KeyRound,
  Loader2,
  Plus,
  Trash2,
  XCircle,
} from "lucide-react";
import { useAuth } from "@/hooks/useAuth";
import {
  ApiProblemError,
  createPartnerApiKey,
  getApiBaseUrl,
  getMyPartnerApplication,
  listPartnerApiKeys,
  listPlans,
  revokePartnerApiKey,
  submitPartnerApplication,
} from "@/lib/apiClient";
import type {
  ApiKeyMetadata,
  OrganizationResponse,
  OrganizationStatus,
  PlanItem,
} from "@/lib/types";

function formatDateTimeId(iso: string | null | undefined): string {
  if (!iso) return "-";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return new Intl.DateTimeFormat("id-ID", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

function OrgStatusBadge({ status }: { status: OrganizationStatus }) {
  switch (status) {
    case "APPROVED":
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full bg-sentiment-positive/10 px-3 py-1 text-xs font-medium text-sentiment-positive">
          <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
          Disetujui (Aktif)
        </span>
      );
    case "PENDING":
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full bg-blush-peach px-3 py-1 text-xs font-medium text-sienna-brown">
          <Clock className="h-3.5 w-3.5" aria-hidden="true" />
          Menunggu Persetujuan Admin
        </span>
      );
    case "REJECTED":
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full bg-sentiment-negative/10 px-3 py-1 text-xs font-medium text-sentiment-negative">
          <XCircle className="h-3.5 w-3.5" aria-hidden="true" />
          Ditolak
        </span>
      );
    case "SUSPENDED":
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full bg-sentiment-neutral/15 px-3 py-1 text-xs font-medium text-sentiment-neutral">
          <AlertCircle className="h-3.5 w-3.5" aria-hidden="true" />
          Ditangguhkan
        </span>
      );
  }
}

export default function DeveloperPage() {
  const { user, loading: authLoading, refreshProfile } = useAuth();
  const apiBaseUrl = getApiBaseUrl();

  const [org, setOrg] = useState<OrganizationResponse | null>(null);
  const [keys, setKeys] = useState<ApiKeyMetadata[]>([]);
  const [apiPlans, setApiPlans] = useState<PlanItem[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Application form state
  const [appName, setAppName] = useState("");
  const [appWebsite, setAppWebsite] = useState("");
  const [appUseCase, setAppUseCase] = useState("");
  const [appContactEmail, setAppContactEmail] = useState("");
  const [appPlanCode, setAppPlanCode] = useState("api_sandbox");
  const [submittingApp, setSubmittingApp] = useState(false);

  // Create API key state
  const [keyLabel, setKeyLabel] = useState("");
  const [keyEnv, setKeyEnv] = useState<"test" | "live">("test");
  const [creatingKey, setCreatingKey] = useState(false);
  const [newRawKey, setNewRawKey] = useState<string | null>(null);
  const [copiedKey, setCopiedKey] = useState(false);
  const [revokingId, setRevokingId] = useState<string | null>(null);

  const loadPartnerData = useCallback(async () => {
    if (!user) {
      setOrg(null);
      setKeys([]);
      setLoading(false);
      return;
    }
    setLoading(true);
    setErrorMsg(null);
    try {
      const plansRes = await listPlans("api");
      setApiPlans(plansRes.items.filter((p) => p.is_active));
    } catch {
      setApiPlans([]);
    }

    try {
      const myOrg = await getMyPartnerApplication();
      setOrg(myOrg);
      if (myOrg.status === "APPROVED") {
        const keysRes = await listPartnerApiKeys();
        setKeys(keysRes.items);
      } else {
        setKeys([]);
      }
    } catch (err) {
      if (err instanceof ApiProblemError && err.status === 404) {
        setOrg(null);
        setKeys([]);
      } else if (err instanceof ApiProblemError) {
        setErrorMsg(err.detail);
      } else {
        setErrorMsg("Gagal memuat status Partner API Anda.");
      }
    } finally {
      setLoading(false);
    }
  }, [user]);

  useEffect(() => {
    if (user?.email && !appContactEmail) {
      setAppContactEmail(user.email);
    }
  }, [user, appContactEmail]);

  useEffect(() => {
    if (!authLoading) {
      void loadPartnerData();
    }
  }, [authLoading, loadPartnerData]);

  const handleSubmitApplication = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmittingApp(true);
    setErrorMsg(null);
    try {
      const created = await submitPartnerApplication({
        name: appName.trim(),
        website: appWebsite.trim() || null,
        use_case: appUseCase.trim(),
        contact_email: appContactEmail.trim(),
        requested_plan_code: appPlanCode || null,
      });
      setOrg(created);
      void refreshProfile();
    } catch (err) {
      if (err instanceof ApiProblemError) {
        setErrorMsg(err.detail);
      } else {
        setErrorMsg("Gagal mengirim pengajuan Partner API.");
      }
    } finally {
      setSubmittingApp(false);
    }
  };

  const handleCreateKey = async (e: React.FormEvent) => {
    e.preventDefault();
    if (keyLabel.trim().length < 2) {
      setErrorMsg("Label API key minimal 2 karakter.");
      return;
    }
    setCreatingKey(true);
    setErrorMsg(null);
    try {
      const created = await createPartnerApiKey({
        label: keyLabel.trim(),
        environment: keyEnv,
      });
      setNewRawKey(created.raw_key);
      setCopiedKey(false);
      setKeyLabel("");
      setKeys((prev) => [
        {
          id: created.id,
          label: created.label,
          environment: created.environment,
          key_prefix: created.key_prefix,
          created_at: created.created_at,
          revoked_at: created.revoked_at,
          last_used_at: created.last_used_at,
        },
        ...prev,
      ]);
    } catch (err) {
      if (err instanceof ApiProblemError) {
        setErrorMsg(err.detail);
      } else {
        setErrorMsg("Gagal menerbitkan API key baru.");
      }
    } finally {
      setCreatingKey(false);
    }
  };

  const handleCopyRawKey = async () => {
    if (!newRawKey) return;
    try {
      await navigator.clipboard.writeText(newRawKey);
      setCopiedKey(true);
    } catch {
      setCopiedKey(false);
    }
  };

  const handleRevokeKey = async (keyId: string) => {
    setRevokingId(keyId);
    setErrorMsg(null);
    try {
      const updated = await revokePartnerApiKey(keyId);
      setKeys((prev) => prev.map((item) => (item.id === keyId ? updated : item)));
    } catch (err) {
      if (err instanceof ApiProblemError) {
        setErrorMsg(err.detail);
      } else {
        setErrorMsg("Gagal mencabut API key.");
      }
    } finally {
      setRevokingId(null);
    }
  };

  const quotaRemaining = org ? Math.max(0, org.api_quota_total - org.api_quota_used) : 0;

  return (
    <div className="mx-auto max-w-[1200px] px-5 pb-24 pt-12 sm:px-8 sm:pt-16">
      {/* Header */}
      <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div className="max-w-3xl">
          <p className="text-sm text-ash-gray">Partner REST API (/v1) &middot; OpenAPI 3.1</p>
          <h1 className="font-editorial mt-2 text-[40px] leading-[1.18] tracking-[-0.015em] text-ink-black sm:text-[52px]">
            Konsol Developer &amp; Mitra API
          </h1>
          <p className="mt-2 text-[16px] leading-[1.5] text-slate-gray">
            Integrasikan analisis sentimen berita K1–K8 ke sistem humas, media monitoring, atau
            riset Anda menggunakan header <code>X-API-Key</code>.
          </p>
        </div>

        <div className="flex flex-wrap gap-2.5">
          <a
            href={`${apiBaseUrl}/docs`}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 rounded-full border border-ink-black px-4 py-2 text-sm text-ink-black hover:bg-fog-white transition"
          >
            <BookOpen className="h-4 w-4" aria-hidden="true" />
            Swagger UI
            <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
          </a>
          <a
            href={`${apiBaseUrl}/redoc`}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 rounded-full border border-ink-black px-4 py-2 text-sm text-ink-black hover:bg-fog-white transition"
          >
            <Code2 className="h-4 w-4" aria-hidden="true" />
            ReDoc
            <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
          </a>
        </div>
      </header>

      {errorMsg && (
        <div
          role="alert"
          className="mt-8 flex items-start justify-between gap-4 rounded-[20px] border border-sentiment-negative/30 bg-paper-white px-5 py-4 text-[15px] text-ink-black"
        >
          <div className="flex items-start gap-2.5">
            <AlertCircle
              className="mt-0.5 h-5 w-5 shrink-0 text-sentiment-negative"
              aria-hidden="true"
            />
            <span>{errorMsg}</span>
          </div>
          <button
            type="button"
            onClick={() => setErrorMsg(null)}
            className="shrink-0 rounded-full border border-ink-black px-4 py-1 text-sm cursor-pointer"
          >
            Tutup
          </button>
        </div>
      )}

      {/* Modal 1x Tampil untuk Raw API Key */}
      {newRawKey && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="modal-key-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-ink-black/50 p-4"
        >
          <div className="w-full max-w-lg rounded-[24px] bg-paper-white p-6 shadow-artifact sm:p-8">
            <div className="flex items-center gap-2.5 text-ink-black">
              <KeyRound className="h-5 w-5" aria-hidden="true" />
              <h2 id="modal-key-title" className="text-[20px] font-medium">
                Salin API Key Anda Sekarang
              </h2>
            </div>
            <p className="mt-2 text-sm leading-relaxed text-slate-gray">
              Demi keamanan, nilai kunci mentah ini <strong className="text-ink-black">hanya ditampilkan tepat satu kali</strong>{" "}
              dan tidak dapat dilihat lagi setelah jendela ini ditutup (kami hanya menyimpan hash SHA-256).
            </p>

            <div className="mt-5 rounded-[16px] border border-hairline bg-mist-gray p-4">
              <code className="block break-all font-mono text-sm text-ink-black">{newRawKey}</code>
            </div>

            <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
              <button
                type="button"
                onClick={() => void handleCopyRawKey()}
                className="inline-flex items-center gap-2 rounded-full bg-ink-black px-5 py-2.5 text-sm text-paper-white hover:opacity-90 transition cursor-pointer"
              >
                {copiedKey ? (
                  <>
                    <Check className="h-4 w-4" aria-hidden="true" />
                    API Key Tersalin!
                  </>
                ) : (
                  <>
                    <Copy className="h-4 w-4" aria-hidden="true" />
                    Salin API Key
                  </>
                )}
              </button>

              <button
                type="button"
                onClick={() => setNewRawKey(null)}
                className="inline-flex items-center rounded-full border border-ink-black px-5 py-2.5 text-sm text-ink-black hover:bg-fog-white transition cursor-pointer"
              >
                Saya Sudah Menyimpannya
              </button>
            </div>
          </div>
        </div>
      )}

      {authLoading || loading ? (
        <div className="mt-12 flex items-center justify-center gap-3 rounded-[24px] bg-mist-gray p-12 text-slate-gray">
          <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />
          <span>Memuat konsol Partner API...</span>
        </div>
      ) : !user ? (
        <div className="mt-12 rounded-[24px] bg-mist-gray p-10 text-center">
          <Code2 className="mx-auto h-8 w-8 text-slate-gray" aria-hidden="true" />
          <h2 className="mt-4 text-[20px] font-medium text-ink-black">
            Masuk untuk mengajukan atau mengelola Partner API
          </h2>
          <p className="mt-2 text-[15px] text-slate-gray">
            Akses Partner API bersifat <em>by approval</em> admin. Masuk terlebih dahulu untuk
            mengisi formulir pengajuan organisasi.
          </p>
          <Link
            href="/login/"
            className="mt-6 inline-flex items-center gap-2 rounded-full bg-ink-black px-6 py-3 text-[15px] text-paper-white hover:opacity-90 transition"
          >
            Masuk / Daftar
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>
      ) : !org ? (
        /* Form Pengajuan Mitra API */
        <section className="mt-10 max-w-2xl rounded-[24px] bg-mist-gray p-6 sm:p-8">
          <p className="text-sm text-ash-gray">Pendaftaran Mitra B2B &middot; By Approval</p>
          <h2 className="mt-1 text-[24px] font-medium text-ink-black">
            Ajukan Akses Partner API
          </h2>
          <p className="mt-2 text-[15px] leading-relaxed text-slate-gray">
            Lengkapi data organisasi atau proyek Anda. Setelah disetujui admin, Anda dapat
            menerbitkan <code>X-API-Key</code> langsung di halaman ini.
          </p>

          <form onSubmit={handleSubmitApplication} className="mt-6 space-y-4">
            <div>
              <label htmlFor="org-name" className="block text-sm font-medium text-ink-black">
                Nama Organisasi / Tim / Proyek <span className="text-sentiment-negative">*</span>
              </label>
              <input
                id="org-name"
                type="text"
                required
                minLength={2}
                maxLength={150}
                value={appName}
                onChange={(e) => setAppName(e.target.value)}
                placeholder="Contoh: Humas Universitas / Tim Riset Komunikasi"
                className="mt-1.5 w-full rounded-[16px] border border-hairline bg-paper-white px-4 py-3 text-[15px] text-ink-black placeholder:text-smoke-gray focus:border-ink-black focus:outline-none"
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="org-email" className="block text-sm font-medium text-ink-black">
                  Email Kontak PIC <span className="text-sentiment-negative">*</span>
                </label>
                <input
                  id="org-email"
                  type="email"
                  required
                  value={appContactEmail}
                  onChange={(e) => setAppContactEmail(e.target.value)}
                  className="mt-1.5 w-full rounded-[16px] border border-hairline bg-paper-white px-4 py-3 text-[15px] text-ink-black focus:border-ink-black focus:outline-none"
                />
              </div>

              <div>
                <label htmlFor="org-website" className="block text-sm font-medium text-ink-black">
                  Website / Portal (Opsional)
                </label>
                <input
                  id="org-website"
                  type="text"
                  maxLength={300}
                  value={appWebsite}
                  onChange={(e) => setAppWebsite(e.target.value)}
                  placeholder="https://kampus.ac.id"
                  className="mt-1.5 w-full rounded-[16px] border border-hairline bg-paper-white px-4 py-3 text-[15px] text-ink-black placeholder:text-smoke-gray focus:border-ink-black focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label htmlFor="org-plan" className="block text-sm font-medium text-ink-black">
                Paket API yang Diajukan
              </label>
              <select
                id="org-plan"
                value={appPlanCode}
                onChange={(e) => setAppPlanCode(e.target.value)}
                className="mt-1.5 w-full rounded-[16px] border border-hairline bg-paper-white px-4 py-3 text-[15px] text-ink-black focus:border-ink-black focus:outline-none"
              >
                {apiPlans.length > 0 ? (
                  apiPlans.map((p) => (
                    <option key={p.id} value={p.code}>
                      {p.name} — {p.credits_or_quota.toLocaleString("id-ID")} req /{" "}
                      {p.validity_days ?? 30} hari (Rp{p.price_idr.toLocaleString("id-ID")})
                    </option>
                  ))
                ) : (
                  <>
                    <option value="api_sandbox">API Sandbox — 100 req/bulan (Rp0)</option>
                    <option value="api_basic_2000">API Basic — 2.000 req/bulan (Rp149.000)</option>
                  </>
                )}
              </select>
            </div>

            <div>
              <label htmlFor="org-usecase" className="block text-sm font-medium text-ink-black">
                Ringkasan Penggunaan (Use Case) <span className="text-sentiment-negative">*</span>
              </label>
              <textarea
                id="org-usecase"
                rows={4}
                required
                minLength={10}
                maxLength={1000}
                value={appUseCase}
                onChange={(e) => setAppUseCase(e.target.value)}
                placeholder="Jelaskan secara singkat bagaimana organisasi Anda akan memanfaatkan REST API Kabarindong..."
                className="mt-1.5 w-full rounded-[16px] border border-hairline bg-paper-white px-4 py-3 text-[15px] text-ink-black placeholder:text-smoke-gray focus:border-ink-black focus:outline-none"
              />
            </div>

            <button
              type="submit"
              disabled={submittingApp}
              className="inline-flex items-center gap-2 rounded-full bg-ink-black px-6 py-3 text-[15px] text-paper-white hover:opacity-90 transition disabled:opacity-50 cursor-pointer"
            >
              {submittingApp ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                  Mengirim Pengajuan...
                </>
              ) : (
                <>
                  Kirim Pengajuan Mitra API
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </>
              )}
            </button>
          </form>
        </section>
      ) : (
        /* Status Organisasi & Manajemen API Key */
        <div className="mt-10 space-y-6">
          {/* Kartu Ringkasan Organisasi */}
          <section className="rounded-[24px] bg-mist-gray p-6 sm:p-8">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <p className="text-xs uppercase tracking-wider text-ash-gray">Organisasi Mitra</p>
                <h2 className="mt-1 text-[26px] font-medium text-ink-black">{org.name}</h2>
                <p className="mt-1 text-xs text-slate-gray">
                  Terdaftar: {formatDateTimeId(org.created_at)}
                </p>
              </div>
              <OrgStatusBadge status={org.status} />
            </div>

            {org.status === "PENDING" && (
              <p className="mt-4 text-[15px] text-slate-gray">
                Pengajuan Anda sedang ditinjau oleh admin Kabarindong. Setelah disetujui, Anda
                dapat langsung menerbitkan <code>X-API-Key</code> di halaman ini.
              </p>
            )}

            {org.status === "REJECTED" && (
              <p className="mt-4 text-[15px] text-sentiment-negative">
                Alasan penolakan: <strong>{org.rejection_reason || "Belum memenuhi kriteria."}</strong>
              </p>
            )}

            {org.status === "APPROVED" && (
              <div className="mt-6 grid gap-4 sm:grid-cols-3">
                <div className="rounded-[20px] bg-paper-white p-4 border border-hairline">
                  <p className="text-xs text-ash-gray">Sisa Kuota API</p>
                  <p className="mt-1 text-[28px] font-medium text-ink-black">
                    {quotaRemaining.toLocaleString("id-ID")}
                  </p>
                  <p className="text-xs text-slate-gray">
                    Terpakai {org.api_quota_used.toLocaleString("id-ID")} dari{" "}
                    {org.api_quota_total.toLocaleString("id-ID")}
                  </p>
                </div>

                <div className="rounded-[20px] bg-paper-white p-4 border border-hairline">
                  <p className="text-xs text-ash-gray">Rate Limit</p>
                  <p className="mt-1 text-[28px] font-medium text-ink-black">
                    {org.rate_limit_per_minute}
                  </p>
                  <p className="text-xs text-slate-gray">permintaan / menit</p>
                </div>

                <div className="rounded-[20px] bg-paper-white p-4 border border-hairline">
                  <p className="text-xs text-ash-gray">Masa Aktif Kuota</p>
                  <p className="mt-1 text-[18px] font-medium text-ink-black">
                    {formatDateTimeId(org.quota_expires_at)}
                  </p>
                  <p className="text-xs text-slate-gray">Header autentikasi: X-API-Key</p>
                </div>
              </div>
            )}
          </section>

          {/* Manajemen API Key (Hanya saat APPROVED) */}
          {org.status === "APPROVED" && (
            <>
              <section className="rounded-[24px] border border-hairline bg-paper-white p-6 sm:p-8">
                <h2 className="text-[20px] font-medium text-ink-black">Terbitkan API Key Baru</h2>
                <p className="mt-1 text-sm text-slate-gray">
                  Kunci <code>sk_test_...</code> atau <code>sk_live_...</code> hanya ditampilkan
                  sekali saat dibuat.
                </p>

                <form
                  onSubmit={handleCreateKey}
                  className="mt-5 flex flex-col gap-3 sm:flex-row sm:items-end"
                >
                  <div className="flex-1">
                    <label htmlFor="key-label" className="block text-sm font-medium text-ink-black">
                      Label Kunci
                    </label>
                    <input
                      id="key-label"
                      type="text"
                      required
                      minLength={2}
                      maxLength={80}
                      value={keyLabel}
                      onChange={(e) => setKeyLabel(e.target.value)}
                      placeholder="Contoh: Dashboard Monitoring Kampus"
                      className="mt-1.5 w-full rounded-[16px] border border-hairline bg-paper-white px-4 py-2.5 text-[15px] text-ink-black placeholder:text-smoke-gray focus:border-ink-black focus:outline-none"
                    />
                  </div>

                  <div className="sm:w-40">
                    <label htmlFor="key-env" className="block text-sm font-medium text-ink-black">
                      Lingkungan
                    </label>
                    <select
                      id="key-env"
                      value={keyEnv}
                      onChange={(e) => setKeyEnv(e.target.value as "test" | "live")}
                      className="mt-1.5 w-full rounded-[16px] border border-hairline bg-paper-white px-4 py-2.5 text-[15px] text-ink-black focus:border-ink-black focus:outline-none"
                    >
                      <option value="test">test (sk_test_)</option>
                      <option value="live">live (sk_live_)</option>
                    </select>
                  </div>

                  <button
                    type="submit"
                    disabled={creatingKey}
                    className="inline-flex items-center justify-center gap-2 rounded-full bg-ink-black px-5 py-2.5 text-sm text-paper-white hover:opacity-90 transition disabled:opacity-50 cursor-pointer"
                  >
                    {creatingKey ? (
                      <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                    ) : (
                      <Plus className="h-4 w-4" aria-hidden="true" />
                    )}
                    Buat API Key
                  </button>
                </form>

                {/* Daftar API Keys */}
                <div className="mt-8">
                  <h3 className="text-sm font-medium uppercase tracking-wider text-ash-gray">
                    Daftar API Key Organisasi ({keys.length})
                  </h3>

                  {keys.length === 0 ? (
                    <p className="mt-4 rounded-[16px] bg-fog-white p-5 text-sm text-slate-gray">
                      Belum ada API key yang diterbitkan. Buat kunci pertama Anda di formulir atas.
                    </p>
                  ) : (
                    <div className="mt-4 space-y-3">
                      {keys.map((k) => {
                        const isRevoked = Boolean(k.revoked_at);
                        return (
                          <div
                            key={k.id}
                            className="flex flex-col justify-between gap-3 rounded-[16px] border border-hairline bg-fog-white p-4 sm:flex-row sm:items-center"
                          >
                            <div>
                              <div className="flex flex-wrap items-center gap-2">
                                <span className="font-medium text-ink-black">{k.label}</span>
                                <code className="rounded-full bg-mist-gray px-2.5 py-0.5 text-xs text-ink-black">
                                  {k.key_prefix}...
                                </code>
                                <span className="rounded-full border border-hairline bg-paper-white px-2.5 py-0.5 text-xs text-slate-gray">
                                  {k.environment}
                                </span>
                                {isRevoked && (
                                  <span className="rounded-full bg-sentiment-negative/10 px-2.5 py-0.5 text-xs font-medium text-sentiment-negative">
                                    Dicabut
                                  </span>
                                )}
                              </div>
                              <p className="mt-1 text-xs text-slate-gray">
                                Dibuat: {formatDateTimeId(k.created_at)} &middot; Terakhir dipakai:{" "}
                                {formatDateTimeId(k.last_used_at)}
                              </p>
                            </div>

                            {!isRevoked && (
                              <button
                                type="button"
                                disabled={revokingId === k.id}
                                onClick={() => void handleRevokeKey(k.id)}
                                className="inline-flex shrink-0 items-center gap-1.5 rounded-full border border-sentiment-negative/40 px-4 py-1.5 text-xs font-medium text-sentiment-negative hover:bg-sentiment-negative/10 transition disabled:opacity-50 cursor-pointer"
                              >
                                {revokingId === k.id ? (
                                  <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                                ) : (
                                  <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                                )}
                                Cabut Key
                              </button>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              </section>

              {/* Contoh Singkat Pemanggilan API */}
              <section className="rounded-[24px] bg-mist-gray p-6 sm:p-8">
                <h2 className="text-[18px] font-medium text-ink-black">
                  Contoh Pemanggilan Cepat (cURL)
                </h2>
                <pre className="mt-3 overflow-x-auto rounded-[16px] bg-ink-black p-4 font-mono text-xs leading-relaxed text-paper-white">
{`curl -X POST "${apiBaseUrl}/v1/analyses" \\
  -H "Content-Type: application/json" \\
  -H "X-API-Key: sk_test_KUNCI_ANDA" \\
  -d '{"url": "https://news.detik.com/berita/..."}'`}
                </pre>
              </section>
            </>
          )}
        </div>
      )}
    </div>
  );
}

"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, FileText, Globe, Loader2, ShieldCheck, Sparkles } from "lucide-react";
import { ErrorBannerWithFallback } from "@/components/ErrorBannerWithFallback";
import { useAuth } from "@/hooks/useAuth";
import {
  ApiProblemError,
  createTextAnalysis,
  createUrlAnalysis,
} from "@/lib/apiClient";
import type { ProblemDetails } from "@/lib/types";

type InputTab = "url" | "text";

const MIN_WORDS = 100;
const MAX_WORDS = 10_000;
const MAX_URL_LENGTH = 2048;

const CLIENT_BLOCKED_DOMAINS = [
  "facebook.com",
  "instagram.com",
  "twitter.com",
  "x.com",
  "tiktok.com",
  "youtube.com",
  "youtu.be",
  "tokopedia.com",
  "shopee.co.id",
  "bukalapak.com",
  "lazada.co.id",
];

function countWords(text: string): number {
  const trimmed = text.trim();
  if (!trimmed) return 0;
  return trimmed.split(/\s+/).length;
}

function toProblemDetails(err: unknown, instance: string): ProblemDetails {
  if (err instanceof ApiProblemError) {
    return {
      type: `https://kabarindong.docs/errors/${err.code.toLowerCase().replace(/_/g, "-")}`,
      title: err.title,
      status: err.status,
      detail: err.detail,
      instance: err.instance || instance,
      code: err.code,
      credit_charged: err.creditCharged,
      request_id: err.requestId,
    };
  }
  return {
    type: "https://kabarindong.docs/errors/internal-error",
    title: "Gagal memproses analisis",
    status: 500,
    detail: "Terjadi gangguan sementara saat menghubungi server. Silakan coba lagi.",
    instance,
    code: "INTERNAL_ERROR",
    credit_charged: false,
    request_id: "req_client_error",
  };
}

function validateUrlOnClient(raw: string): ProblemDetails | null {
  const trimmed = raw.trim();
  if (!trimmed || trimmed.length < 4 || trimmed.length > MAX_URL_LENGTH || /\s/.test(trimmed)) {
    return {
      type: "https://kabarindong.docs/errors/invalid-url-format",
      title: "Format URL tidak valid",
      status: 422,
      detail: "Format URL tidak valid. Pastikan tautan artikel berita lengkap dan tanpa spasi.",
      instance: "/v1/analyses",
      code: "INVALID_URL_FORMAT",
      credit_charged: false,
      request_id: "req_client_check",
    };
  }

  const withScheme = /^[a-zA-Z][a-zA-Z0-9+.-]*:/.test(trimmed)
    ? trimmed
    : `https://${trimmed}`;

  let parsed: URL;
  try {
    parsed = new URL(withScheme);
  } catch {
    return {
      type: "https://kabarindong.docs/errors/invalid-url-format",
      title: "Format URL tidak valid",
      status: 422,
      detail: "Tautan tidak dapat dibaca sebagai alamat web yang valid.",
      instance: "/v1/analyses",
      code: "INVALID_URL_FORMAT",
      credit_charged: false,
      request_id: "req_client_check",
    };
  }

  if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
    return {
      type: "https://kabarindong.docs/errors/unsupported-scheme",
      title: "Skema URL tidak didukung",
      status: 422,
      detail: "Hanya tautan http atau https pada port standar (80/443) yang didukung.",
      instance: "/v1/analyses",
      code: "UNSUPPORTED_SCHEME",
      credit_charged: false,
      request_id: "req_client_check",
    };
  }

  const host = parsed.hostname.toLowerCase();
  if (
    host === "localhost" ||
    host === "127.0.0.1" ||
    host === "0.0.0.0" ||
    host.startsWith("10.") ||
    host.startsWith("192.168.") ||
    host.startsWith("169.254.") ||
    !host.includes(".")
  ) {
    return {
      type: "https://kabarindong.docs/errors/private-address",
      title: "Alamat tujuan tidak diizinkan",
      status: 422,
      detail: "Alamat lokal atau jaringan privat tidak diizinkan demi keamanan sistem.",
      instance: "/v1/analyses",
      code: "PRIVATE_ADDRESS",
      credit_charged: false,
      request_id: "req_client_check",
    };
  }

  const blocked = CLIENT_BLOCKED_DOMAINS.some(
    (domain) => host === domain || host.endsWith(`.${domain}`)
  );
  if (blocked) {
    return {
      type: "https://kabarindong.docs/errors/blocked-domain",
      title: "Domain bukan portal berita",
      status: 422,
      detail:
        "Situs media sosial, video, atau marketplace tidak didukung. Gunakan tautan portal berita atau tab Input Teks Manual.",
      instance: "/v1/analyses",
      code: "BLOCKED_DOMAIN",
      credit_charged: false,
      request_id: "req_client_check",
    };
  }

  return null;
}

export default function HomePage() {
  const router = useRouter();
  const { user, profile, refreshProfile } = useAuth();

  const [activeTab, setActiveTab] = useState<InputTab>("url");
  const [urlInput, setUrlInput] = useState("");
  const [titleInput, setTitleInput] = useState("");
  const [contentInput, setContentInput] = useState("");
  const [portalInput, setPortalInput] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [problem, setProblem] = useState<ProblemDetails | null>(null);

  const wordCount = useMemo(() => countWords(contentInput), [contentInput]);
  const wordCountValid = wordCount >= MIN_WORDS && wordCount <= MAX_WORDS;

  const ensureLoggedIn = (instance: string): boolean => {
    if (user) return true;
    setProblem({
      type: "https://kabarindong.docs/errors/unauthorized",
      title: "Silakan masuk terlebih dahulu",
      status: 401,
      detail:
        "Masuk atau daftar untuk mendapatkan 3 kredit gratis dan mulai menganalisis berita.",
      instance,
      code: "UNAUTHORIZED",
      credit_charged: false,
      request_id: "req_client_auth",
    });
    return false;
  };

  const handleSubmitUrl = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!ensureLoggedIn("/v1/analyses")) return;

    const validationProblem = validateUrlOnClient(urlInput);
    if (validationProblem) {
      setProblem(validationProblem);
      return;
    }

    setProblem(null);
    setSubmitting(true);
    try {
      const result = await createUrlAnalysis({ url: urlInput.trim() });
      void refreshProfile();
      router.push(`/analyses/detail/?id=${encodeURIComponent(result.id)}`);
    } catch (err) {
      setProblem(toProblemDetails(err, "/v1/analyses"));
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmitText = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!ensureLoggedIn("/v1/analyses/text")) return;

    if (titleInput.trim().length < 5) {
      setProblem({
        type: "https://kabarindong.docs/errors/validation-error",
        title: "Judul berita terlalu pendek",
        status: 422,
        detail: "Masukkan judul artikel berita minimal 5 karakter.",
        instance: "/v1/analyses/text",
        code: "VALIDATION_ERROR",
        credit_charged: false,
        request_id: "req_client_check",
      });
      return;
    }
    if (wordCount < MIN_WORDS) {
      setProblem({
        type: "https://kabarindong.docs/errors/content-too-short",
        title: "Isi artikel terlalu pendek",
        status: 422,
        detail: `Ditemukan ${wordCount} kata. Minimal ${MIN_WORDS} kata diperlukan agar analisis sentimen artikel akurat.`,
        instance: "/v1/analyses/text",
        code: "CONTENT_TOO_SHORT",
        credit_charged: false,
        request_id: "req_client_check",
      });
      return;
    }
    if (wordCount > MAX_WORDS) {
      setProblem({
        type: "https://kabarindong.docs/errors/validation-error",
        title: "Isi artikel melebihi batas",
        status: 422,
        detail: `Ditemukan ${wordCount.toLocaleString("id-ID")} kata. Maksimum yang didukung adalah ${MAX_WORDS.toLocaleString("id-ID")} kata.`,
        instance: "/v1/analyses/text",
        code: "VALIDATION_ERROR",
        credit_charged: false,
        request_id: "req_client_check",
      });
      return;
    }

    setProblem(null);
    setSubmitting(true);
    try {
      const result = await createTextAnalysis({
        title: titleInput.trim(),
        content: contentInput.trim(),
        portal: portalInput.trim() || null,
      });
      void refreshProfile();
      router.push(`/analyses/detail/?id=${encodeURIComponent(result.id)}`);
    } catch (err) {
      setProblem(toProblemDetails(err, "/v1/analyses/text"));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-[1200px] px-5 pb-24 pt-10 sm:px-8 sm:pt-16">
      {/* Editorial Hero */}
      <section className="max-w-3xl">
        <p className="text-sm text-ash-gray">
          Analisis Sentimen Berita Online Bahasa Indonesia
        </p>
        <h1 className="font-editorial mt-3 text-[42px] leading-[1.18] tracking-[-0.015em] text-ink-black sm:text-[64px] sm:leading-[1.14]">
          Baca nada berita secara <em className="italic">jernih</em> dan terukur.
        </h1>
        <p className="mt-5 max-w-2xl text-[17px] leading-[1.48] text-slate-gray">
          Tempel tautan atau teks artikel berita Bahasa Indonesia untuk melihat kesimpulan
          polaritas peristiwa, alur sentimen per kalimat, kata pemicu utama, dan distribusi
          leksikal (K1–K8).
        </p>
      </section>

      {/* Form Composer 2 Tab (URL & Input Teks Manual) */}
      <section aria-label="Form analisis artikel berita" className="mt-10 max-w-3xl">
        <div className="rounded-[24px] bg-mist-gray p-4 sm:p-6">
          {/* Tab Switcher */}
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-2" role="tablist">
              <button
                type="button"
                role="tab"
                disabled={submitting}
                aria-selected={activeTab === "url"}
                onClick={() => {
                  setActiveTab("url");
                  setProblem(null);
                }}
                className={`inline-flex items-center gap-2 rounded-full px-5 py-2.5 text-[15px] transition cursor-pointer disabled:opacity-60 ${
                  activeTab === "url"
                    ? "bg-ink-black text-paper-white"
                    : "bg-paper-white text-ink-black hover:bg-fog-white"
                }`}
              >
                <Globe className="h-4 w-4" aria-hidden="true" />
                Analisis URL
              </button>

              <button
                type="button"
                role="tab"
                disabled={submitting}
                aria-selected={activeTab === "text"}
                onClick={() => {
                  setActiveTab("text");
                  setProblem(null);
                }}
                className={`inline-flex items-center gap-2 rounded-full px-5 py-2.5 text-[15px] transition cursor-pointer disabled:opacity-60 ${
                  activeTab === "text"
                    ? "bg-ink-black text-paper-white"
                    : "bg-paper-white text-ink-black hover:bg-fog-white"
                }`}
              >
                <FileText className="h-4 w-4" aria-hidden="true" />
                Input Teks Manual
              </button>
            </div>

            {profile && (
              <span className="text-xs text-slate-gray">
                Saldo Anda: <strong className="text-ink-black">{profile.credit_balance} kredit</strong>
              </span>
            )}
          </div>

          {problem && (
            <div className="mt-4">
              <ErrorBannerWithFallback
                problem={problem}
                onFallbackToText={
                  activeTab === "url"
                    ? () => {
                        setActiveTab("text");
                        setProblem(null);
                      }
                    : undefined
                }
                onDismiss={() => setProblem(null)}
              />
            </div>
          )}

          {activeTab === "url" ? (
            <form onSubmit={handleSubmitUrl} className="mt-5 space-y-4">
              <div>
                <label htmlFor="news-url" className="block text-sm font-medium text-ink-black">
                  Tautan Artikel Berita Indonesia
                </label>
                <div className="mt-2 flex flex-col gap-3 sm:flex-row">
                  <input
                    id="news-url"
                    type="text"
                    disabled={submitting}
                    value={urlInput}
                    onChange={(e) => setUrlInput(e.target.value)}
                    placeholder="https://news.detik.com/berita/..."
                    className="w-full rounded-[16px] border border-hairline bg-paper-white px-4 py-3.5 text-[16px] text-ink-black placeholder:text-smoke-gray focus:border-ink-black focus:outline-none disabled:opacity-60"
                  />
                  <button
                    type="submit"
                    disabled={submitting}
                    className="inline-flex shrink-0 items-center justify-center gap-2 rounded-full bg-ink-black px-6 py-3.5 text-[15px] text-paper-white hover:opacity-90 transition cursor-pointer disabled:opacity-60"
                  >
                    {submitting ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                        Menganalisis...
                      </>
                    ) : (
                      <>
                        Analisis
                        <ArrowRight className="h-4 w-4" aria-hidden="true" />
                      </>
                    )}
                  </button>
                </div>
                <p className="mt-2 text-xs text-slate-gray">
                  Validasi 8 lapis otomatis (1 kredit per analisis baru, 0 kredit jika gagal atau
                  cache 24 jam). Portal paywall/anti-bot? Pindah ke tab Input Teks Manual.
                </p>
              </div>
            </form>
          ) : (
            <form onSubmit={handleSubmitText} className="mt-5 space-y-4">
              <div>
                <label htmlFor="news-title" className="block text-sm font-medium text-ink-black">
                  Judul Artikel Berita <span className="text-sentiment-negative">*</span>
                </label>
                <input
                  id="news-title"
                  type="text"
                  maxLength={500}
                  disabled={submitting}
                  value={titleInput}
                  onChange={(e) => setTitleInput(e.target.value)}
                  placeholder="Contoh: Harga Beras Naik di Pasar Tradisional..."
                  className="mt-1.5 w-full rounded-[16px] border border-hairline bg-paper-white px-4 py-3 text-[15px] text-ink-black placeholder:text-smoke-gray focus:border-ink-black focus:outline-none disabled:opacity-60"
                />
              </div>

              <div>
                <div className="flex items-center justify-between gap-2">
                  <label
                    htmlFor="news-content"
                    className="block text-sm font-medium text-ink-black"
                  >
                    Isi Artikel Berita (Bahasa Indonesia){" "}
                    <span className="text-sentiment-negative">*</span>
                  </label>
                  <span
                    className={`text-xs font-medium ${
                      wordCount === 0
                        ? "text-ash-gray"
                        : wordCountValid
                          ? "text-sentiment-positive"
                          : "text-sentiment-negative"
                    }`}
                  >
                    {wordCount.toLocaleString("id-ID")} / 100–10.000 kata
                  </span>
                </div>
                <textarea
                  id="news-content"
                  rows={7}
                  disabled={submitting}
                  value={contentInput}
                  onChange={(e) => setContentInput(e.target.value)}
                  placeholder="Tempelkan isi artikel berita minimal 100 kata di sini..."
                  className="mt-1.5 w-full rounded-[16px] border border-hairline bg-paper-white px-4 py-3 text-[15px] leading-relaxed text-ink-black placeholder:text-smoke-gray focus:border-ink-black focus:outline-none disabled:opacity-60"
                />
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label htmlFor="news-portal" className="block text-sm text-slate-gray">
                    Nama Portal (opsional)
                  </label>
                  <input
                    id="news-portal"
                    type="text"
                    maxLength={120}
                    disabled={submitting}
                    value={portalInput}
                    onChange={(e) => setPortalInput(e.target.value)}
                    placeholder="mis. kompas.com"
                    className="mt-1.5 w-full rounded-[16px] border border-hairline bg-paper-white px-4 py-2.5 text-[15px] text-ink-black placeholder:text-smoke-gray focus:border-ink-black focus:outline-none disabled:opacity-60"
                  />
                </div>

                <div className="flex items-end">
                  <button
                    type="submit"
                    disabled={submitting}
                    className="inline-flex w-full items-center justify-center gap-2 rounded-full bg-ink-black px-6 py-3 text-[15px] text-paper-white hover:opacity-90 transition cursor-pointer disabled:opacity-60"
                  >
                    {submitting ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                        Menganalisis...
                      </>
                    ) : (
                      <>
                        Analisis Teks
                        <ArrowRight className="h-4 w-4" aria-hidden="true" />
                      </>
                    )}
                  </button>
                </div>
              </div>
            </form>
          )}
        </div>

        {/* CTA Sekunder */}
        <div className="mt-5 flex flex-wrap items-center gap-3">
          {!user && (
            <Link
              href="/login/"
              className="inline-flex items-center gap-2 rounded-full bg-ink-black px-5 py-2.5 text-[14px] text-paper-white hover:opacity-90 transition"
            >
              Masuk &amp; Klaim 3 Kredit Gratis
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          )}
          <Link
            href="/history/"
            className="inline-flex items-center rounded-full border border-ink-black px-5 py-2.5 text-[14px] text-ink-black hover:bg-fog-white transition"
          >
            Buka Riwayat Analisis
          </Link>
          <Link
            href="/pricing/"
            className="text-[14px] text-ink-black px-2 py-2 hover:underline underline-offset-4"
          >
            Lihat Paket Kredit &rarr;
          </Link>
        </div>
      </section>

      {/* 3 Kartu Ringkasan Fitur (DESIGN.md: maks 1 Blush Peach per halaman) */}
      <section className="mt-20 grid gap-6 md:grid-cols-3">
        <article className="rounded-[24px] bg-mist-gray p-6">
          <p className="text-sm text-ash-gray">Transparan &amp; Terjelaskan</p>
          <h2 className="mt-2 text-[20px] font-medium text-ink-black">
            8 Konten Analisis (K1–K8)
          </h2>
          <p className="mt-2 text-[15px] leading-relaxed text-slate-gray">
            Mulai dari Net Tone artikel, distribusi kalimat, grafik alur sentimen, kata pemicu,
            kalimat representatif, hingga Wordcloud &amp; N-Gram per kelas.
          </p>
        </article>

        <article className="rounded-[24px] bg-mist-gray p-6">
          <p className="text-sm text-ash-gray">Keamanan &amp; Keadilan Kuota</p>
          <h2 className="mt-2 text-[20px] font-medium text-ink-black">
            Validasi 8 Lapis &amp; Anti-SSRF
          </h2>
          <p className="mt-2 text-[15px] leading-relaxed text-slate-gray">
            Setiap kegagalan ekstraksi, paywall, atau portal non-berita tidak memotong kredit.
            Buka ulang dari Riwayat selalu 0 kredit.
          </p>
          <div className="mt-4 inline-flex items-center gap-1.5 text-xs text-slate-gray">
            <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Kredit atomik reserve &rarr; commit/release</span>
          </div>
        </article>

        <article className="rounded-[24px] bg-blush-peach p-6 text-sienna-brown">
          <p className="text-sm opacity-80">Web B2C &amp; Partner API B2B</p>
          <h2 className="mt-2 text-[20px] font-medium">Siap untuk Riset &amp; Humas</h2>
          <p className="mt-2 text-[15px] leading-relaxed opacity-90">
            Dibangun dengan kontrak OpenAPI 3.1 dan definisi Polaritas Peristiwa agar evaluasi
            pemberitaan konsisten dan dapat dipertanggungjawabkan.
          </p>
          <div className="mt-4 inline-flex items-center gap-1.5 text-xs font-medium">
            <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Linear SVM terkalibrasi + REST API /v1</span>
          </div>
        </article>
      </section>
    </div>
  );
}

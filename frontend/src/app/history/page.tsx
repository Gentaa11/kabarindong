"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  ArrowRight,
  ChevronLeft,
  ChevronRight,
  FileText,
  Globe,
  History as HistoryIcon,
  Layers,
  Loader2,
  Minus,
  Plus,
  Search,
} from "lucide-react";
import { useAuth } from "@/hooks/useAuth";
import { ApiProblemError, listAnalyses } from "@/lib/apiClient";
import type { AnalysisHistoryItem, SentimentLabel } from "@/lib/types";

type LabelFilter = "all" | SentimentLabel;

const PAGE_SIZE = 10;

const FILTER_OPTIONS: { value: LabelFilter; label: string }[] = [
  { value: "all", label: "Semua" },
  { value: "positive", label: "Positif" },
  { value: "neutral", label: "Netral" },
  { value: "negative", label: "Negatif" },
];

function formatDateTimeId(iso: string): string {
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

function SentimentBadge({ label, confidence }: { label: SentimentLabel; confidence: number }) {
  const pct = Math.round(confidence * 100);
  if (label === "positive") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-sentiment-positive/10 px-3 py-1 text-xs font-medium text-sentiment-positive">
        <Plus className="h-3.5 w-3.5" aria-hidden="true" />
        <span>Positif &middot; {pct}%</span>
      </span>
    );
  }
  if (label === "negative") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-sentiment-negative/10 px-3 py-1 text-xs font-medium text-sentiment-negative">
        <Minus className="h-3.5 w-3.5" aria-hidden="true" />
        <span>Negatif &middot; {pct}%</span>
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-sentiment-neutral/12 px-3 py-1 text-xs font-medium text-sentiment-neutral">
      <span aria-hidden="true">=</span>
      <span>Netral &middot; {pct}%</span>
    </span>
  );
}

function StatusFlags({ item }: { item: AnalysisHistoryItem }) {
  if (!item.mixed && !item.low_confidence) return null;
  return (
    <div className="mt-1.5 flex flex-wrap gap-1.5">
      {item.mixed && (
        <span className="inline-flex items-center gap-1 rounded-full bg-blush-peach px-2.5 py-0.5 text-[11px] font-medium text-sienna-brown">
          <Layers className="h-3 w-3" aria-hidden="true" />
          Campuran
        </span>
      )}
      {item.low_confidence && (
        <span className="inline-flex items-center gap-1 rounded-full bg-mist-gray px-2.5 py-0.5 text-[11px] font-medium text-slate-gray">
          <AlertTriangle className="h-3 w-3" aria-hidden="true" />
          Keyakinan Rendah
        </span>
      )}
    </div>
  );
}

export default function HistoryPage() {
  const { user, loading: authLoading } = useAuth();
  const [labelFilter, setLabelFilter] = useState<LabelFilter>("all");
  const [query, setQuery] = useState("");
  const [debouncedQuery, setDebouncedQuery] = useState("");
  const [page, setPage] = useState(1);

  const [items, setItems] = useState<AnalysisHistoryItem[]>([]);
  const [totalItems, setTotalItems] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedQuery(query.trim());
    }, 300);
    return () => clearTimeout(timer);
  }, [query]);

  const loadHistory = useCallback(async () => {
    if (!user) {
      setItems([]);
      setTotalItems(0);
      setTotalPages(0);
      setLoading(false);
      return;
    }
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await listAnalyses({
        page,
        page_size: PAGE_SIZE,
        label: labelFilter === "all" ? undefined : labelFilter,
        q: debouncedQuery || undefined,
      });
      setItems(res.items);
      setTotalItems(res.total_items);
      setTotalPages(res.total_pages);
    } catch (err) {
      if (err instanceof ApiProblemError) {
        setErrorMsg(err.detail);
      } else {
        setErrorMsg("Gagal memuat riwayat analisis dari server. Silakan coba lagi.");
      }
    } finally {
      setLoading(false);
    }
  }, [user, page, labelFilter, debouncedQuery]);

  useEffect(() => {
    if (!authLoading) {
      void loadHistory();
    }
  }, [authLoading, loadHistory]);

  const handleFilterChange = (next: LabelFilter) => {
    setLabelFilter(next);
    setPage(1);
  };

  const handleSearchChange = (value: string) => {
    setQuery(value);
    setPage(1);
  };

  const hasActiveFilter = labelFilter !== "all" || debouncedQuery.length > 0;
  const safeTotalPages = Math.max(1, totalPages);

  return (
    <div className="mx-auto max-w-[1200px] px-5 pb-24 pt-12 sm:px-8 sm:pt-16">
      {/* Header */}
      <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="text-sm text-ash-gray">Riwayat Akun &middot; Buka Ulang 0 Kredit</p>
          <h1 className="font-editorial mt-2 text-[40px] leading-[1.2] tracking-[-0.015em] text-ink-black sm:text-[52px]">
            Riwayat Analisis
          </h1>
          <p className="mt-2 max-w-2xl text-[16px] leading-[1.5] text-slate-gray">
            Tinjau kembali seluruh 8 konten hasil analisis (K1–K8) yang pernah Anda jalankan
            tanpa memotong kredit tambahan.
          </p>
        </div>

        <Link
          href="/"
          className="inline-flex shrink-0 items-center justify-center gap-2 rounded-full bg-ink-black px-5 py-2.5 text-[15px] text-paper-white hover:opacity-90 transition"
        >
          Analisis Berita Baru
          <ArrowRight className="h-4 w-4" aria-hidden="true" />
        </Link>
      </header>

      {authLoading ? (
        <div className="mt-10 flex items-center justify-center gap-3 rounded-[24px] bg-mist-gray p-12 text-slate-gray">
          <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />
          <span>Memuat sesi akun...</span>
        </div>
      ) : !user ? (
        <div className="mt-10 rounded-[24px] bg-mist-gray p-10 text-center">
          <HistoryIcon className="mx-auto h-8 w-8 text-slate-gray" aria-hidden="true" />
          <h2 className="mt-4 text-[20px] font-medium text-ink-black">
            Masuk untuk melihat Riwayat Analisis
          </h2>
          <p className="mt-2 text-[15px] text-slate-gray">
            Riwayat analisis bersifat privat per akun dan dapat dibuka kembali kapan saja tanpa
            memotong kredit.
          </p>
          <Link
            href="/login/"
            className="mt-6 inline-flex items-center gap-2 rounded-full bg-ink-black px-6 py-3 text-[15px] text-paper-white hover:opacity-90 transition"
          >
            Masuk / Daftar
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>
      ) : (
        <>
          {/* Filter & Search Bar */}
          <section
            aria-label="Filter dan pencarian riwayat"
            className="mt-10 flex flex-col gap-4 rounded-[24px] bg-mist-gray p-4 sm:flex-row sm:items-center sm:justify-between sm:p-5"
          >
            <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Filter label">
              {FILTER_OPTIONS.map((opt) => {
                const active = labelFilter === opt.value;
                return (
                  <button
                    key={opt.value}
                    type="button"
                    onClick={() => handleFilterChange(opt.value)}
                    aria-pressed={active}
                    className={`rounded-full px-4 py-2 text-[14px] transition cursor-pointer ${
                      active
                        ? "bg-ink-black text-paper-white"
                        : "bg-paper-white text-ink-black hover:bg-fog-white"
                    }`}
                  >
                    {opt.label}
                  </button>
                );
              })}
            </div>

            <div className="relative w-full sm:w-80">
              <Search
                className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-smoke-gray"
                aria-hidden="true"
              />
              <input
                type="search"
                value={query}
                onChange={(e) => handleSearchChange(e.target.value)}
                placeholder="Cari judul atau portal berita..."
                aria-label="Cari judul atau portal berita"
                className="w-full rounded-[16px] border border-hairline bg-paper-white py-2.5 pl-10 pr-4 text-[15px] text-ink-black placeholder:text-smoke-gray focus:border-ink-black focus:outline-none"
              />
            </div>
          </section>

          {/* Content */}
          {loading ? (
            <div className="mt-8 flex items-center justify-center gap-3 rounded-[24px] bg-fog-white border border-hairline p-12 text-slate-gray">
              <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />
              <span>Memuat riwayat analisis...</span>
            </div>
          ) : errorMsg ? (
            <div
              role="alert"
              className="mt-8 rounded-[24px] border border-sentiment-negative/30 bg-paper-white p-8 text-center"
            >
              <p className="text-[18px] font-medium text-ink-black">Gagal memuat riwayat</p>
              <p className="mt-2 text-[15px] text-slate-gray">{errorMsg}</p>
              <button
                type="button"
                onClick={() => void loadHistory()}
                className="mt-5 inline-flex items-center rounded-full border border-ink-black px-5 py-2.5 text-sm text-ink-black hover:bg-mist-gray transition cursor-pointer"
              >
                Coba Lagi
              </button>
            </div>
          ) : items.length === 0 ? (
            <div className="mt-8 rounded-[24px] bg-fog-white border border-hairline p-10 text-center">
              <p className="text-[18px] font-medium text-ink-black">
                {hasActiveFilter
                  ? "Tidak ada riwayat yang cocok dengan filter Anda."
                  : "Belum ada riwayat analisis."}
              </p>
              <p className="mt-2 text-[15px] text-slate-gray">
                {hasActiveFilter
                  ? 'Ubah kata kunci pencarian atau pilih filter "Semua".'
                  : "Mulai analisis artikel berita pertama Anda dari Beranda."}
              </p>
              {hasActiveFilter ? (
                <button
                  type="button"
                  onClick={() => {
                    setLabelFilter("all");
                    setQuery("");
                    setDebouncedQuery("");
                    setPage(1);
                  }}
                  className="mt-5 inline-flex items-center rounded-full border border-ink-black px-5 py-2.5 text-[14px] text-ink-black hover:bg-mist-gray transition cursor-pointer"
                >
                  Reset Filter
                </button>
              ) : (
                <Link
                  href="/"
                  className="mt-5 inline-flex items-center gap-2 rounded-full bg-ink-black px-5 py-2.5 text-[14px] text-paper-white hover:opacity-90 transition"
                >
                  Analisis Berita Pertama
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Link>
              )}
            </div>
          ) : (
            <>
              {/* Desktop Table */}
              <div className="mt-8 hidden overflow-hidden rounded-[24px] border border-hairline bg-paper-white md:block">
                <table className="w-full border-collapse text-left">
                  <thead>
                    <tr className="border-b border-hairline bg-fog-white text-xs uppercase tracking-wider text-ash-gray">
                      <th className="px-6 py-4 font-medium">Artikel Berita</th>
                      <th className="px-4 py-4 font-medium">Sumber</th>
                      <th className="px-4 py-4 font-medium">Sentimen</th>
                      <th className="px-4 py-4 font-medium">Waktu</th>
                      <th className="px-6 py-4 text-right font-medium">Aksi</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-hairline text-[15px]">
                    {items.map((item) => (
                      <tr key={item.id} className="hover:bg-fog-white/80 transition">
                        <td className="max-w-md px-6 py-4 align-top">
                          <Link
                            href={`/analyses/detail/?id=${encodeURIComponent(item.id)}`}
                            className="font-medium text-ink-black hover:underline underline-offset-4"
                          >
                            {item.title}
                          </Link>
                          <StatusFlags item={item} />
                        </td>
                        <td className="px-4 py-4 align-top text-slate-gray">
                          <span className="inline-flex items-center gap-1.5">
                            {item.input_type === "url" ? (
                              <Globe className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                            ) : (
                              <FileText className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                            )}
                            <span>{item.portal || "Teks Manual"}</span>
                          </span>
                          <p className="mt-0.5 text-xs text-ash-gray">
                            {item.input_type === "url" ? "Input URL" : "Teks Manual"}
                          </p>
                        </td>
                        <td className="px-4 py-4 align-top">
                          <SentimentBadge label={item.label} confidence={item.confidence} />
                        </td>
                        <td className="whitespace-nowrap px-4 py-4 align-top text-sm text-slate-gray">
                          {formatDateTimeId(item.created_at)}
                        </td>
                        <td className="whitespace-nowrap px-6 py-4 text-right align-top">
                          <Link
                            href={`/analyses/detail/?id=${encodeURIComponent(item.id)}`}
                            className="inline-flex items-center gap-1.5 rounded-full border border-ink-black px-4 py-1.5 text-sm text-ink-black hover:bg-ink-black hover:text-paper-white transition"
                          >
                            Lihat Detail
                            <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {/* Mobile Cards */}
              <div className="mt-6 space-y-4 md:hidden">
                {items.map((item) => (
                  <article key={item.id} className="rounded-[24px] bg-mist-gray p-5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <SentimentBadge label={item.label} confidence={item.confidence} />
                      <span className="text-xs text-slate-gray">
                        {formatDateTimeId(item.created_at)}
                      </span>
                    </div>

                    <h2 className="mt-3 text-[17px] font-medium leading-snug text-ink-black">
                      {item.title}
                    </h2>
                    <StatusFlags item={item} />

                    <div className="mt-4 flex items-center justify-between gap-3 border-t border-hairline pt-3.5">
                      <span className="inline-flex items-center gap-1.5 text-sm text-slate-gray">
                        {item.input_type === "url" ? (
                          <Globe className="h-3.5 w-3.5" aria-hidden="true" />
                        ) : (
                          <FileText className="h-3.5 w-3.5" aria-hidden="true" />
                        )}
                        <span>{item.portal || "Teks Manual"}</span>
                      </span>

                      <Link
                        href={`/analyses/detail/?id=${encodeURIComponent(item.id)}`}
                        className="inline-flex items-center gap-1.5 rounded-full bg-ink-black px-4 py-2 text-sm text-paper-white hover:opacity-90 transition"
                      >
                        Lihat Detail
                        <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                      </Link>
                    </div>
                  </article>
                ))}
              </div>

              {/* Pagination */}
              <nav
                aria-label="Paginasi riwayat"
                className="mt-8 flex flex-col items-center justify-between gap-4 sm:flex-row"
              >
                <p className="text-sm text-slate-gray">
                  Menampilkan {items.length} dari {totalItems} analisis (Halaman {page} dari{" "}
                  {safeTotalPages})
                </p>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    disabled={page <= 1}
                    onClick={() => setPage((p) => Math.max(1, p - 1))}
                    className="inline-flex items-center gap-1 rounded-full border border-ink-black px-4 py-2 text-sm text-ink-black hover:bg-fog-white transition disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
                  >
                    <ChevronLeft className="h-4 w-4" aria-hidden="true" />
                    Sebelumnya
                  </button>
                  <button
                    type="button"
                    disabled={page >= safeTotalPages}
                    onClick={() => setPage((p) => Math.min(safeTotalPages, p + 1))}
                    className="inline-flex items-center gap-1 rounded-full border border-ink-black px-4 py-2 text-sm text-ink-black hover:bg-fog-white transition disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
                  >
                    Berikutnya
                    <ChevronRight className="h-4 w-4" aria-hidden="true" />
                  </button>
                </div>
              </nav>
            </>
          )}
        </>
      )}
    </div>
  );
}

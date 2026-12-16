"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  ArrowLeft,
  ArrowRight,
  Calendar,
  ExternalLink,
  FileText,
  Globe,
  Loader2,
} from "lucide-react";
import { DistributionChart } from "@/components/analysis/DistributionChart";
import { ExplainabilityChart } from "@/components/analysis/ExplainabilityChart";
import { HighlightedSentences } from "@/components/analysis/HighlightedSentences";
import { LexicalPanel } from "@/components/analysis/LexicalPanel";
import { RepresentativeSentences } from "@/components/analysis/RepresentativeSentences";
import { SentimentFlowChart } from "@/components/analysis/SentimentFlowChart";
import { SentimentHeroCard } from "@/components/analysis/SentimentHeroCard";
import { StatsBar } from "@/components/analysis/StatsBar";
import { useAuth } from "@/hooks/useAuth";
import { ApiProblemError, getAnalysisDetail } from "@/lib/apiClient";
import type { AnalysisResponse } from "@/lib/types";

function formatPublishedDate(iso: string | null): string {
  if (!iso) return "Tanggal tidak tersedia";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return new Intl.DateTimeFormat("id-ID", {
    day: "2-digit",
    month: "long",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(d);
}

function AnalysisDetailContent() {
  const searchParams = useSearchParams();
  const id = searchParams.get("id") ?? "";
  const { user, loading: authLoading } = useAuth();

  const [analysis, setAnalysis] = useState<AnalysisResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const loadAnalysis = useCallback(async () => {
    if (!user || !id) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setErrorMsg(null);
    try {
      const data = await getAnalysisDetail(id);
      setAnalysis(data);
    } catch (err) {
      if (err instanceof ApiProblemError) {
        setErrorMsg(err.detail);
      } else {
        setErrorMsg("Gagal memuat detail hasil analisis. Silakan coba lagi.");
      }
    } finally {
      setLoading(false);
    }
  }, [id, user]);

  useEffect(() => {
    if (!authLoading) {
      void loadAnalysis();
    }
  }, [authLoading, loadAnalysis]);

  if (authLoading || loading) {
    return (
      <div className="mx-auto max-w-[1200px] px-5 py-20 sm:px-8">
        <div className="flex items-center justify-center gap-3 rounded-[24px] bg-mist-gray p-12 text-slate-gray">
          <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />
          <span>Memuat detail analisis (0 kredit)...</span>
        </div>
      </div>
    );
  }

  if (!user) {
    return (
      <div className="mx-auto max-w-[820px] px-5 py-20 text-center sm:px-8">
        <h1 className="font-editorial text-[34px] text-ink-black">Masuk diperlukan</h1>
        <p className="mt-2 text-[16px] text-slate-gray">
          Hasil analisis bersifat privat untuk pemilik akun. Silakan masuk terlebih dahulu.
        </p>
        <Link
          href="/login/"
          className="mt-6 inline-flex items-center gap-2 rounded-full bg-ink-black px-6 py-3 text-[15px] text-paper-white hover:opacity-90 transition"
        >
          Masuk / Daftar
          <ArrowRight className="h-4 w-4" aria-hidden="true" />
        </Link>
      </div>
    );
  }

  if (!id || errorMsg || !analysis) {
    return (
      <div className="mx-auto max-w-[820px] px-5 py-16 sm:px-8">
        <Link
          href="/history/"
          className="inline-flex items-center gap-1.5 text-[15px] text-slate-gray hover:text-ink-black transition"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          Kembali ke Riwayat
        </Link>
        <div
          role="alert"
          className="mt-6 rounded-[24px] border border-sentiment-negative/30 bg-paper-white p-8"
        >
          <h1 className="text-[22px] font-medium text-ink-black">
            Hasil analisis tidak ditemukan
          </h1>
          <p className="mt-2 text-[15px] text-slate-gray">
            {errorMsg || "ID analisis tidak ditemukan atau bukan milik akun Anda."}
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link
              href="/history/"
              className="inline-flex items-center gap-2 rounded-full border border-ink-black px-5 py-2.5 text-sm text-ink-black hover:bg-fog-white transition"
            >
              Buka Riwayat
            </Link>
            <Link
              href="/"
              className="inline-flex items-center gap-2 rounded-full bg-ink-black px-5 py-2.5 text-sm text-paper-white hover:opacity-90 transition"
            >
              Analisis Berita Baru
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-[1200px] px-5 pb-24 pt-10 sm:px-8 sm:pt-14">
      {/* Navigasi Kembali */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          href="/history/"
          className="inline-flex items-center gap-1.5 text-[15px] text-slate-gray hover:text-ink-black transition"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          Kembali ke Riwayat
        </Link>

        <div className="flex flex-wrap items-center gap-2 text-xs text-slate-gray">
          <span className="rounded-full bg-mist-gray px-3 py-1">
            Model: <code>{analysis.model_version}</code>
          </span>
          {analysis.cached && (
            <span className="rounded-full bg-mist-gray px-3 py-1 text-ink-black">
              Dari Cache (0 kredit)
            </span>
          )}
          <span className="rounded-full bg-mist-gray px-3 py-1">
            {analysis.processing_time_ms} ms
          </span>
        </div>
      </div>

      {/* Header Metadata Artikel */}
      <header className="mt-6 max-w-4xl">
        <div className="flex flex-wrap items-center gap-3 text-sm text-slate-gray">
          <span className="inline-flex items-center gap-1.5">
            {analysis.article.input_type === "url" ? (
              <Globe className="h-4 w-4" aria-hidden="true" />
            ) : (
              <FileText className="h-4 w-4" aria-hidden="true" />
            )}
            <span>{analysis.article.portal || "Input Teks Manual"}</span>
          </span>
          <span>&middot;</span>
          <span className="inline-flex items-center gap-1.5">
            <Calendar className="h-4 w-4" aria-hidden="true" />
            <span>{formatPublishedDate(analysis.article.published_at)}</span>
          </span>
          {analysis.article.url && (
            <>
              <span>&middot;</span>
              <a
                href={analysis.article.url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-ink-black hover:underline underline-offset-4"
              >
                Sumber Asli
                <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
              </a>
            </>
          )}
        </div>

        <h1 className="font-editorial mt-3 text-[34px] leading-[1.2] tracking-[-0.014em] text-ink-black sm:text-[46px]">
          {analysis.article.title}
        </h1>
      </header>

      {/* 8 Konten Inti K1-K8 */}
      <div className="mt-10 space-y-6">
        {/* K8: Statistik Teks Ringkas */}
        <StatsBar stats={analysis.article.stats} />

        {/* K1: Kartu Sentimen Utama */}
        <SentimentHeroCard sentiment={analysis.sentiment} />

        {/* K2 & K3: Distribusi & Alur Sentimen */}
        <div className="grid gap-6 lg:grid-cols-2">
          <DistributionChart distribution={analysis.distribution} />
          <SentimentFlowChart
            flow={analysis.sentiment_flow}
            sentences={analysis.sentences}
          />
        </div>

        {/* K5: Explainability Kata/Frasa Pemicu */}
        <ExplainabilityChart explainability={analysis.explainability} />

        {/* K6: Kalimat Paling Mewakili */}
        <RepresentativeSentences representative={analysis.representative_sentences} />

        {/* K7: Wordcloud, Top 15 Kata, Bigram & Trigram */}
        <LexicalPanel
          lexical={analysis.lexical}
          counts={analysis.distribution.counts}
        />

        {/* K4: Cuplikan Kalimat Ber-highlight Privat */}
        <HighlightedSentences
          sentences={analysis.sentences}
          sourceUrl={analysis.article.url}
          portal={analysis.article.portal}
        />
      </div>
    </div>
  );
}

export default function AnalysisDetailPage() {
  return (
    <Suspense
      fallback={
        <div className="mx-auto max-w-[1200px] px-5 py-20 text-center text-slate-gray sm:px-8">
          Memuat hasil analisis...
        </div>
      }
    >
      <AnalysisDetailContent />
    </Suspense>
  );
}

"use client";

import Link from "next/link";
import { ArrowRight, CheckCircle2, Clock, Sparkles } from "lucide-react";
import { useAuth } from "@/hooks/useAuth";
import { useHealthWarmup } from "@/hooks/useHealthWarmup";
import { MOCK_ANALYSIS_SUFFICIENT, MOCK_HISTORY_RESPONSE } from "@/lib/mockData";

export default function HomePage() {
  const { user, loading } = useAuth();
  const { status: healthStatus, health } = useHealthWarmup();

  return (
    <div className="mx-auto max-w-[1200px] px-5 pb-24 pt-12 sm:px-8 sm:pt-20">
      {/* Editorial Hero */}
      <section className="max-w-3xl">
        <p className="text-sm text-ash-gray">
          Analisis Sentimen Berita Bahasa Indonesia &middot; Tahap 0
        </p>
        <h1 className="font-editorial mt-4 text-[44px] leading-[1.2] tracking-[-0.015em] text-ink-black sm:text-[64px] sm:leading-[1.15]">
          Baca nada berita secara <em className="italic">jernih</em> dan terukur.
        </h1>
        <p className="mt-6 max-w-2xl text-[17px] leading-[1.45] text-slate-gray">
          Tempel tautan atau teks artikel berita Bahasa Indonesia untuk melihat
          sentimen keseluruhan, alur sentimen per kalimat, kata pemicu utama,
          dan distribusi leksikal dalam satu layar.
        </p>

        <div className="mt-8 flex flex-wrap items-center gap-3">
          {loading ? (
            <span className="rounded-full bg-mist-gray px-5 py-2.5 text-[15px] text-slate-gray">
              Memeriksa sesi akun...
            </span>
          ) : user ? (
            <div className="inline-flex items-center gap-2 rounded-full bg-mist-gray px-5 py-2.5 text-[15px] text-ink-black">
              <CheckCircle2
                className="h-4 w-4 text-sentiment-positive"
                aria-hidden="true"
              />
              <span>
                Login aktif sebagai{" "}
                <strong>{user.user_metadata?.full_name || user.email}</strong>
              </span>
            </div>
          ) : (
            <Link
              href="/login/"
              className="inline-flex items-center gap-2 rounded-full bg-ink-black px-6 py-3 text-[15px] text-paper-white hover:opacity-90 transition"
            >
              Masuk &amp; Klaim 3 Kredit Gratis
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          )}

          <Link
            href="/pricing/"
            className="inline-flex items-center rounded-full border border-ink-black px-6 py-3 text-[15px] text-ink-black hover:bg-fog-white transition"
          >
            Lihat Paket Kredit
          </Link>
        </div>
      </section>

      {/* Status Fondasi & Preview Data Tiruan (T08) */}
      <section className="mt-16 grid gap-6 md:grid-cols-3">
        {/* Card 1: Backend API Health */}
        <div className="rounded-[24px] bg-mist-gray p-6">
          <p className="text-sm text-ash-gray">Koneksi Backend API</p>
          <h2 className="mt-2 text-[20px] font-medium text-ink-black">
            {healthStatus === "ready"
              ? "Server Siap"
              : healthStatus === "cold_start"
                ? "Menyalakan Server..."
                : healthStatus === "error"
                  ? "Belum Terhubung"
                  : "Memeriksa /v1/health..."}
          </h2>
          <p className="mt-2 text-[15px] leading-relaxed text-slate-gray">
            {health
              ? `Backend ${health.model_backend} (${health.model_version}) aktif.`
              : "Ping otomatis ke endpoint /v1/health berjalan saat halaman dibuka."}
          </p>
          <div className="mt-4 inline-flex items-center gap-1.5 text-xs text-slate-gray">
            <Clock className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Status: {healthStatus}</span>
          </div>
        </div>

        {/* Card 2: Auth Status */}
        <div className="rounded-[24px] bg-mist-gray p-6">
          <p className="text-sm text-ash-gray">Autentikasi Supabase PKCE</p>
          <h2 className="mt-2 text-[20px] font-medium text-ink-black">
            {user ? "Sesi Terverifikasi" : "Email & Google OAuth"}
          </h2>
          <p className="mt-2 text-[15px] leading-relaxed text-slate-gray">
            {user
              ? `Token Bearer otomatis disisipkan oleh apiClient untuk akun ${user.email}.`
              : "Setiap akun email terverifikasi menerima 3 kredit analisis gratis."}
          </p>
          <Link
            href="/login/"
            className="mt-4 inline-block text-[15px] text-ink-black hover:underline"
          >
            {user ? "Kelola akun →" : "Buka halaman masuk →"}
          </Link>
        </div>

        {/* Card 3: Accent Blush Peach (1x per page per DESIGN.md) */}
        <div className="rounded-[24px] bg-blush-peach p-6 text-sienna-brown">
          <p className="text-sm opacity-80">Kontrak Data K1–K8 Siap</p>
          <h2 className="mt-2 text-[20px] font-medium">
            {MOCK_HISTORY_RESPONSE.total_items} Contoh Riwayat &amp; 2 Artikel Uji
          </h2>
          <p className="mt-2 text-[15px] leading-relaxed opacity-90">
            Contoh &ldquo;{MOCK_ANALYSIS_SUFFICIENT.article.title.slice(0, 48)}
            ...&rdquo; siap dipakai tim untuk membangun UI K1–K8 di Hari 3.
          </p>
          <div className="mt-4 inline-flex items-center gap-1.5 text-xs font-medium">
            <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Skema OpenAPI 3.1 v{MOCK_ANALYSIS_SUFFICIENT.schema_version}</span>
          </div>
        </div>
      </section>
    </div>
  );
}

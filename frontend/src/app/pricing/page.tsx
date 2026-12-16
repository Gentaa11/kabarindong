"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  AlertCircle,
  ArrowRight,
  Check,
  Clock,
  Code2,
  Loader2,
  ShieldCheck,
} from "lucide-react";
import { useAuth } from "@/hooks/useAuth";
import { ApiProblemError, createOrder, listPlans } from "@/lib/apiClient";
import type { PlanItem } from "@/lib/types";

function formatRupiah(amount: number): string {
  if (amount === 0) return "Rp0";
  return new Intl.NumberFormat("id-ID", {
    style: "currency",
    currency: "IDR",
    maximumFractionDigits: 0,
  }).format(amount);
}

const STAGE0_WEB_FEATURES = [
  "Seluruh 8 konten analisis sentimen (K1–K8)",
  "Validasi URL 8 lapis + anti-SSRF",
  "Fallback Input Teks Manual (100–10.000 kata)",
  "Riwayat Analisis tersimpan (buka ulang 0 kredit)",
  "Cache URL sama 24 jam per akun (0 kredit)",
  "Error atau gagal ekstraksi tidak memotong kredit",
];

const STAGE0_API_FEATURES = [
  "Akses penuh 6 endpoint REST API /v1 terstandar OpenAPI 3.1",
  "Autentikasi header X-API-Key ter-hash SHA-256",
  "Header rate limit & sisa kuota (X-RateLimit-*, X-Quota-Remaining)",
  "Respons error seragam RFC 7807 (application/problem+json)",
  "Dokumentasi interaktif Swagger UI, ReDoc & contoh klien",
];

export default function PricingPage() {
  const router = useRouter();
  const { user } = useAuth();

  const [plans, setPlans] = useState<PlanItem[]>([]);
  const [loadingPlans, setLoadingPlans] = useState<boolean>(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [creatingPlanId, setCreatingPlanId] = useState<string | null>(null);
  const [orderError, setOrderError] = useState<string | null>(null);

  const fetchPlans = useCallback(async () => {
    setLoadingPlans(true);
    setLoadError(null);
    try {
      const res = await listPlans();
      setPlans(res.items.filter((p) => p.is_active));
    } catch (err) {
      if (err instanceof ApiProblemError) {
        setLoadError(err.detail);
      } else {
        setLoadError("Gagal memuat daftar paket dari server. Silakan coba lagi.");
      }
    } finally {
      setLoadingPlans(false);
    }
  }, []);

  useEffect(() => {
    void fetchPlans();
  }, [fetchPlans]);

  const webPlans = plans.filter((p) => p.channel === "web");
  const apiPlans = plans.filter((p) => p.channel === "api");

  const handleSelectWebPlan = async (plan: PlanItem) => {
    if (!user) {
      router.push("/login/");
      return;
    }
    setCreatingPlanId(plan.id);
    setOrderError(null);
    try {
      const order = await createOrder({ plan_id: plan.id });
      router.push(`/orders/detail/?id=${encodeURIComponent(order.id)}`);
    } catch (err) {
      if (err instanceof ApiProblemError) {
        setOrderError(err.detail);
      } else {
        setOrderError("Gagal membuat pesanan QRIS. Silakan coba kembali.");
      }
    } finally {
      setCreatingPlanId(null);
    }
  };

  return (
    <div className="mx-auto max-w-[1200px] px-5 pb-24 pt-12 sm:px-8 sm:pt-16">
      {/* Header */}
      <header className="max-w-3xl">
        <p className="text-sm text-ash-gray">Paket Kredit &amp; Partner API &middot; Tahap 0</p>
        <h1 className="font-editorial mt-3 text-[40px] leading-[1.18] tracking-[-0.015em] text-ink-black sm:text-[56px]">
          Bayar sesuai kebutuhan, tanpa langganan <em className="italic">otomatis</em>.
        </h1>
        <p className="mt-4 text-[17px] leading-[1.5] text-slate-gray">
          Mulai dengan 3 kredit gratis saat akun terverifikasi. Untuk kebutuhan lebih banyak,
          pilih paket kredit sekali beli via QRIS atau ajukan akses Partner REST API.
        </p>
      </header>

      {orderError && (
        <div
          role="alert"
          className="mt-8 flex items-start justify-between gap-4 rounded-[20px] border border-sentiment-negative/30 bg-paper-white px-5 py-4 text-[15px] text-ink-black"
        >
          <div className="flex items-start gap-2.5">
            <AlertCircle
              className="mt-0.5 h-5 w-5 shrink-0 text-sentiment-negative"
              aria-hidden="true"
            />
            <span>{orderError}</span>
          </div>
          <button
            type="button"
            onClick={() => setOrderError(null)}
            className="shrink-0 rounded-full border border-ink-black px-4 py-1.5 text-sm text-ink-black hover:bg-mist-gray transition cursor-pointer"
          >
            Tutup
          </button>
        </div>
      )}

      {loadingPlans ? (
        <div className="mt-14 flex items-center justify-center gap-3 rounded-[24px] bg-mist-gray p-12 text-slate-gray">
          <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />
          <span>Memuat katalog paket dari server...</span>
        </div>
      ) : loadError ? (
        <div
          role="alert"
          className="mt-14 rounded-[24px] border border-sentiment-negative/30 bg-paper-white p-8 text-center"
        >
          <p className="text-[18px] font-medium text-ink-black">Gagal memuat katalog paket</p>
          <p className="mt-2 text-[15px] text-slate-gray">{loadError}</p>
          <button
            type="button"
            onClick={() => void fetchPlans()}
            className="mt-5 inline-flex items-center rounded-full bg-ink-black px-5 py-2.5 text-sm text-paper-white hover:opacity-90 transition cursor-pointer"
          >
            Coba Lagi
          </button>
        </div>
      ) : (
        <>
          {/* Bagian 1: Paket Web B2C */}
          <section className="mt-14" aria-labelledby="heading-b2c">
            <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-end">
              <div>
                <p className="text-sm text-ash-gray">Kanal Web B2C</p>
                <h2
                  id="heading-b2c"
                  className="font-editorial mt-1 text-[32px] leading-[1.2] tracking-[-0.012em] text-ink-black sm:text-[40px]"
                >
                  Paket Kredit Sekali Beli
                </h2>
              </div>
              <p className="text-[15px] text-slate-gray">
                1 kredit = 1 analisis artikel berita baru (URL atau Teks Manual)
              </p>
            </div>

            <div className="mt-8 grid gap-6 md:grid-cols-3">
              {/* Kartu 1: Bonus Pendaftaran */}
              <article className="flex flex-col justify-between rounded-[24px] bg-mist-gray p-6 sm:p-8">
                <div>
                  <p className="text-sm text-ash-gray">Uji Coba Akun Baru</p>
                  <h3 className="mt-2 text-[22px] font-medium text-ink-black">Bonus Pendaftaran</h3>
                  <p className="mt-4 text-[34px] font-medium tracking-tight text-ink-black">
                    Rp0
                  </p>
                  <p className="mt-1 text-[15px] text-slate-gray">
                    3 kredit gratis &middot; 1× per akun terverifikasi
                  </p>
                  <p className="mt-4 text-[15px] leading-relaxed text-slate-gray">
                    Otomatis masuk saat Anda verifikasi email atau masuk dengan Google OAuth.
                  </p>
                  <ul className="mt-6 space-y-2.5 text-[15px] text-ink-black/85">
                    {STAGE0_WEB_FEATURES.slice(0, 4).map((feat) => (
                      <li key={feat} className="flex items-start gap-2.5">
                        <Check
                          className="mt-0.5 h-4 w-4 shrink-0 text-ink-black"
                          aria-hidden="true"
                        />
                        <span>{feat}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="mt-8">
                  <Link
                    href={user ? "/" : "/login/"}
                    className="inline-flex w-full items-center justify-center gap-2 rounded-full border border-ink-black px-5 py-3 text-[15px] text-ink-black hover:bg-paper-white transition"
                  >
                    {user ? "Mulai Analisis" : "Daftar & Klaim 3 Kredit"}
                    <ArrowRight className="h-4 w-4" aria-hidden="true" />
                  </Link>
                </div>
              </article>

              {/* Kartu Web Plans dari GET /plans */}
              {webPlans.map((plan) => {
                const isHighlighted = plan.code === "web_reguler_50";
                const pricePerCredit = Math.round(plan.price_idr / plan.credits_or_quota);
                const isBusy = creatingPlanId === plan.id;
                return (
                  <article
                    key={plan.id}
                    className={`flex flex-col justify-between rounded-[24px] p-6 sm:p-8 ${
                      isHighlighted
                        ? "bg-blush-peach text-sienna-brown"
                        : "bg-mist-gray text-ink-black"
                    }`}
                  >
                    <div>
                      <p
                        className={`text-sm ${
                          isHighlighted ? "text-sienna-brown/80" : "text-ash-gray"
                        }`}
                      >
                        {isHighlighted ? "Paling Hemat per Analisis" : "Sekali Beli"}
                      </p>
                      <h3 className="mt-2 text-[22px] font-medium">{plan.name}</h3>
                      <p className="mt-4 text-[34px] font-medium tracking-tight">
                        {formatRupiah(plan.price_idr)}
                      </p>
                      <p
                        className={`mt-1 text-[15px] ${
                          isHighlighted ? "text-sienna-brown/85" : "text-slate-gray"
                        }`}
                      >
                        {plan.credits_or_quota} kredit &middot; ~{formatRupiah(pricePerCredit)}
                        /artikel
                      </p>
                      {plan.description && (
                        <p
                          className={`mt-4 text-[15px] leading-relaxed ${
                            isHighlighted ? "text-sienna-brown/90" : "text-slate-gray"
                          }`}
                        >
                          {plan.description}
                        </p>
                      )}
                      <ul className="mt-6 space-y-2.5 text-[15px]">
                        {STAGE0_WEB_FEATURES.map((feat) => (
                          <li key={feat} className="flex items-start gap-2.5">
                            <Check className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                            <span>{feat}</span>
                          </li>
                        ))}
                      </ul>
                    </div>

                    <div className="mt-8">
                      <button
                        type="button"
                        disabled={creatingPlanId !== null}
                        onClick={() => void handleSelectWebPlan(plan)}
                        className="inline-flex w-full items-center justify-center gap-2 rounded-full bg-ink-black px-5 py-3 text-[15px] text-paper-white hover:opacity-90 transition disabled:opacity-50 cursor-pointer"
                      >
                        {isBusy ? (
                          <>
                            <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                            Membuat Pesanan QRIS...
                          </>
                        ) : (
                          <>
                            {user ? `Beli ${plan.name} via QRIS` : `Masuk & Pilih ${plan.name}`}
                            <ArrowRight className="h-4 w-4" aria-hidden="true" />
                          </>
                        )}
                      </button>
                    </div>
                  </article>
                );
              })}
            </div>
          </section>

          {/* Bagian 2: Partner API B2B */}
          <section className="mt-20" aria-labelledby="heading-b2b">
            <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-end">
              <div>
                <p className="text-sm text-ash-gray">Kanal B2B &middot; By Approval Admin</p>
                <h2
                  id="heading-b2b"
                  className="font-editorial mt-1 text-[32px] leading-[1.2] tracking-[-0.012em] text-ink-black sm:text-[40px]"
                >
                  Partner REST API (/v1)
                </h2>
              </div>
              <p className="text-[15px] text-slate-gray">
                Untuk humas kampus, media monitoring, lembaga riset, dan developer
              </p>
            </div>

            <div className="mt-8 grid gap-6 md:grid-cols-2">
              {apiPlans.map((plan) => (
                <article
                  key={plan.id}
                  className="flex flex-col justify-between rounded-[24px] bg-mist-gray p-6 sm:p-8"
                >
                  <div>
                    <div className="flex items-center justify-between gap-2">
                      <p className="text-sm text-ash-gray">Akses By Approval</p>
                      <span className="inline-flex items-center gap-1.5 text-sm text-slate-gray">
                        <Code2 className="h-4 w-4" aria-hidden="true" />
                        {plan.rate_limit_per_minute} req/menit
                      </span>
                    </div>
                    <h3 className="mt-2 text-[22px] font-medium text-ink-black">{plan.name}</h3>
                    <p className="mt-4 text-[34px] font-medium tracking-tight text-ink-black">
                      {formatRupiah(plan.price_idr)}
                      <span className="text-[16px] font-normal text-slate-gray">
                        {" "}
                        / {plan.validity_days ?? 30} hari
                      </span>
                    </p>
                    <p className="mt-1 text-[15px] text-slate-gray">
                      Kuota {plan.credits_or_quota.toLocaleString("id-ID")} permintaan analisis
                    </p>
                    {plan.description && (
                      <p className="mt-4 text-[15px] leading-relaxed text-slate-gray">
                        {plan.description}
                      </p>
                    )}
                    <ul className="mt-6 space-y-2.5 text-[15px] text-ink-black/85">
                      {STAGE0_API_FEATURES.map((feat) => (
                        <li key={feat} className="flex items-start gap-2.5">
                          <Check
                            className="mt-0.5 h-4 w-4 shrink-0 text-ink-black"
                            aria-hidden="true"
                          />
                          <span>{feat}</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div className="mt-8">
                    <Link
                      href={user ? "/developer/" : "/login/"}
                      className="inline-flex w-full items-center justify-center gap-2 rounded-full border border-ink-black px-5 py-3 text-[15px] text-ink-black hover:bg-paper-white transition"
                    >
                      Ajukan Akses Partner API
                      <ArrowRight className="h-4 w-4" aria-hidden="true" />
                    </Link>
                  </div>
                </article>
              ))}
            </div>
          </section>
        </>
      )}

      {/* Bagian 3: Info Transparan QRIS Manual */}
      <section className="mt-16 rounded-[24px] bg-fog-white p-6 sm:p-8 border border-hairline">
        <div className="grid gap-6 md:grid-cols-2">
          <div className="flex items-start gap-3.5">
            <Clock className="mt-0.5 h-5 w-5 shrink-0 text-ink-black" aria-hidden="true" />
            <div>
              <h3 className="text-[18px] font-medium text-ink-black">
                Verifikasi Pembayaran QRIS Manual
              </h3>
              <p className="mt-2 text-[15px] leading-relaxed text-slate-gray">
                Pembayaran menggunakan QRIS statis dengan nominal unik (pengurangan 1–99 rupiah)
                dan masa berlaku pesanan 24 jam. Verifikasi mutasi oleh admin beroperasi pukul{" "}
                <strong className="text-ink-black">08.00–21.00 WIB (maks. 1×24 jam)</strong> tanpa
                bonus kredit sementara sebelum dana terkonfirmasi.
              </p>
            </div>
          </div>

          <div className="flex items-start gap-3.5">
            <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-ink-black" aria-hidden="true" />
            <div>
              <h3 className="text-[18px] font-medium text-ink-black">
                Jaminan Kredit Adil &amp; Transparan
              </h3>
              <p className="mt-2 text-[15px] leading-relaxed text-slate-gray">
                Setiap kegagalan ekstraksi URL atau error sistem mengembalikan kredit secara
                otomatis. Pelajari selengkapnya di{" "}
                <Link href="/refund/" className="text-ink-black underline underline-offset-4">
                  Kebijakan Pengembalian
                </Link>{" "}
                dan{" "}
                <Link href="/terms/" className="text-ink-black underline underline-offset-4">
                  Ketentuan Layanan
                </Link>
                .
              </p>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}

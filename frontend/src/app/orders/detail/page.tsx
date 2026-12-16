"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  Check,
  CheckCircle2,
  Clock,
  Copy,
  ExternalLink,
  Image as ImageIcon,
  Loader2,
  MessageCircle,
  QrCode,
  ShieldCheck,
  Upload,
  XCircle,
} from "lucide-react";
import { useAuth } from "@/hooks/useAuth";
import {
  ApiProblemError,
  confirmOrderPayment,
  getOrderDetail,
} from "@/lib/apiClient";
import type { OrderDetailResponse } from "@/lib/types";

const MAX_PROOF_BYTES = 2 * 1024 * 1024;
const ALLOWED_MIME_TYPES = new Set(["image/jpeg", "image/png", "image/webp"]);

function formatRupiah(amount: number): string {
  return new Intl.NumberFormat("id-ID", {
    style: "currency",
    currency: "IDR",
    maximumFractionDigits: 0,
  }).format(amount);
}

function formatCountdown(expiresAtIso: string, nowMs: number): { text: string; expired: boolean } {
  const target = new Date(expiresAtIso).getTime();
  if (Number.isNaN(target)) return { text: "-", expired: false };
  const diffSec = Math.floor((target - nowMs) / 1000);
  if (diffSec <= 0) return { text: "Waktu habis", expired: true };

  const hours = Math.floor(diffSec / 3600);
  const minutes = Math.floor((diffSec % 3600) / 60);
  const seconds = diffSec % 60;
  return {
    text: `${String(hours).padStart(2, "0")} jam ${String(minutes).padStart(2, "0")} menit ${String(seconds).padStart(2, "0")} detik`,
    expired: false,
  };
}

function OrderDetailContent() {
  const searchParams = useSearchParams();
  const orderId = searchParams.get("id") ?? "";
  const { user, loading: authLoading, refreshProfile } = useAuth();

  const [order, setOrder] = useState<OrderDetailResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [copiedAmount, setCopiedAmount] = useState<boolean>(false);
  const [proofFile, setProofFile] = useState<File | null>(null);
  const [proofError, setProofError] = useState<string | null>(null);
  const [notes, setNotes] = useState<string>("");
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [nowMs, setNowMs] = useState<number>(() => Date.now());

  const loadOrder = useCallback(async () => {
    if (!user || !orderId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setErrorMsg(null);
    try {
      const detail = await getOrderDetail(orderId);
      setOrder(detail);
      if (detail.status === "DISETUJUI") {
        void refreshProfile();
      }
    } catch (err) {
      if (err instanceof ApiProblemError) {
        setErrorMsg(err.detail);
      } else {
        setErrorMsg("Gagal memuat detail pesanan QRIS.");
      }
    } finally {
      setLoading(false);
    }
  }, [orderId, user, refreshProfile]);

  useEffect(() => {
    if (!authLoading) {
      void loadOrder();
    }
  }, [authLoading, loadOrder]);

  useEffect(() => {
    if (!order || order.status !== "MENUNGGU_PEMBAYARAN") return;
    const handle = setInterval(() => setNowMs(Date.now()), 1000);
    return () => clearInterval(handle);
  }, [order]);

  const handleCopyAmount = async () => {
    if (!order) return;
    try {
      await navigator.clipboard.writeText(String(order.payable_amount_idr));
      setCopiedAmount(true);
      setTimeout(() => setCopiedAmount(false), 2500);
    } catch {
      setCopiedAmount(false);
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setProofError(null);
    const file = e.target.files?.[0] ?? null;
    if (!file) {
      setProofFile(null);
      return;
    }
    if (!ALLOWED_MIME_TYPES.has(file.type)) {
      setProofError("Format file harus JPG, PNG, atau WebP.");
      setProofFile(null);
      e.target.value = "";
      return;
    }
    if (file.size > MAX_PROOF_BYTES) {
      setProofError("Ukuran file maksimal 2 MB.");
      setProofFile(null);
      e.target.value = "";
      return;
    }
    setProofFile(file);
  };

  const handleConfirmPayment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!order) return;
    setSubmitting(true);
    setSubmitError(null);
    try {
      const updated = await confirmOrderPayment(order.id, {
        proof: proofFile,
        notes: notes.trim() || undefined,
      });
      setOrder(updated);
      setProofFile(null);
      setNotes("");
    } catch (err) {
      if (err instanceof ApiProblemError) {
        setSubmitError(err.detail);
      } else {
        setSubmitError("Gagal mengirim konfirmasi pembayaran. Silakan coba lagi.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  if (authLoading || loading) {
    return (
      <div className="mx-auto max-w-[1200px] px-5 py-20 sm:px-8">
        <div className="flex items-center justify-center gap-3 rounded-[24px] bg-mist-gray p-12 text-slate-gray">
          <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />
          <span>Memuat instruksi pembayaran QRIS...</span>
        </div>
      </div>
    );
  }

  if (!user) {
    return (
      <div className="mx-auto max-w-[820px] px-5 py-20 text-center sm:px-8">
        <h1 className="font-editorial text-[34px] text-ink-black">Masuk diperlukan</h1>
        <p className="mt-2 text-[16px] text-slate-gray">
          Silakan masuk dengan akun Anda untuk melihat instruksi pembayaran pesanan ini.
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

  if (!orderId || errorMsg || !order) {
    return (
      <div className="mx-auto max-w-[820px] px-5 py-16 sm:px-8">
        <Link
          href="/orders/"
          className="inline-flex items-center gap-1.5 text-[15px] text-slate-gray hover:text-ink-black transition"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          Kembali ke Daftar Pesanan
        </Link>
        <div
          role="alert"
          className="mt-6 rounded-[24px] border border-sentiment-negative/30 bg-paper-white p-8"
        >
          <h1 className="text-[22px] font-medium text-ink-black">Pesanan tidak ditemukan</h1>
          <p className="mt-2 text-[15px] text-slate-gray">
            {errorMsg || "ID pesanan tidak valid atau bukan milik akun Anda."}
          </p>
          <Link
            href="/pricing/"
            className="mt-6 inline-flex items-center gap-2 rounded-full bg-ink-black px-5 py-2.5 text-sm text-paper-white hover:opacity-90 transition"
          >
            Buat Pesanan Baru
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>
      </div>
    );
  }

  const countdown = formatCountdown(order.expires_at, nowMs);

  return (
    <div className="mx-auto max-w-[1200px] px-5 pb-24 pt-10 sm:px-8 sm:pt-14">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          href="/orders/"
          className="inline-flex items-center gap-1.5 text-[15px] text-slate-gray hover:text-ink-black transition"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          Kembali ke Daftar Pesanan
        </Link>

        <span className="rounded-full bg-mist-gray px-3.5 py-1.5 font-mono text-xs text-ink-black">
          {order.order_code}
        </span>
      </div>

      {/* Header */}
      <header className="mt-6 max-w-3xl">
        <p className="text-sm text-ash-gray">Checkout Pembayaran QRIS Manual</p>
        <h1 className="font-editorial mt-2 text-[36px] leading-[1.18] tracking-[-0.015em] text-ink-black sm:text-[48px]">
          {order.plan_name}
        </h1>
      </header>

      {/* Status Banner untuk status selain MENUNGGU_PEMBAYARAN */}
      {order.status === "MENUNGGU_VERIFIKASI" && (
        <section className="mt-8 rounded-[24px] bg-blush-peach p-6 text-sienna-brown sm:p-8">
          <div className="flex items-start gap-3.5">
            <Clock className="mt-0.5 h-6 w-6 shrink-0" aria-hidden="true" />
            <div>
              <h2 className="text-[20px] font-medium">Menunggu Verifikasi Mutasi Admin</h2>
              <p className="mt-2 text-[15px] leading-relaxed opacity-90">
                Konfirmasi pembayaran Anda sudah kami terima. Admin akan mencocokkan nominal unik{" "}
                <strong>{formatRupiah(order.payable_amount_idr)}</strong> dengan mutasi rekening
                QRIS pada jam operasional <strong>{order.operational_hours}</strong>. Tidak ada
                bonus kredit sementara sebelum dana terkonfirmasi.
              </p>
              <div className="mt-5 flex flex-wrap gap-3">
                <a
                  href={order.whatsapp_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 rounded-full bg-ink-black px-5 py-2.5 text-sm text-paper-white hover:opacity-90 transition"
                >
                  <MessageCircle className="h-4 w-4" aria-hidden="true" />
                  Konfirmasi via WhatsApp
                  <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                </a>
                <button
                  type="button"
                  onClick={() => void loadOrder()}
                  className="inline-flex items-center gap-2 rounded-full border border-sienna-brown/40 px-4 py-2.5 text-sm text-sienna-brown hover:bg-paper-white/40 transition cursor-pointer"
                >
                  Cek Status Terbaru
                </button>
              </div>
            </div>
          </div>
        </section>
      )}

      {order.status === "DISETUJUI" && (
        <section className="mt-8 rounded-[24px] border border-sentiment-positive/30 bg-sentiment-positive/5 p-6 sm:p-8">
          <div className="flex items-start gap-3.5">
            <CheckCircle2
              className="mt-0.5 h-6 w-6 shrink-0 text-sentiment-positive"
              aria-hidden="true"
            />
            <div>
              <h2 className="text-[20px] font-medium text-ink-black">
                Pembayaran Disetujui &amp; Kredit Aktif
              </h2>
              <p className="mt-2 text-[15px] text-slate-gray">
                Pesanan <code>{order.order_code}</code> telah diverifikasi admin. Kredit/kuota
                sudah otomatis ditambahkan ke akun Anda.
              </p>
              <Link
                href="/"
                className="mt-5 inline-flex items-center gap-2 rounded-full bg-ink-black px-5 py-2.5 text-sm text-paper-white hover:opacity-90 transition"
              >
                Mulai Analisis Berita
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
            </div>
          </div>
        </section>
      )}

      {order.status === "DITOLAK" && (
        <section className="mt-8 rounded-[24px] border border-sentiment-negative/30 bg-sentiment-negative/5 p-6 sm:p-8">
          <div className="flex items-start gap-3.5">
            <XCircle
              className="mt-0.5 h-6 w-6 shrink-0 text-sentiment-negative"
              aria-hidden="true"
            />
            <div>
              <h2 className="text-[20px] font-medium text-ink-black">Pembayaran Ditolak</h2>
              <p className="mt-2 text-[15px] text-slate-gray">
                Alasan admin:{" "}
                <strong className="text-ink-black">
                  {order.rejection_reason || "Mutasi pembayaran tidak ditemukan."}
                </strong>
              </p>
              <div className="mt-5 flex flex-wrap gap-3">
                <a
                  href={order.whatsapp_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 rounded-full border border-ink-black px-5 py-2.5 text-sm text-ink-black hover:bg-fog-white transition"
                >
                  <MessageCircle className="h-4 w-4" aria-hidden="true" />
                  Hubungi Admin via WhatsApp
                </a>
                <Link
                  href="/pricing/"
                  className="inline-flex items-center gap-2 rounded-full bg-ink-black px-5 py-2.5 text-sm text-paper-white hover:opacity-90 transition"
                >
                  Buat Pesanan Baru
                </Link>
              </div>
            </div>
          </div>
        </section>
      )}

      {order.status === "KEDALUWARSA" && (
        <section className="mt-8 rounded-[24px] border border-hairline bg-fog-white p-6 sm:p-8">
          <h2 className="text-[20px] font-medium text-ink-black">Pesanan Kedaluwarsa</h2>
          <p className="mt-2 text-[15px] text-slate-gray">
            Batas waktu pembayaran 24 jam telah lewat. Silakan buat pesanan baru untuk mendapatkan
            kode unik yang baru.
          </p>
          <Link
            href="/pricing/"
            className="mt-5 inline-flex items-center gap-2 rounded-full bg-ink-black px-5 py-2.5 text-sm text-paper-white hover:opacity-90 transition"
          >
            Pilih Paket di Halaman Harga
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </section>
      )}

      {/* Grid 2 Kolom: Kiri = QRIS & Nominal Unik, Kanan = Konfirmasi & Upload Bukti */}
      <div className="mt-8 grid gap-6 lg:grid-cols-2">
        {/* Kolom 1: Kartu QRIS & Nominal Persis */}
        <section className="rounded-[24px] bg-mist-gray p-6 sm:p-8">
          <div className="flex items-center justify-between gap-2">
            <div>
              <p className="text-xs uppercase tracking-wider text-ash-gray">Nama Merchant Resmi</p>
              <h2 className="mt-1 text-[20px] font-medium text-ink-black">{order.merchant_name}</h2>
            </div>
            <QrCode className="h-6 w-6 text-slate-gray" aria-hidden="true" />
          </div>

          {/* Gambar QRIS Statis */}
          <div className="mt-6 flex flex-col items-center justify-center rounded-[20px] border border-hairline bg-paper-white p-6">
            {order.qris_image_url ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src={order.qris_image_url}
                alt={`Kode QRIS resmi ${order.merchant_name}`}
                className="max-h-[320px] w-auto rounded-[12px] object-contain"
              />
            ) : (
              <div className="py-10 text-center text-slate-gray">
                <QrCode className="mx-auto h-12 w-12 text-smoke-gray" aria-hidden="true" />
                <p className="mt-3 text-sm">
                  Gambar QRIS sedang disiapkan. Hubungi admin via WhatsApp bila kode tidak muncul.
                </p>
              </div>
            )}
          </div>

          {/* Nominal Unik Persis + Tombol Salin */}
          <div className="mt-6 rounded-[20px] border border-hairline bg-paper-white p-5">
            <p className="text-xs uppercase tracking-wider text-ash-gray">
              Transfer Tepat Sesuai Nominal Berikut
            </p>
            <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
              <p className="text-[32px] font-medium tracking-tight text-ink-black">
                {formatRupiah(order.payable_amount_idr)}
              </p>
              <button
                type="button"
                onClick={() => void handleCopyAmount()}
                className="inline-flex items-center gap-1.5 rounded-full border border-ink-black px-4 py-2 text-sm text-ink-black hover:bg-fog-white transition cursor-pointer"
              >
                {copiedAmount ? (
                  <>
                    <Check className="h-4 w-4 text-sentiment-positive" aria-hidden="true" />
                    Tersalin!
                  </>
                ) : (
                  <>
                    <Copy className="h-4 w-4" aria-hidden="true" />
                    Salin Nominal
                  </>
                )}
              </button>
            </div>
            <p className="mt-2 text-xs text-slate-gray">
              Harga dasar {formatRupiah(order.base_amount_idr)} dikurangi kode unik{" "}
              <strong className="text-ink-black">{order.unique_code} rupiah</strong> agar admin
              dapat mencocokkan mutasi pembayaran Anda secara akurat.
            </p>
          </div>

          {/* Countdown 24 Jam */}
          {order.status === "MENUNGGU_PEMBAYARAN" && (
            <div className="mt-4 flex items-center justify-between gap-3 rounded-[16px] bg-paper-white px-4 py-3 text-sm border border-hairline">
              <span className="inline-flex items-center gap-2 text-slate-gray">
                <Clock className="h-4 w-4" aria-hidden="true" />
                Batas waktu bayar
              </span>
              <span
                className={`font-medium ${
                  countdown.expired ? "text-sentiment-negative" : "text-ink-black"
                }`}
              >
                {countdown.text}
              </span>
            </div>
          )}
        </section>

        {/* Kolom 2: Konfirmasi Pembayaran + Upload Bukti + WA */}
        <section className="flex flex-col justify-between rounded-[24px] border border-hairline bg-paper-white p-6 sm:p-8">
          <div>
            <h2 className="text-[22px] font-medium text-ink-black">
              Langkah Konfirmasi Pembayaran
            </h2>
            <ol className="mt-3 list-decimal space-y-2 pl-5 text-[15px] leading-relaxed text-slate-gray">
              <li>
                Scan QRIS di samping melalui aplikasi e-wallet atau mobile banking Anda.
              </li>
              <li>
                Masukkan nominal <strong className="text-ink-black">persis</strong>{" "}
                {formatRupiah(order.payable_amount_idr)} (jangan dibulatkan).
              </li>
              <li>
                Setelah transfer berhasil, unggah bukti (opsional) lalu klik{" "}
                <strong className="text-ink-black">&ldquo;Saya Sudah Bayar&rdquo;</strong>.
              </li>
            </ol>

            {order.status === "MENUNGGU_PEMBAYARAN" ? (
              <form onSubmit={handleConfirmPayment} className="mt-6 space-y-4">
                <div>
                  <label
                    htmlFor="proof-upload"
                    className="block text-sm font-medium text-ink-black"
                  >
                    Bukti Transfer (Opsional &middot; JPG, PNG, WebP maks. 2 MB)
                  </label>
                  <label
                    htmlFor="proof-upload"
                    className="mt-2 flex cursor-pointer flex-col items-center justify-center rounded-[16px] border border-dashed border-ink-black/30 bg-fog-white px-4 py-6 text-center hover:bg-mist-gray transition"
                  >
                    <Upload className="h-5 w-5 text-slate-gray" aria-hidden="true" />
                    <span className="mt-2 text-sm text-ink-black">
                      {proofFile ? proofFile.name : "Pilih file gambar bukti transfer"}
                    </span>
                    <span className="mt-1 text-xs text-ash-gray">
                      {proofFile
                        ? `${(proofFile.size / 1024).toFixed(0)} KB`
                        : "Opsional — membantu mempercepat pengecekan admin"}
                    </span>
                    <input
                      id="proof-upload"
                      type="file"
                      accept="image/jpeg,image/png,image/webp"
                      onChange={handleFileChange}
                      className="sr-only"
                    />
                  </label>
                  {proofError && (
                    <p className="mt-1.5 text-xs text-sentiment-negative">{proofError}</p>
                  )}
                </div>

                <div>
                  <label htmlFor="order-notes" className="block text-sm font-medium text-ink-black">
                    Catatan untuk Admin (Opsional)
                  </label>
                  <input
                    id="order-notes"
                    type="text"
                    maxLength={300}
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    placeholder="Contoh: Transfer via QRIS BCA a.n. Budi"
                    className="mt-1.5 w-full rounded-[16px] border border-hairline bg-paper-white px-4 py-3 text-[15px] text-ink-black placeholder:text-smoke-gray focus:border-ink-black focus:outline-none"
                  />
                </div>

                {submitError && (
                  <div
                    role="alert"
                    className="flex items-start gap-2.5 rounded-[16px] border border-sentiment-negative/30 bg-sentiment-negative/5 p-3.5 text-sm text-sentiment-negative"
                  >
                    <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                    <span>{submitError}</span>
                  </div>
                )}

                <div className="flex flex-col gap-3 pt-2">
                  <button
                    type="submit"
                    disabled={submitting || countdown.expired}
                    className="inline-flex w-full items-center justify-center gap-2 rounded-full bg-ink-black px-6 py-3.5 text-[15px] text-paper-white hover:opacity-90 transition disabled:opacity-50 cursor-pointer"
                  >
                    {submitting ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                        Mengirim Konfirmasi...
                      </>
                    ) : (
                      <>
                        <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                        Saya Sudah Bayar
                      </>
                    )}
                  </button>

                  <a
                    href={order.whatsapp_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex w-full items-center justify-center gap-2 rounded-full border border-ink-black px-6 py-3 text-[15px] text-ink-black hover:bg-fog-white transition"
                  >
                    <MessageCircle className="h-4 w-4" aria-hidden="true" />
                    Konfirmasi via WhatsApp
                    <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                  </a>
                </div>
              </form>
            ) : (
              <div className="mt-6 space-y-4">
                {order.proof_url && (
                  <div className="rounded-[16px] border border-hairline bg-fog-white p-4">
                    <p className="inline-flex items-center gap-1.5 text-sm font-medium text-ink-black">
                      <ImageIcon className="h-4 w-4" aria-hidden="true" />
                      Bukti Transfer Terunggah
                    </p>
                    <a
                      href={order.proof_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="mt-2 inline-flex items-center gap-1.5 text-sm text-ink-black underline underline-offset-4"
                    >
                      Buka Gambar Bukti (Tautan Privat 5 Menit)
                      <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                    </a>
                  </div>
                )}

                <a
                  href={order.whatsapp_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex w-full items-center justify-center gap-2 rounded-full border border-ink-black px-6 py-3 text-[15px] text-ink-black hover:bg-fog-white transition"
                >
                  <MessageCircle className="h-4 w-4" aria-hidden="true" />
                  Hubungi Admin via WhatsApp
                  <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                </a>
              </div>
            )}
          </div>

          {/* Info Transparan Jam Operasional */}
          <div className="mt-8 rounded-[16px] bg-fog-white p-4 text-xs leading-relaxed text-slate-gray border border-hairline">
            <p className="inline-flex items-center gap-1.5 font-medium text-ink-black">
              <ShieldCheck className="h-4 w-4" aria-hidden="true" />
              Jam Operasional Verifikasi Admin
            </p>
            <p className="mt-1">
              Verifikasi manual dilakukan pada pukul{" "}
              <strong className="text-ink-black">{order.operational_hours}</strong>. Kredit hanya
              ditambahkan setelah mutasi dana masuk terkonfirmasi oleh admin (tanpa bonus kredit
              sementara).
            </p>
          </div>
        </section>
      </div>
    </div>
  );
}

export default function OrderDetailPage() {
  return (
    <Suspense
      fallback={
        <div className="mx-auto max-w-[1200px] px-5 py-20 text-center text-slate-gray sm:px-8">
          Memuat halaman checkout QRIS...
        </div>
      }
    >
      <OrderDetailContent />
    </Suspense>
  );
}

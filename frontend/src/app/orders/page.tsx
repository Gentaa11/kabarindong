"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  CheckCircle2,
  Clock,
  Loader2,
  Receipt,
  RefreshCw,
  XCircle,
} from "lucide-react";
import { useAuth } from "@/hooks/useAuth";
import { ApiProblemError, listUserOrders } from "@/lib/apiClient";
import type { OrderStatus, OrderSummary } from "@/lib/types";

function formatRupiah(amount: number): string {
  return new Intl.NumberFormat("id-ID", {
    style: "currency",
    currency: "IDR",
    maximumFractionDigits: 0,
  }).format(amount);
}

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

function OrderStatusBadge({ status }: { status: OrderStatus }) {
  switch (status) {
    case "DISETUJUI":
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full bg-sentiment-positive/10 px-3 py-1 text-xs font-medium text-sentiment-positive">
          <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
          Disetujui
        </span>
      );
    case "MENUNGGU_VERIFIKASI":
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full bg-blush-peach px-3 py-1 text-xs font-medium text-sienna-brown">
          <Clock className="h-3.5 w-3.5" aria-hidden="true" />
          Menunggu Verifikasi Admin
        </span>
      );
    case "MENUNGGU_PEMBAYARAN":
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full bg-mist-gray px-3 py-1 text-xs font-medium text-ink-black border border-hairline">
          <Clock className="h-3.5 w-3.5" aria-hidden="true" />
          Menunggu Pembayaran
        </span>
      );
    case "DITOLAK":
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full bg-sentiment-negative/10 px-3 py-1 text-xs font-medium text-sentiment-negative">
          <XCircle className="h-3.5 w-3.5" aria-hidden="true" />
          Ditolak
        </span>
      );
    case "KEDALUWARSA":
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full bg-sentiment-neutral/12 px-3 py-1 text-xs font-medium text-sentiment-neutral">
          <XCircle className="h-3.5 w-3.5" aria-hidden="true" />
          Kedaluwarsa
        </span>
      );
  }
}

export default function OrdersPage() {
  const { user, loading: authLoading } = useAuth();
  const [orders, setOrders] = useState<OrderSummary[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const loadOrders = useCallback(async () => {
    if (!user) {
      setOrders([]);
      setLoading(false);
      return;
    }
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await listUserOrders();
      setOrders(res.items);
    } catch (err) {
      if (err instanceof ApiProblemError) {
        setErrorMsg(err.detail);
      } else {
        setErrorMsg("Gagal memuat daftar pesanan Anda. Silakan coba lagi.");
      }
    } finally {
      setLoading(false);
    }
  }, [user]);

  useEffect(() => {
    if (!authLoading) {
      void loadOrders();
    }
  }, [authLoading, loadOrders]);

  return (
    <div className="mx-auto max-w-[1200px] px-5 pb-24 pt-12 sm:px-8 sm:pt-16">
      <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="text-sm text-ash-gray">Pembayaran QRIS Manual</p>
          <h1 className="font-editorial mt-2 text-[40px] leading-[1.2] tracking-[-0.015em] text-ink-black sm:text-[52px]">
            Daftar Pesanan
          </h1>
          <p className="mt-2 max-w-2xl text-[16px] leading-[1.5] text-slate-gray">
            Pantau status pembayaran QRIS paket kredit Anda dan buka kembali instruksi nominal
            unik sebelum masa berlaku 24 jam berakhir.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {user && (
            <button
              type="button"
              onClick={() => void loadOrders()}
              disabled={loading}
              className="inline-flex items-center gap-2 rounded-full border border-ink-black px-4 py-2.5 text-[14px] text-ink-black hover:bg-fog-white transition disabled:opacity-50 cursor-pointer"
            >
              <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} aria-hidden="true" />
              Muat Ulang
            </button>
          )}
          <Link
            href="/pricing/"
            className="inline-flex items-center gap-2 rounded-full bg-ink-black px-5 py-2.5 text-[15px] text-paper-white hover:opacity-90 transition"
          >
            Beli Paket Kredit
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>
      </header>

      {authLoading || loading ? (
        <div className="mt-12 flex items-center justify-center gap-3 rounded-[24px] bg-mist-gray p-12 text-slate-gray">
          <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />
          <span>Memuat daftar pesanan...</span>
        </div>
      ) : !user ? (
        <div className="mt-12 rounded-[24px] bg-mist-gray p-10 text-center">
          <Receipt className="mx-auto h-8 w-8 text-slate-gray" aria-hidden="true" />
          <h2 className="mt-4 text-[20px] font-medium text-ink-black">
            Masuk untuk melihat pesanan Anda
          </h2>
          <p className="mt-2 text-[15px] text-slate-gray">
            Daftar pesanan kredit dan instruksi QRIS hanya dapat diakses oleh pemilik akun.
          </p>
          <Link
            href="/login/"
            className="mt-6 inline-flex items-center gap-2 rounded-full bg-ink-black px-6 py-3 text-[15px] text-paper-white hover:opacity-90 transition"
          >
            Masuk / Daftar
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>
      ) : errorMsg ? (
        <div
          role="alert"
          className="mt-10 rounded-[24px] border border-sentiment-negative/30 bg-paper-white p-6"
        >
          <p className="text-[16px] font-medium text-ink-black">Gagal memuat pesanan</p>
          <p className="mt-1 text-[15px] text-slate-gray">{errorMsg}</p>
          <button
            type="button"
            onClick={() => void loadOrders()}
            className="mt-4 inline-flex items-center gap-2 rounded-full border border-ink-black px-4 py-2 text-sm text-ink-black hover:bg-fog-white transition cursor-pointer"
          >
            Coba Lagi
          </button>
        </div>
      ) : orders.length === 0 ? (
        <div className="mt-12 rounded-[24px] border border-hairline bg-fog-white p-10 text-center">
          <Receipt className="mx-auto h-8 w-8 text-slate-gray" aria-hidden="true" />
          <h2 className="mt-4 text-[20px] font-medium text-ink-black">Belum ada pesanan</h2>
          <p className="mt-2 text-[15px] text-slate-gray">
            Anda belum membuat pesanan paket kredit. Pilih paket sekali beli di halaman Harga.
          </p>
          <Link
            href="/pricing/"
            className="mt-6 inline-flex items-center gap-2 rounded-full bg-ink-black px-6 py-3 text-[15px] text-paper-white hover:opacity-90 transition"
          >
            Lihat Paket Kredit
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>
      ) : (
        <>
          {/* Desktop Table */}
          <div className="mt-10 hidden overflow-hidden rounded-[24px] border border-hairline bg-paper-white md:block">
            <table className="w-full border-collapse text-left">
              <thead>
                <tr className="border-b border-hairline bg-fog-white text-xs uppercase tracking-wider text-ash-gray">
                  <th className="px-6 py-4 font-medium">Nomor Pesanan</th>
                  <th className="px-4 py-4 font-medium">Paket</th>
                  <th className="px-4 py-4 font-medium">Nominal Bayar</th>
                  <th className="px-4 py-4 font-medium">Status</th>
                  <th className="px-4 py-4 font-medium">Dibuat</th>
                  <th className="px-6 py-4 text-right font-medium">Aksi</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-hairline text-[15px]">
                {orders.map((order) => (
                  <tr key={order.id} className="hover:bg-fog-white/80 transition">
                    <td className="px-6 py-4 font-mono text-sm text-ink-black">
                      {order.order_code}
                    </td>
                    <td className="px-4 py-4 text-ink-black font-medium">{order.plan_name}</td>
                    <td className="px-4 py-4">
                      <span className="font-medium text-ink-black">
                        {formatRupiah(order.payable_amount_idr)}
                      </span>
                      <p className="text-xs text-ash-gray">
                        Kode unik -{order.unique_code}
                      </p>
                    </td>
                    <td className="px-4 py-4">
                      <OrderStatusBadge status={order.status} />
                    </td>
                    <td className="whitespace-nowrap px-4 py-4 text-sm text-slate-gray">
                      {formatDateTimeId(order.created_at)}
                    </td>
                    <td className="whitespace-nowrap px-6 py-4 text-right">
                      <Link
                        href={`/orders/detail/?id=${encodeURIComponent(order.id)}`}
                        className="inline-flex items-center gap-1.5 rounded-full border border-ink-black px-4 py-1.5 text-sm text-ink-black hover:bg-ink-black hover:text-paper-white transition"
                      >
                        {order.status === "MENUNGGU_PEMBAYARAN" ? "Lanjut Bayar" : "Lihat Detail"}
                        <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Mobile Cards */}
          <div className="mt-8 space-y-4 md:hidden">
            {orders.map((order) => (
              <article key={order.id} className="rounded-[24px] bg-mist-gray p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono text-xs text-slate-gray">{order.order_code}</span>
                  <OrderStatusBadge status={order.status} />
                </div>

                <h2 className="mt-3 text-[18px] font-medium text-ink-black">{order.plan_name}</h2>
                <p className="mt-1 text-[22px] font-medium text-ink-black">
                  {formatRupiah(order.payable_amount_idr)}
                </p>
                <p className="text-xs text-slate-gray">
                  Harga dasar {formatRupiah(order.base_amount_idr)} &minus; kode unik{" "}
                  {order.unique_code} &middot; {formatDateTimeId(order.created_at)}
                </p>

                <div className="mt-4 pt-3.5 border-t border-hairline">
                  <Link
                    href={`/orders/detail/?id=${encodeURIComponent(order.id)}`}
                    className="inline-flex w-full items-center justify-center gap-1.5 rounded-full bg-ink-black px-4 py-2.5 text-sm text-paper-white hover:opacity-90 transition"
                  >
                    {order.status === "MENUNGGU_PEMBAYARAN" ? "Lanjut Bayar" : "Lihat Detail"}
                    <ArrowRight className="h-4 w-4" aria-hidden="true" />
                  </Link>
                </div>
              </article>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

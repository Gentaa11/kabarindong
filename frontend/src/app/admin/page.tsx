"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
  FileSearch,
  Loader2,
  Receipt,
  RefreshCw,
  Shield,
  Users,
  XCircle,
} from "lucide-react";
import { useAuth } from "@/hooks/useAuth";
import {
  ApiProblemError,
  approveAdminOrder,
  approveAdminPartner,
  listAdminAuditLogs,
  listAdminOrders,
  listAdminPartners,
  listPlans,
  rejectAdminOrder,
  rejectAdminPartner,
} from "@/lib/apiClient";
import type {
  AuditLogItem,
  OrderDetailResponse,
  OrderStatus,
  OrganizationResponse,
  OrganizationStatus,
  PlanItem,
} from "@/lib/types";

type AdminTab = "orders" | "partners" | "audit";

const ORDER_STATUSES: { value: OrderStatus; label: string }[] = [
  { value: "MENUNGGU_VERIFIKASI", label: "Menunggu Verifikasi" },
  { value: "MENUNGGU_PEMBAYARAN", label: "Menunggu Bayar" },
  { value: "DISETUJUI", label: "Disetujui" },
  { value: "DITOLAK", label: "Ditolak" },
  { value: "KEDALUWARSA", label: "Kedaluwarsa" },
];

const PARTNER_STATUSES: { value: OrganizationStatus | "ALL"; label: string }[] = [
  { value: "PENDING", label: "Menunggu (PENDING)" },
  { value: "APPROVED", label: "Disetujui" },
  { value: "REJECTED", label: "Ditolak" },
  { value: "ALL", label: "Semua" },
];

function formatRupiah(amount: number): string {
  return new Intl.NumberFormat("id-ID", {
    style: "currency",
    currency: "IDR",
    maximumFractionDigits: 0,
  }).format(amount);
}

function formatDateTimeId(iso: string | null | undefined): string {
  if (!iso) return "-";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return new Intl.DateTimeFormat("id-ID", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(d);
}

export default function AdminDashboardPage() {
  const { user, loading: authLoading, profileLoading, isAdmin } = useAuth();

  const [activeTab, setActiveTab] = useState<AdminTab>("orders");
  const [feedback, setFeedback] = useState<{ type: "ok" | "err"; text: string } | null>(null);

  // Orders tab state
  const [orderStatus, setOrderStatus] = useState<OrderStatus>("MENUNGGU_VERIFIKASI");
  const [orderPage, setOrderPage] = useState(1);
  const [orders, setOrders] = useState<OrderDetailResponse[]>([]);
  const [ordersTotal, setOrdersTotal] = useState(0);
  const [ordersTotalPages, setOrdersTotalPages] = useState(1);
  const [loadingOrders, setLoadingOrders] = useState(false);
  const [rejectingOrderId, setRejectingOrderId] = useState<string | null>(null);
  const [orderRejectReason, setOrderRejectReason] = useState("");
  const [busyOrderId, setBusyOrderId] = useState<string | null>(null);

  // Partners tab state
  const [partnerStatus, setPartnerStatus] = useState<OrganizationStatus | "ALL">("PENDING");
  const [partnerPage, setPartnerPage] = useState(1);
  const [partners, setPartners] = useState<OrganizationResponse[]>([]);
  const [partnersTotal, setPartnersTotal] = useState(0);
  const [partnersTotalPages, setPartnersTotalPages] = useState(1);
  const [loadingPartners, setLoadingPartners] = useState(false);
  const [apiPlans, setApiPlans] = useState<PlanItem[]>([]);
  const [approvingOrgId, setApprovingOrgId] = useState<string | null>(null);
  const [selectedPlanId, setSelectedPlanId] = useState<string>("");
  const [customQuota, setCustomQuota] = useState<string>("");
  const [rejectingOrgId, setRejectingOrgId] = useState<string | null>(null);
  const [partnerRejectReason, setPartnerRejectReason] = useState("");
  const [busyOrgId, setBusyOrgId] = useState<string | null>(null);

  // Audit logs tab state
  const [auditPage, setAuditPage] = useState(1);
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);
  const [auditTotal, setAuditTotal] = useState(0);
  const [auditTotalPages, setAuditTotalPages] = useState(1);
  const [loadingAudit, setLoadingAudit] = useState(false);

  const loadOrders = useCallback(async () => {
    if (!isAdmin) return;
    setLoadingOrders(true);
    try {
      const res = await listAdminOrders({ status: orderStatus, page: orderPage, page_size: 15 });
      setOrders(res.items);
      setOrdersTotal(res.total_items);
      setOrdersTotalPages(Math.max(1, res.total_pages));
    } catch (err) {
      setFeedback({
        type: "err",
        text: err instanceof ApiProblemError ? err.detail : "Gagal memuat antrean pesanan QRIS.",
      });
    } finally {
      setLoadingOrders(false);
    }
  }, [isAdmin, orderStatus, orderPage]);

  const loadPartners = useCallback(async () => {
    if (!isAdmin) return;
    setLoadingPartners(true);
    try {
      const [partnersRes, plansRes] = await Promise.all([
        listAdminPartners({
          status: partnerStatus === "ALL" ? undefined : partnerStatus,
          page: partnerPage,
          page_size: 15,
        }),
        listPlans("api"),
      ]);
      setPartners(partnersRes.items);
      setPartnersTotal(partnersRes.total_items);
      setPartnersTotalPages(Math.max(1, partnersRes.total_pages));
      const activeApiPlans = plansRes.items.filter((p) => p.is_active);
      setApiPlans(activeApiPlans);
      if (!selectedPlanId && activeApiPlans.length > 0) {
        setSelectedPlanId(activeApiPlans[0].id);
      }
    } catch (err) {
      setFeedback({
        type: "err",
        text: err instanceof ApiProblemError ? err.detail : "Gagal memuat daftar mitra API.",
      });
    } finally {
      setLoadingPartners(false);
    }
  }, [isAdmin, partnerStatus, partnerPage, selectedPlanId]);

  const loadAuditLogs = useCallback(async () => {
    if (!isAdmin) return;
    setLoadingAudit(true);
    try {
      const res = await listAdminAuditLogs({ page: auditPage, page_size: 20 });
      setAuditLogs(res.items);
      setAuditTotal(res.total_items);
      setAuditTotalPages(Math.max(1, res.total_pages));
    } catch (err) {
      setFeedback({
        type: "err",
        text: err instanceof ApiProblemError ? err.detail : "Gagal memuat log audit admin.",
      });
    } finally {
      setLoadingAudit(false);
    }
  }, [isAdmin, auditPage]);

  useEffect(() => {
    if (authLoading || profileLoading || !isAdmin) return;
    if (activeTab === "orders") void loadOrders();
    if (activeTab === "partners") void loadPartners();
    if (activeTab === "audit") void loadAuditLogs();
  }, [
    authLoading,
    profileLoading,
    isAdmin,
    activeTab,
    loadOrders,
    loadPartners,
    loadAuditLogs,
  ]);

  const handleApproveOrder = async (order: OrderDetailResponse) => {
    setBusyOrderId(order.id);
    setFeedback(null);
    try {
      await approveAdminOrder(order.id);
      setFeedback({
        type: "ok",
        text: `Pesanan ${order.order_code} (${formatRupiah(order.payable_amount_idr)}) disetujui. Kredit otomatis ditambahkan.`,
      });
      await loadOrders();
    } catch (err) {
      setFeedback({
        type: "err",
        text: err instanceof ApiProblemError ? err.detail : "Gagal menyetujui pesanan.",
      });
    } finally {
      setBusyOrderId(null);
    }
  };

  const handleRejectOrder = async (order: OrderDetailResponse) => {
    if (orderRejectReason.trim().length < 5) {
      setFeedback({ type: "err", text: "Alasan penolakan minimal 5 karakter." });
      return;
    }
    setBusyOrderId(order.id);
    setFeedback(null);
    try {
      await rejectAdminOrder(order.id, { reason: orderRejectReason.trim() });
      setFeedback({ type: "ok", text: `Pesanan ${order.order_code} ditolak.` });
      setRejectingOrderId(null);
      setOrderRejectReason("");
      await loadOrders();
    } catch (err) {
      setFeedback({
        type: "err",
        text: err instanceof ApiProblemError ? err.detail : "Gagal menolak pesanan.",
      });
    } finally {
      setBusyOrderId(null);
    }
  };

  const handleApprovePartner = async (org: OrganizationResponse) => {
    if (!selectedPlanId) {
      setFeedback({ type: "err", text: "Pilih paket API terlebih dahulu." });
      return;
    }
    const parsedQuota = customQuota.trim() ? Number.parseInt(customQuota.trim(), 10) : null;
    if (parsedQuota !== null && (!Number.isFinite(parsedQuota) || parsedQuota < 1)) {
      setFeedback({ type: "err", text: "Kuota kustom harus berupa angka positif." });
      return;
    }
    setBusyOrgId(org.id);
    setFeedback(null);
    try {
      await approveAdminPartner(org.id, {
        plan_id: selectedPlanId,
        api_quota_total: parsedQuota,
      });
      setFeedback({ type: "ok", text: `Mitra "${org.name}" disetujui dan siap menerbitkan API key.` });
      setApprovingOrgId(null);
      setCustomQuota("");
      await loadPartners();
    } catch (err) {
      setFeedback({
        type: "err",
        text: err instanceof ApiProblemError ? err.detail : "Gagal menyetujui mitra API.",
      });
    } finally {
      setBusyOrgId(null);
    }
  };

  const handleRejectPartner = async (org: OrganizationResponse) => {
    if (partnerRejectReason.trim().length < 5) {
      setFeedback({ type: "err", text: "Alasan penolakan minimal 5 karakter." });
      return;
    }
    setBusyOrgId(org.id);
    setFeedback(null);
    try {
      await rejectAdminPartner(org.id, { reason: partnerRejectReason.trim() });
      setFeedback({ type: "ok", text: `Pengajuan mitra "${org.name}" ditolak.` });
      setRejectingOrgId(null);
      setPartnerRejectReason("");
      await loadPartners();
    } catch (err) {
      setFeedback({
        type: "err",
        text: err instanceof ApiProblemError ? err.detail : "Gagal menolak pengajuan mitra.",
      });
    } finally {
      setBusyOrgId(null);
    }
  };

  if (authLoading || profileLoading) {
    return (
      <div className="mx-auto max-w-[1200px] px-5 py-20 sm:px-8">
        <div className="flex items-center justify-center gap-3 rounded-[24px] bg-mist-gray p-12 text-slate-gray">
          <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />
          <span>Memverifikasi hak akses admin...</span>
        </div>
      </div>
    );
  }

  if (!user) {
    return (
      <div className="mx-auto max-w-[820px] px-5 py-20 text-center sm:px-8">
        <Shield className="mx-auto h-8 w-8 text-slate-gray" aria-hidden="true" />
        <h1 className="font-editorial mt-4 text-[34px] text-ink-black">Masuk sebagai Admin</h1>
        <p className="mt-2 text-[15px] text-slate-gray">
          Halaman ini hanya tersedia untuk akun dengan peran <code>admin</code>.
        </p>
        <Link
          href="/login/"
          className="mt-6 inline-flex items-center rounded-full bg-ink-black px-6 py-3 text-sm text-paper-white hover:opacity-90 transition"
        >
          Masuk
        </Link>
      </div>
    );
  }

  if (!isAdmin) {
    return (
      <div className="mx-auto max-w-[820px] px-5 py-20 text-center sm:px-8">
        <Shield className="mx-auto h-8 w-8 text-sentiment-negative" aria-hidden="true" />
        <h1 className="font-editorial mt-4 text-[34px] text-ink-black">Akses Ditolak (403)</h1>
        <p className="mt-2 text-[15px] text-slate-gray">
          Akun <code>{user.email}</code> tidak memiliki peran <code>admin</code>.
        </p>
        <Link
          href="/"
          className="mt-6 inline-flex items-center rounded-full border border-ink-black px-6 py-2.5 text-sm text-ink-black hover:bg-fog-white transition"
        >
          Kembali ke Beranda
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-[1200px] px-5 pb-24 pt-12 sm:px-8 sm:pt-16">
      <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="text-sm text-ash-gray">Dashboard Operasional Admin</p>
          <h1 className="font-editorial mt-2 text-[40px] leading-[1.18] tracking-[-0.015em] text-ink-black sm:text-[52px]">
            Verifikasi QRIS &amp; Mitra API
          </h1>
          <p className="mt-2 text-[15px] text-slate-gray">
            Setujui pesanan hanya setelah mutasi rekening QRIS terkonfirmasi masuk. Semua tindakan
            tercatat permanen di Log Audit.
          </p>
        </div>

        <button
          type="button"
          onClick={() => {
            if (activeTab === "orders") void loadOrders();
            if (activeTab === "partners") void loadPartners();
            if (activeTab === "audit") void loadAuditLogs();
          }}
          className="inline-flex shrink-0 items-center gap-2 rounded-full border border-ink-black px-4 py-2 text-sm text-ink-black hover:bg-fog-white transition cursor-pointer"
        >
          <RefreshCw className="h-4 w-4" aria-hidden="true" />
          Muat Ulang
        </button>
      </header>

      {/* Main Tabs */}
      <div className="mt-8 flex flex-wrap gap-2" role="tablist">
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "orders"}
          onClick={() => {
            setActiveTab("orders");
            setFeedback(null);
          }}
          className={`inline-flex items-center gap-2 rounded-full px-5 py-2.5 text-[15px] transition cursor-pointer ${
            activeTab === "orders"
              ? "bg-ink-black text-paper-white"
              : "bg-mist-gray text-ink-black hover:bg-fog-white"
          }`}
        >
          <Receipt className="h-4 w-4" aria-hidden="true" />
          Antrean Pesanan QRIS
        </button>

        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "partners"}
          onClick={() => {
            setActiveTab("partners");
            setFeedback(null);
          }}
          className={`inline-flex items-center gap-2 rounded-full px-5 py-2.5 text-[15px] transition cursor-pointer ${
            activeTab === "partners"
              ? "bg-ink-black text-paper-white"
              : "bg-mist-gray text-ink-black hover:bg-fog-white"
          }`}
        >
          <Users className="h-4 w-4" aria-hidden="true" />
          Pengajuan Mitra API
        </button>

        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "audit"}
          onClick={() => {
            setActiveTab("audit");
            setFeedback(null);
          }}
          className={`inline-flex items-center gap-2 rounded-full px-5 py-2.5 text-[15px] transition cursor-pointer ${
            activeTab === "audit"
              ? "bg-ink-black text-paper-white"
              : "bg-mist-gray text-ink-black hover:bg-fog-white"
          }`}
        >
          <FileSearch className="h-4 w-4" aria-hidden="true" />
          Log Audit
        </button>
      </div>

      {feedback && (
        <div
          role="status"
          className={`mt-6 flex items-start justify-between gap-4 rounded-[20px] border px-5 py-4 text-sm ${
            feedback.type === "ok"
              ? "border-sentiment-positive/30 bg-sentiment-positive/5 text-ink-black"
              : "border-sentiment-negative/30 bg-sentiment-negative/5 text-sentiment-negative"
          }`}
        >
          <div className="flex items-start gap-2.5">
            {feedback.type === "ok" ? (
              <CheckCircle2
                className="mt-0.5 h-4 w-4 shrink-0 text-sentiment-positive"
                aria-hidden="true"
              />
            ) : (
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            )}
            <span>{feedback.text}</span>
          </div>
          <button
            type="button"
            onClick={() => setFeedback(null)}
            className="text-xs underline underline-offset-4 cursor-pointer"
          >
            Tutup
          </button>
        </div>
      )}

      {/* TAB 1: ANTREAN PESANAN QRIS */}
      {activeTab === "orders" && (
        <section className="mt-8 space-y-6">
          <div className="flex flex-wrap items-center gap-2 rounded-[20px] bg-mist-gray p-3">
            {ORDER_STATUSES.map((st) => (
              <button
                key={st.value}
                type="button"
                onClick={() => {
                  setOrderStatus(st.value);
                  setOrderPage(1);
                }}
                className={`rounded-full px-4 py-1.5 text-sm transition cursor-pointer ${
                  orderStatus === st.value
                    ? "bg-ink-black text-paper-white"
                    : "bg-paper-white text-ink-black hover:bg-fog-white"
                }`}
              >
                {st.label}
              </button>
            ))}
          </div>

          {loadingOrders ? (
            <div className="flex items-center justify-center gap-2 rounded-[24px] bg-fog-white border border-hairline p-12 text-slate-gray">
              <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />
              <span>Memuat pesanan QRIS...</span>
            </div>
          ) : orders.length === 0 ? (
            <div className="rounded-[24px] border border-hairline bg-fog-white p-10 text-center text-slate-gray">
              Tidak ada pesanan dengan status <code>{orderStatus}</code>.
            </div>
          ) : (
            <div className="space-y-4">
              {orders.map((order) => (
                <article
                  key={order.id}
                  className="rounded-[24px] border border-hairline bg-paper-white p-6"
                >
                  <div className="flex flex-col justify-between gap-4 md:flex-row md:items-start">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-sm font-medium text-ink-black">
                          {order.order_code}
                        </span>
                        <span className="rounded-full bg-mist-gray px-3 py-0.5 text-xs text-ink-black">
                          {order.status}
                        </span>
                      </div>
                      <h2 className="mt-2 text-[19px] font-medium text-ink-black">
                        {order.plan_name} &middot; {formatRupiah(order.payable_amount_idr)}
                      </h2>
                      <p className="mt-1 text-xs text-slate-gray">
                        Dasar {formatRupiah(order.base_amount_idr)} &minus; kode unik{" "}
                        {order.unique_code} &middot; Dibuat {formatDateTimeId(order.created_at)}
                      </p>
                      {order.rejection_reason && (
                        <p className="mt-2 text-sm text-sentiment-negative">
                          Alasan penolakan: {order.rejection_reason}
                        </p>
                      )}
                      {order.proof_url && (
                        <a
                          href={order.proof_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="mt-3 inline-flex items-center gap-1.5 text-sm text-ink-black underline underline-offset-4"
                        >
                          Lihat Gambar Bukti Transfer (Signed URL 5 Menit)
                          <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                        </a>
                      )}
                    </div>

                    {order.status === "MENUNGGU_VERIFIKASI" && (
                      <div className="flex flex-wrap gap-2">
                        <button
                          type="button"
                          disabled={busyOrderId === order.id}
                          onClick={() => void handleApproveOrder(order)}
                          className="inline-flex items-center gap-1.5 rounded-full bg-sentiment-positive px-5 py-2 text-sm text-paper-white hover:opacity-90 transition disabled:opacity-50 cursor-pointer"
                        >
                          {busyOrderId === order.id ? (
                            <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                          ) : (
                            <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                          )}
                          Setujui &amp; Tambah Kredit
                        </button>
                        <button
                          type="button"
                          disabled={busyOrderId === order.id}
                          onClick={() => {
                            setRejectingOrderId(rejectingOrderId === order.id ? null : order.id);
                            setOrderRejectReason("");
                          }}
                          className="inline-flex items-center gap-1.5 rounded-full border border-sentiment-negative/50 px-5 py-2 text-sm text-sentiment-negative hover:bg-sentiment-negative/10 transition cursor-pointer"
                        >
                          <XCircle className="h-4 w-4" aria-hidden="true" />
                          Tolak
                        </button>
                      </div>
                    )}
                  </div>

                  {rejectingOrderId === order.id && (
                    <div className="mt-4 flex flex-col gap-3 rounded-[16px] bg-fog-white p-4 sm:flex-row">
                      <input
                        type="text"
                        value={orderRejectReason}
                        onChange={(e) => setOrderRejectReason(e.target.value)}
                        placeholder="Tulis alasan penolakan wajib (min. 5 karakter)..."
                        className="flex-1 rounded-[12px] border border-hairline bg-paper-white px-3.5 py-2 text-sm text-ink-black focus:border-ink-black focus:outline-none"
                      />
                      <button
                        type="button"
                        disabled={busyOrderId === order.id}
                        onClick={() => void handleRejectOrder(order)}
                        className="rounded-full bg-sentiment-negative px-5 py-2 text-sm text-paper-white hover:opacity-90 transition disabled:opacity-50 cursor-pointer"
                      >
                        Konfirmasi Tolak
                      </button>
                    </div>
                  )}
                </article>
              ))}

              <div className="flex items-center justify-between pt-2 text-sm text-slate-gray">
                <span>
                  Total: {ordersTotal} pesanan (Halaman {orderPage} dari {ordersTotalPages})
                </span>
                <div className="flex gap-2">
                  <button
                    type="button"
                    disabled={orderPage <= 1}
                    onClick={() => setOrderPage((p) => Math.max(1, p - 1))}
                    className="inline-flex items-center gap-1 rounded-full border border-ink-black px-3.5 py-1.5 text-ink-black disabled:opacity-40 cursor-pointer"
                  >
                    <ChevronLeft className="h-4 w-4" aria-hidden="true" />
                    Sebelumnya
                  </button>
                  <button
                    type="button"
                    disabled={orderPage >= ordersTotalPages}
                    onClick={() => setOrderPage((p) => Math.min(ordersTotalPages, p + 1))}
                    className="inline-flex items-center gap-1 rounded-full border border-ink-black px-3.5 py-1.5 text-ink-black disabled:opacity-40 cursor-pointer"
                  >
                    Berikutnya
                    <ChevronRight className="h-4 w-4" aria-hidden="true" />
                  </button>
                </div>
              </div>
            </div>
          )}
        </section>
      )}

      {/* TAB 2: PENGAJUAN MITRA API */}
      {activeTab === "partners" && (
        <section className="mt-8 space-y-6">
          <div className="flex flex-wrap items-center gap-2 rounded-[20px] bg-mist-gray p-3">
            {PARTNER_STATUSES.map((st) => (
              <button
                key={st.value}
                type="button"
                onClick={() => {
                  setPartnerStatus(st.value);
                  setPartnerPage(1);
                }}
                className={`rounded-full px-4 py-1.5 text-sm transition cursor-pointer ${
                  partnerStatus === st.value
                    ? "bg-ink-black text-paper-white"
                    : "bg-paper-white text-ink-black hover:bg-fog-white"
                }`}
              >
                {st.label}
              </button>
            ))}
          </div>

          {loadingPartners ? (
            <div className="flex items-center justify-center gap-2 rounded-[24px] bg-fog-white border border-hairline p-12 text-slate-gray">
              <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />
              <span>Memuat pengajuan mitra API...</span>
            </div>
          ) : partners.length === 0 ? (
            <div className="rounded-[24px] border border-hairline bg-fog-white p-10 text-center text-slate-gray">
              Tidak ada organisasi mitra pada filter ini.
            </div>
          ) : (
            <div className="space-y-4">
              {partners.map((org) => (
                <article
                  key={org.id}
                  className="rounded-[24px] border border-hairline bg-paper-white p-6"
                >
                  <div className="flex flex-col justify-between gap-4 md:flex-row md:items-start">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <h2 className="text-[20px] font-medium text-ink-black">{org.name}</h2>
                        <span className="rounded-full bg-mist-gray px-3 py-0.5 text-xs text-ink-black">
                          {org.status}
                        </span>
                      </div>
                      <p className="mt-1 text-sm text-slate-gray">
                        Kuota: {org.api_quota_used.toLocaleString("id-ID")} /{" "}
                        {org.api_quota_total.toLocaleString("id-ID")} &middot; Rate limit:{" "}
                        {org.rate_limit_per_minute} req/mnt &middot; Dibuat:{" "}
                        {formatDateTimeId(org.created_at)}
                      </p>
                      {org.rejection_reason && (
                        <p className="mt-2 text-sm text-sentiment-negative">
                          Alasan penolakan: {org.rejection_reason}
                        </p>
                      )}
                    </div>

                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        onClick={() => {
                          setApprovingOrgId(approvingOrgId === org.id ? null : org.id);
                          setRejectingOrgId(null);
                        }}
                        className="inline-flex items-center gap-1.5 rounded-full bg-ink-black px-5 py-2 text-sm text-paper-white hover:opacity-90 transition cursor-pointer"
                      >
                        <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                        {org.status === "APPROVED" ? "Atur Kuota / Paket" : "Setujui Mitra"}
                      </button>

                      {org.status !== "REJECTED" && (
                        <button
                          type="button"
                          onClick={() => {
                            setRejectingOrgId(rejectingOrgId === org.id ? null : org.id);
                            setApprovingOrgId(null);
                            setPartnerRejectReason("");
                          }}
                          className="inline-flex items-center gap-1.5 rounded-full border border-sentiment-negative/50 px-5 py-2 text-sm text-sentiment-negative hover:bg-sentiment-negative/10 transition cursor-pointer"
                        >
                          <XCircle className="h-4 w-4" aria-hidden="true" />
                          Tolak
                        </button>
                      )}
                    </div>
                  </div>

                  {approvingOrgId === org.id && (
                    <div className="mt-4 grid gap-3 rounded-[16px] bg-fog-white p-4 sm:grid-cols-3">
                      <div>
                        <label className="block text-xs font-medium text-ink-black">
                          Paket API
                        </label>
                        <select
                          value={selectedPlanId}
                          onChange={(e) => setSelectedPlanId(e.target.value)}
                          className="mt-1 w-full rounded-[12px] border border-hairline bg-paper-white px-3 py-2 text-sm text-ink-black"
                        >
                          {apiPlans.map((p) => (
                            <option key={p.id} value={p.id}>
                              {p.name} ({p.credits_or_quota.toLocaleString("id-ID")} req)
                            </option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label className="block text-xs font-medium text-ink-black">
                          Kuota Kustom (opsional)
                        </label>
                        <input
                          type="number"
                          min={1}
                          value={customQuota}
                          onChange={(e) => setCustomQuota(e.target.value)}
                          placeholder="Ikuti default paket"
                          className="mt-1 w-full rounded-[12px] border border-hairline bg-paper-white px-3 py-2 text-sm text-ink-black"
                        />
                      </div>
                      <div className="flex items-end">
                        <button
                          type="button"
                          disabled={busyOrgId === org.id}
                          onClick={() => void handleApprovePartner(org)}
                          className="w-full rounded-full bg-sentiment-positive px-5 py-2 text-sm text-paper-white hover:opacity-90 transition disabled:opacity-50 cursor-pointer"
                        >
                          {busyOrgId === org.id ? "Menyimpan..." : "Simpan & Setujui"}
                        </button>
                      </div>
                    </div>
                  )}

                  {rejectingOrgId === org.id && (
                    <div className="mt-4 flex flex-col gap-3 rounded-[16px] bg-fog-white p-4 sm:flex-row">
                      <input
                        type="text"
                        value={partnerRejectReason}
                        onChange={(e) => setPartnerRejectReason(e.target.value)}
                        placeholder="Alasan penolakan pengajuan mitra (min. 5 karakter)..."
                        className="flex-1 rounded-[12px] border border-hairline bg-paper-white px-3.5 py-2 text-sm text-ink-black"
                      />
                      <button
                        type="button"
                        disabled={busyOrgId === org.id}
                        onClick={() => void handleRejectPartner(org)}
                        className="rounded-full bg-sentiment-negative px-5 py-2 text-sm text-paper-white hover:opacity-90 transition disabled:opacity-50 cursor-pointer"
                      >
                        Konfirmasi Tolak
                      </button>
                    </div>
                  )}
                </article>
              ))}

              <div className="flex items-center justify-between pt-2 text-sm text-slate-gray">
                <span>
                  Total: {partnersTotal} organisasi (Halaman {partnerPage} dari {partnersTotalPages})
                </span>
                <div className="flex gap-2">
                  <button
                    type="button"
                    disabled={partnerPage <= 1}
                    onClick={() => setPartnerPage((p) => Math.max(1, p - 1))}
                    className="inline-flex items-center gap-1 rounded-full border border-ink-black px-3.5 py-1.5 text-ink-black disabled:opacity-40 cursor-pointer"
                  >
                    <ChevronLeft className="h-4 w-4" aria-hidden="true" />
                    Sebelumnya
                  </button>
                  <button
                    type="button"
                    disabled={partnerPage >= partnersTotalPages}
                    onClick={() => setPartnerPage((p) => Math.min(partnersTotalPages, p + 1))}
                    className="inline-flex items-center gap-1 rounded-full border border-ink-black px-3.5 py-1.5 text-ink-black disabled:opacity-40 cursor-pointer"
                  >
                    Berikutnya
                    <ChevronRight className="h-4 w-4" aria-hidden="true" />
                  </button>
                </div>
              </div>
            </div>
          )}
        </section>
      )}

      {/* TAB 3: LOG AUDIT */}
      {activeTab === "audit" && (
        <section className="mt-8 space-y-6">
          {loadingAudit ? (
            <div className="flex items-center justify-center gap-2 rounded-[24px] bg-fog-white border border-hairline p-12 text-slate-gray">
              <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />
              <span>Memuat log audit...</span>
            </div>
          ) : auditLogs.length === 0 ? (
            <div className="rounded-[24px] border border-hairline bg-fog-white p-10 text-center text-slate-gray">
              Belum ada tindakan admin tercatat di Log Audit.
            </div>
          ) : (
            <>
              <div className="overflow-x-auto rounded-[24px] border border-hairline bg-paper-white">
                <table className="w-full border-collapse text-left text-sm">
                  <thead>
                    <tr className="border-b border-hairline bg-fog-white text-xs uppercase tracking-wider text-ash-gray">
                      <th className="px-5 py-3.5 font-medium">Waktu</th>
                      <th className="px-4 py-3.5 font-medium">Aksi</th>
                      <th className="px-4 py-3.5 font-medium">Target</th>
                      <th className="px-5 py-3.5 font-medium">Metadata</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-hairline">
                    {auditLogs.map((log) => (
                      <tr key={log.id} className="hover:bg-fog-white/80">
                        <td className="whitespace-nowrap px-5 py-3.5 text-slate-gray">
                          {formatDateTimeId(log.created_at)}
                        </td>
                        <td className="px-4 py-3.5">
                          <code className="rounded-full bg-mist-gray px-2.5 py-0.5 text-xs text-ink-black">
                            {log.action}
                          </code>
                        </td>
                        <td className="px-4 py-3.5 text-ink-black">
                          <span className="text-xs uppercase text-ash-gray">{log.target_type}</span>
                          <p className="font-mono text-xs">{log.target_id}</p>
                        </td>
                        <td className="px-5 py-3.5 font-mono text-xs text-slate-gray">
                          {JSON.stringify(log.metadata)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="flex items-center justify-between pt-2 text-sm text-slate-gray">
                <span>
                  Total: {auditTotal} entri (Halaman {auditPage} dari {auditTotalPages})
                </span>
                <div className="flex gap-2">
                  <button
                    type="button"
                    disabled={auditPage <= 1}
                    onClick={() => setAuditPage((p) => Math.max(1, p - 1))}
                    className="inline-flex items-center gap-1 rounded-full border border-ink-black px-3.5 py-1.5 text-ink-black disabled:opacity-40 cursor-pointer"
                  >
                    <ChevronLeft className="h-4 w-4" aria-hidden="true" />
                    Sebelumnya
                  </button>
                  <button
                    type="button"
                    disabled={auditPage >= auditTotalPages}
                    onClick={() => setAuditPage((p) => Math.min(auditTotalPages, p + 1))}
                    className="inline-flex items-center gap-1 rounded-full border border-ink-black px-3.5 py-1.5 text-ink-black disabled:opacity-40 cursor-pointer"
                  >
                    Berikutnya
                    <ChevronRight className="h-4 w-4" aria-hidden="true" />
                  </button>
                </div>
              </div>
            </>
          )}
        </section>
      )}
    </div>
  );
}

"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Coins, LogOut, Menu, Shield, User as UserIcon, X } from "lucide-react";
import { useAuth } from "@/hooks/useAuth";

interface NavItem {
  href: string;
  label: string;
  authOnly?: boolean;
  adminOnly?: boolean;
}

const NAV_ITEMS: NavItem[] = [
  { href: "/", label: "Analisis" },
  { href: "/history/", label: "Riwayat" },
  { href: "/pricing/", label: "Harga" },
  { href: "/orders/", label: "Pesanan", authOnly: true },
  { href: "/developer/", label: "Developer API" },
  { href: "/admin/", label: "Admin", adminOnly: true },
];

export function Navbar() {
  const pathname = usePathname();
  const { user, profile, loading, isAdmin, signOut } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [signingOut, setSigningOut] = useState(false);

  const visibleItems = NAV_ITEMS.filter((item) => {
    if (item.adminOnly && !isAdmin) return false;
    if (item.authOnly && !user) return false;
    return true;
  });

  const isActive = (href: string) => {
    if (href === "/") return pathname === "/";
    return pathname?.startsWith(href.replace(/\/$/, ""));
  };

  const handleSignOut = async () => {
    setSigningOut(true);
    try {
      await signOut();
      setMobileOpen(false);
    } finally {
      setSigningOut(false);
    }
  };

  return (
    <header className="w-full bg-paper-white">
      <div className="mx-auto flex h-20 max-w-[1200px] items-center justify-between px-5 sm:px-8">
        {/* Brand Wordmark */}
        <Link
          href="/"
          className="font-editorial text-[24px] tracking-tight text-ink-black hover:opacity-80 transition"
        >
          Kabarindong
        </Link>

        {/* Desktop Nav Links */}
        <nav aria-label="Navigasi utama" className="hidden items-center gap-6 md:flex">
          {visibleItems.map((item) => {
            const active = isActive(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`inline-flex items-center gap-1.5 py-0.5 text-[15px] transition ${
                  active
                    ? "text-ink-black font-medium underline underline-offset-8 decoration-ink-black/40"
                    : "text-slate-gray hover:text-ink-black"
                }`}
              >
                {item.adminOnly && <Shield className="h-3.5 w-3.5" aria-hidden="true" />}
                {item.label}
              </Link>
            );
          })}
        </nav>

        {/* Desktop Auth Controls */}
        <div className="hidden items-center gap-2.5 md:flex">
          {loading ? (
            <span className="text-sm text-smoke-gray">Memuat sesi...</span>
          ) : user ? (
            <>
              {profile && (
                <Link
                  href="/pricing/"
                  title="Saldo kredit analisis Anda — klik untuk beli paket"
                  className="inline-flex items-center gap-1.5 rounded-full bg-mist-gray px-3.5 py-1.5 text-sm font-medium text-ink-black hover:bg-fog-white border border-hairline transition"
                >
                  <Coins className="h-3.5 w-3.5 text-slate-gray" aria-hidden="true" />
                  <span>{profile.credit_balance} kredit</span>
                </Link>
              )}
              <div className="inline-flex items-center gap-2 rounded-full bg-mist-gray px-3.5 py-1.5 text-sm text-ink-black">
                <UserIcon className="h-3.5 w-3.5 text-slate-gray" aria-hidden="true" />
                <span className="max-w-[160px] truncate">
                  {user.user_metadata?.full_name || user.email}
                </span>
              </div>
              <button
                type="button"
                onClick={handleSignOut}
                disabled={signingOut}
                className="inline-flex items-center gap-1.5 rounded-full border border-ink-black px-4 py-2 text-[14px] text-ink-black hover:bg-fog-white transition disabled:opacity-50 cursor-pointer"
              >
                <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
                {signingOut ? "Keluar..." : "Keluar"}
              </button>
            </>
          ) : (
            <Link
              href="/login/"
              className="inline-flex items-center justify-center rounded-full bg-ink-black px-5 py-2.5 text-[15px] text-paper-white hover:opacity-90 transition"
            >
              Masuk
            </Link>
          )}
        </div>

        {/* Mobile Menu Button */}
        <button
          type="button"
          onClick={() => setMobileOpen((prev) => !prev)}
          aria-label={mobileOpen ? "Tutup menu" : "Buka menu"}
          aria-expanded={mobileOpen}
          className="inline-flex items-center justify-center rounded-full p-2 text-ink-black hover:bg-mist-gray md:hidden cursor-pointer"
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {/* Mobile Dropdown */}
      {mobileOpen && (
        <div className="border-t border-hairline bg-paper-white px-5 pb-6 pt-4 md:hidden">
          <nav aria-label="Navigasi mobile" className="flex flex-col gap-3">
            {visibleItems.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className={`rounded-2xl px-3 py-2 text-[15px] ${
                  isActive(item.href)
                    ? "bg-mist-gray font-medium text-ink-black"
                    : "text-slate-gray hover:bg-fog-white hover:text-ink-black"
                }`}
              >
                {item.label}
              </Link>
            ))}
          </nav>

          <div className="mt-4 border-t border-hairline pt-4">
            {loading ? (
              <p className="text-sm text-smoke-gray">Memuat sesi...</p>
            ) : user ? (
              <div className="flex flex-col gap-3">
                <div className="flex items-center justify-between gap-2 text-sm">
                  <span className="truncate text-slate-gray">
                    Masuk sebagai <span className="text-ink-black">{user.email}</span>
                  </span>
                  {profile && (
                    <span className="shrink-0 rounded-full bg-mist-gray px-3 py-1 text-xs font-medium text-ink-black">
                      {profile.credit_balance} kredit
                    </span>
                  )}
                </div>
                <button
                  type="button"
                  onClick={handleSignOut}
                  disabled={signingOut}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-full border border-ink-black px-5 py-2.5 text-[15px] text-ink-black hover:bg-fog-white transition cursor-pointer"
                >
                  <LogOut className="h-4 w-4" aria-hidden="true" />
                  {signingOut ? "Keluar..." : "Keluar"}
                </button>
              </div>
            ) : (
              <Link
                href="/login/"
                onClick={() => setMobileOpen(false)}
                className="inline-flex w-full items-center justify-center rounded-full bg-ink-black px-5 py-2.5 text-[15px] text-paper-white hover:opacity-90 transition"
              >
                Masuk / Daftar
              </Link>
            )}
          </div>
        </div>
      )}
    </header>
  );
}

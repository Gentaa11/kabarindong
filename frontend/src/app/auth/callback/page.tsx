"use client";

import { Suspense, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { AlertCircle, CheckCircle2, Loader2 } from "lucide-react";
import { getSupabaseClient, isSupabaseConfigured } from "@/lib/supabase";

type CallbackState = "processing" | "success" | "error";

function AuthCallbackContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [state, setState] = useState<CallbackState>("processing");
  const [message, setMessage] = useState<string>(
    "Menyelesaikan proses autentikasi..."
  );
  const attemptedRef = useRef(false);

  useEffect(() => {
    if (attemptedRef.current) return;
    attemptedRef.current = true;

    if (!isSupabaseConfigured()) {
      setState("error");
      setMessage("Konfigurasi Supabase belum tersedia di environment.");
      return;
    }

    const errorParam =
      searchParams.get("error_description") || searchParams.get("error");
    if (errorParam) {
      setState("error");
      setMessage(decodeURIComponent(errorParam));
      return;
    }

    const code = searchParams.get("code");
    const client = getSupabaseClient();
    let mounted = true;

    const completeSuccess = () => {
      if (!mounted) return;
      setState("success");
      setMessage("Login berhasil. Mengalihkan ke halaman utama...");
      setTimeout(() => {
        router.replace("/");
      }, 600);
    };

    const runExchange = async () => {
      // 1. Cek apakah sesi sudah otomatis selesai ditukar oleh detectSessionInUrl
      const { data: initial } = await client.auth.getSession();
      if (initial.session) {
        completeSuccess();
        return;
      }

      // 2. Jika belum, tukar kode PKCE secara eksplisit
      if (code) {
        const { error } = await client.auth.exchangeCodeForSession(code);
        if (!error) {
          completeSuccess();
          return;
        }

        // Cek ulang sesi untuk menghindari race condition paralel dengan detectSessionInUrl
        const { data: retrySession } = await client.auth.getSession();
        if (retrySession.session) {
          completeSuccess();
          return;
        }

        if (!mounted) return;
        setState("error");
        setMessage(
          error.message ||
            "Tautan verifikasi atau kode OAuth tidak valid atau sudah kedaluwarsa."
        );
        return;
      }

      if (!mounted) return;
      setState("error");
      setMessage(
        "Parameter autentikasi tidak ditemukan. Silakan ulangi proses masuk."
      );
    };

    runExchange();

    return () => {
      mounted = false;
    };
  }, [router, searchParams]);

  return (
    <div className="mx-auto max-w-[460px] px-5 py-20 text-center">
      <div className="rounded-[24px] bg-mist-gray p-8">
        {state === "processing" && (
          <>
            <Loader2
              className="mx-auto h-8 w-8 animate-spin text-ink-black"
              aria-hidden="true"
            />
            <h1 className="font-editorial mt-4 text-[28px] text-ink-black">
              Memverifikasi Sesi
            </h1>
            <p className="mt-2 text-[15px] text-slate-gray">{message}</p>
          </>
        )}

        {state === "success" && (
          <>
            <CheckCircle2
              className="mx-auto h-8 w-8 text-sentiment-positive"
              aria-hidden="true"
            />
            <h1 className="font-editorial mt-4 text-[28px] text-ink-black">
              Berhasil Masuk
            </h1>
            <p className="mt-2 text-[15px] text-slate-gray">{message}</p>
          </>
        )}

        {state === "error" && (
          <>
            <AlertCircle
              className="mx-auto h-8 w-8 text-sentiment-negative"
              aria-hidden="true"
            />
            <h1 className="font-editorial mt-4 text-[28px] text-ink-black">
              Autentikasi Gagal
            </h1>
            <p className="mt-2 text-[15px] text-slate-gray">{message}</p>
            <div className="mt-6">
              <Link
                href="/login/"
                className="inline-flex items-center justify-center rounded-full bg-ink-black px-6 py-2.5 text-[15px] text-paper-white hover:opacity-90 transition"
              >
                Kembali ke Halaman Masuk
              </Link>
            </div>
          </>
        )}
      </div>
    </div>
  );
}

export default function AuthCallbackPage() {
  return (
    <Suspense
      fallback={
        <div className="mx-auto max-w-[460px] px-5 py-20 text-center">
          <div className="rounded-[24px] bg-mist-gray p-8">
            <Loader2
              className="mx-auto h-8 w-8 animate-spin text-ink-black"
              aria-hidden="true"
            />
            <p className="mt-4 text-[15px] text-slate-gray">
              Memuat halaman verifikasi...
            </p>
          </div>
        </div>
      }
    >
      <AuthCallbackContent />
    </Suspense>
  );
}

"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AlertCircle, CheckCircle2, Loader2 } from "lucide-react";
import { useAuth } from "@/hooks/useAuth";

type AuthMode = "login" | "register";

export default function LoginPage() {
  const router = useRouter();
  const {
    user,
    loading,
    configured,
    signInWithEmail,
    signUpWithEmail,
    signInWithGoogle,
    signOut,
  } = useAuth();

  const [mode, setMode] = useState<AuthMode>("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [googleSubmitting, setGoogleSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [infoMessage, setInfoMessage] = useState<string | null>(null);

  const handleSubmit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setErrorMessage(null);
    setInfoMessage(null);

    if (!email.trim() || !password) {
      setErrorMessage("Email dan kata sandi wajib diisi.");
      return;
    }

    if (mode === "register") {
      if (password.length < 8) {
        setErrorMessage("Kata sandi minimal 8 karakter.");
        return;
      }
      if (password !== confirmPassword) {
        setErrorMessage("Konfirmasi kata sandi tidak cocok.");
        return;
      }
    }

    setSubmitting(true);
    try {
      const result =
        mode === "login"
          ? await signInWithEmail(email, password)
          : await signUpWithEmail(email, password);

      if (result.error) {
        setErrorMessage(result.error);
        return;
      }

      if (mode === "register" && result.needsEmailConfirmation) {
        setInfoMessage(
          "Pendaftaran berhasil. Periksa kotak masuk email Anda dan klik tautan verifikasi untuk mengaktifkan akun serta menerima 3 kredit gratis."
        );
        setPassword("");
        setConfirmPassword("");
        return;
      }

      router.replace("/");
    } finally {
      setSubmitting(false);
    }
  };

  const handleGoogleLogin = async () => {
    setErrorMessage(null);
    setInfoMessage(null);
    setGoogleSubmitting(true);
    try {
      const result = await signInWithGoogle();
      if (result.error) {
        setErrorMessage(result.error);
        setGoogleSubmitting(false);
      }
    } catch {
      setErrorMessage("Gagal memulai proses Masuk dengan Google.");
      setGoogleSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-[460px] px-5 py-12 sm:py-20">
      <div className="text-center">
        <p className="text-sm text-ash-gray">Akun Kabarindong</p>
        <h1 className="font-editorial mt-2 text-[40px] leading-[1.2] tracking-[-0.015em] text-ink-black">
          {mode === "login" ? "Masuk ke akun Anda" : "Buat akun baru"}
        </h1>
        <p className="mt-3 text-[15px] text-slate-gray">
          Akun terverifikasi otomatis menerima 3 kredit analisis gratis.
        </p>
      </div>

      {!configured && (
        <div className="mt-6 flex items-start gap-2.5 rounded-2xl bg-blush-peach p-4 text-sm text-sienna-brown">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <p>
            Variabel <code>NEXT_PUBLIC_SUPABASE_URL</code> dan{" "}
            <code>NEXT_PUBLIC_SUPABASE_ANON_KEY</code> belum diatur.
          </p>
        </div>
      )}

      {!loading && user ? (
        <div className="mt-8 rounded-[24px] bg-mist-gray p-6 text-center">
          <CheckCircle2
            className="mx-auto h-8 w-8 text-sentiment-positive"
            aria-hidden="true"
          />
          <h2 className="mt-3 text-lg font-medium text-ink-black">
            Anda sudah masuk
          </h2>
          <p className="mt-1 text-sm text-slate-gray">{user.email}</p>
          <div className="mt-6 flex flex-col gap-3">
            <Link
              href="/"
              className="inline-flex w-full items-center justify-center rounded-full bg-ink-black px-5 py-2.5 text-[15px] text-paper-white hover:opacity-90 transition"
            >
              Ke Halaman Utama
            </Link>
            <button
              type="button"
              onClick={() => signOut()}
              className="inline-flex w-full items-center justify-center rounded-full border border-ink-black px-5 py-2.5 text-[15px] text-ink-black hover:bg-paper-white transition cursor-pointer"
            >
              Keluar dari Akun
            </button>
          </div>
        </div>
      ) : (
        <div className="mt-8 rounded-[24px] bg-mist-gray p-6 sm:p-8">
          {/* Google OAuth Button */}
          <button
            type="button"
            onClick={handleGoogleLogin}
            disabled={googleSubmitting || submitting || !configured}
            className="inline-flex w-full items-center justify-center gap-3 rounded-full border border-ink-black bg-paper-white px-5 py-3 text-[15px] font-medium text-ink-black hover:bg-fog-white transition disabled:opacity-50 cursor-pointer"
          >
            {googleSubmitting ? (
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
            ) : (
              <svg
                className="h-4 w-4"
                viewBox="0 0 24 24"
                aria-hidden="true"
              >
                <path
                  fill="#4285F4"
                  d="M23.49 12.27c0-.79-.07-1.54-.2-2.27H12v4.3h6.44a5.51 5.51 0 0 1-2.39 3.62v3h3.87c2.26-2.08 3.57-5.15 3.57-8.65z"
                />
                <path
                  fill="#34A853"
                  d="M12 24c3.24 0 5.95-1.07 7.93-2.9l-3.87-3c-1.07.72-2.44 1.15-4.06 1.15-3.12 0-5.77-2.11-6.72-4.95H1.28v3.1A12 12 0 0 0 12 24z"
                />
                <path
                  fill="#FBBC05"
                  d="M5.28 14.3a7.21 7.21 0 0 1 0-4.6V6.6H1.28a12 12 0 0 0 0 10.8l4-3.1z"
                />
                <path
                  fill="#EA4335"
                  d="M12 4.75c1.76 0 3.34.61 4.58 1.8l3.44-3.44C17.95 1.19 15.24 0 12 0A12 12 0 0 0 1.28 6.6l4 3.1c.95-2.84 3.6-4.95 6.72-4.95z"
                />
              </svg>
            )}
            <span>
              {googleSubmitting ? "Mengalihkan ke Google..." : "Masuk dengan Google"}
            </span>
          </button>

          <div className="my-6 flex items-center gap-3 text-xs text-ash-gray">
            <span className="h-px flex-1 bg-hairline" />
            <span>atau gunakan email</span>
            <span className="h-px flex-1 bg-hairline" />
          </div>

          {/* Mode Toggle Tabs */}
          <div className="mb-5 grid grid-cols-2 rounded-full bg-paper-white p-1">
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setErrorMessage(null);
                setInfoMessage(null);
              }}
              className={`rounded-full py-2 text-sm transition cursor-pointer ${
                mode === "login"
                  ? "bg-ink-black text-paper-white font-medium"
                  : "text-slate-gray hover:text-ink-black"
              }`}
            >
              Masuk
            </button>
            <button
              type="button"
              onClick={() => {
                setMode("register");
                setErrorMessage(null);
                setInfoMessage(null);
              }}
              className={`rounded-full py-2 text-sm transition cursor-pointer ${
                mode === "register"
                  ? "bg-ink-black text-paper-white font-medium"
                  : "text-slate-gray hover:text-ink-black"
              }`}
            >
              Daftar
            </button>
          </div>

          {errorMessage && (
            <div
              role="alert"
              className="mb-4 flex items-start gap-2 rounded-2xl bg-blush-peach p-3.5 text-sm text-sienna-brown"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              <p>{errorMessage}</p>
            </div>
          )}

          {infoMessage && (
            <div
              role="status"
              className="mb-4 flex items-start gap-2 rounded-2xl bg-paper-white p-3.5 text-sm text-ink-black border border-hairline"
            >
              <CheckCircle2
                className="mt-0.5 h-4 w-4 shrink-0 text-sentiment-positive"
                aria-hidden="true"
              />
              <p>{infoMessage}</p>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label
                htmlFor="email"
                className="mb-1.5 block text-sm text-ink-black"
              >
                Email
              </label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="nama@email.com"
                className="w-full rounded-[16px] border border-hairline bg-paper-white px-4 py-3 text-[15px] text-ink-black placeholder:text-smoke-gray focus:border-ink-black focus:outline-none"
              />
            </div>

            <div>
              <label
                htmlFor="password"
                className="mb-1.5 block text-sm text-ink-black"
              >
                Kata Sandi
              </label>
              <input
                id="password"
                type="password"
                autoComplete={
                  mode === "login" ? "current-password" : "new-password"
                }
                required
                minLength={mode === "register" ? 8 : undefined}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder={
                  mode === "login" ? "Masukkan kata sandi" : "Minimal 8 karakter"
                }
                className="w-full rounded-[16px] border border-hairline bg-paper-white px-4 py-3 text-[15px] text-ink-black placeholder:text-smoke-gray focus:border-ink-black focus:outline-none"
              />
            </div>

            {mode === "register" && (
              <div>
                <label
                  htmlFor="confirm-password"
                  className="mb-1.5 block text-sm text-ink-black"
                >
                  Ulangi Kata Sandi
                </label>
                <input
                  id="confirm-password"
                  type="password"
                  autoComplete="new-password"
                  required
                  minLength={8}
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="Ketik ulang kata sandi"
                  className="w-full rounded-[16px] border border-hairline bg-paper-white px-4 py-3 text-[15px] text-ink-black placeholder:text-smoke-gray focus:border-ink-black focus:outline-none"
                />
              </div>
            )}

            <button
              type="submit"
              disabled={submitting || googleSubmitting || !configured}
              className="mt-2 inline-flex w-full items-center justify-center gap-2 rounded-full bg-ink-black px-5 py-3 text-[15px] text-paper-white hover:opacity-90 transition disabled:opacity-50 cursor-pointer"
            >
              {submitting && (
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              )}
              <span>
                {mode === "login"
                  ? submitting
                    ? "Memproses..."
                    : "Masuk dengan Email"
                  : submitting
                    ? "Mendaftarkan..."
                    : "Daftar dengan Email"}
              </span>
            </button>
          </form>
        </div>
      )}
    </div>
  );
}

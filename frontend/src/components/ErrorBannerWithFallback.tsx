"use client";

import Link from "next/link";
import { AlertCircle, ArrowRight, ShieldCheck, X } from "lucide-react";
import type { ErrorCode, ProblemDetails } from "@/lib/types";

const FALLBACK_ELIGIBLE_CODES = new Set<ErrorCode>([
  "SOURCE_BLOCKED",
  "PAYWALLED",
  "JS_REQUIRED",
  "SOURCE_TIMEOUT",
  "SOURCE_UNREACHABLE",
  "SOURCE_NOT_FOUND",
  "NOT_AN_ARTICLE",
  "NOT_HTML",
  "BLOCKED_DOMAIN",
  "INVALID_URL_FORMAT",
  "UNSUPPORTED_SCHEME",
  "PRIVATE_ADDRESS",
]);

interface ErrorBannerWithFallbackProps {
  problem: ProblemDetails;
  onFallbackToText?: () => void;
  onDismiss?: () => void;
}

export function ErrorBannerWithFallback({
  problem,
  onFallbackToText,
  onDismiss,
}: ErrorBannerWithFallbackProps) {
  const showFallbackButton =
    Boolean(onFallbackToText) && FALLBACK_ELIGIBLE_CODES.has(problem.code);

  return (
    <div
      role="alert"
      className="rounded-[24px] border border-sentiment-negative/30 bg-paper-white p-5 sm:p-6"
    >
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-start gap-3">
          <AlertCircle
            className="mt-0.5 h-5 w-5 shrink-0 text-sentiment-negative"
            aria-hidden="true"
          />
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="text-[17px] font-medium text-ink-black">{problem.title}</h3>
              {!problem.credit_charged && (
                <span className="inline-flex items-center gap-1 rounded-full bg-sentiment-positive/10 px-2.5 py-0.5 text-xs font-medium text-sentiment-positive">
                  <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                  Kredit tidak dipotong
                </span>
              )}
            </div>

            <p className="mt-1.5 text-[15px] leading-relaxed text-slate-gray">
              {problem.detail}
            </p>

            <p className="mt-2 text-xs text-ash-gray">
              Kode: <code>{problem.code}</code> &middot; ID: <code>{problem.request_id}</code>
            </p>

            {showFallbackButton && (
              <div className="mt-4">
                <button
                  type="button"
                  onClick={onFallbackToText}
                  className="inline-flex items-center gap-2 rounded-full bg-ink-black px-5 py-2.5 text-[14px] text-paper-white hover:opacity-90 transition cursor-pointer"
                >
                  Gunakan Input Teks Manual
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </button>
              </div>
            )}

            {problem.code === "INSUFFICIENT_CREDIT" && (
              <div className="mt-4">
                <Link
                  href="/pricing/"
                  className="inline-flex items-center gap-2 rounded-full bg-ink-black px-5 py-2.5 text-[14px] text-paper-white hover:opacity-90 transition"
                >
                  Beli Paket Kredit
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Link>
              </div>
            )}

            {problem.code === "UNAUTHORIZED" && (
              <div className="mt-4">
                <Link
                  href="/login/"
                  className="inline-flex items-center gap-2 rounded-full bg-ink-black px-5 py-2.5 text-[14px] text-paper-white hover:opacity-90 transition"
                >
                  Masuk ke Akun
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Link>
              </div>
            )}
          </div>
        </div>

        {onDismiss && (
          <button
            type="button"
            onClick={onDismiss}
            aria-label="Tutup pesan error"
            className="rounded-full p-1.5 text-slate-gray hover:bg-mist-gray hover:text-ink-black transition cursor-pointer"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        )}
      </div>
    </div>
  );
}

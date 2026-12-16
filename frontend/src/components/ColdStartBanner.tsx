"use client";

import { useState } from "react";
import { AlertCircle, Loader2, RefreshCw, X } from "lucide-react";
import { useHealthWarmup } from "@/hooks/useHealthWarmup";

/**
 * Menampilkan informasi warm-up saat backend Render Free membutuhkan > 2,5 detik
 * untuk bangun dari mode tidur, atau saat server belum dapat dihubungi.
 */
export function ColdStartBanner() {
  const { status, errorMessage, retry } = useHealthWarmup();
  const [dismissed, setDismissed] = useState(false);

  if (dismissed || status === "checking" || status === "ready") {
    return null;
  }

  return (
    <div
      role="status"
      aria-live="polite"
      className="bg-blush-peach text-sienna-brown border-b border-sienna-brown/10"
    >
      <div className="mx-auto flex max-w-[1200px] items-center justify-between gap-3 px-5 py-2.5 text-sm sm:px-8">
        <div className="flex items-center gap-2.5">
          {status === "cold_start" ? (
            <Loader2 className="h-4 w-4 shrink-0 animate-spin" aria-hidden="true" />
          ) : (
            <AlertCircle className="h-4 w-4 shrink-0" aria-hidden="true" />
          )}
          <p className="leading-snug">
            {status === "cold_start"
              ? "Server API sedang menyala dari mode hemat daya. Mohon tunggu 10–30 detik..."
              : errorMessage || "Server API sedang tidak dapat dihubungi."}
          </p>
        </div>

        <div className="flex shrink-0 items-center gap-2">
          {status === "error" && (
            <button
              type="button"
              onClick={retry}
              className="inline-flex items-center gap-1.5 rounded-full border border-sienna-brown/40 px-3 py-1 text-xs font-medium hover:bg-sienna-brown/10 transition cursor-pointer"
            >
              <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
              Coba Lagi
            </button>
          )}
          <button
            type="button"
            onClick={() => setDismissed(true)}
            aria-label="Tutup pemberitahuan"
            className="rounded-full p-1 hover:bg-sienna-brown/10 transition cursor-pointer"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>
      </div>
    </div>
  );
}

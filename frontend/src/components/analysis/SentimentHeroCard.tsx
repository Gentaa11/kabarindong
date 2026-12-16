"use client";

import { useState } from "react";
import { AlertTriangle, Info, Layers, Minus, Plus } from "lucide-react";
import type { SentimentSummary } from "@/lib/types";

interface SentimentHeroCardProps {
  sentiment: SentimentSummary;
}

export function SentimentHeroCard({ sentiment }: SentimentHeroCardProps) {
  const [activeTip, setActiveTip] = useState<"mixed" | "low_conf" | null>(null);

  const labelConfig = {
    positive: {
      text: "Positif",
      symbol: "[+]",
      colorClass: "text-sentiment-positive",
      bgClass: "bg-sentiment-positive/10",
      icon: Plus,
    },
    neutral: {
      text: "Netral",
      symbol: "[=]",
      colorClass: "text-sentiment-neutral",
      bgClass: "bg-sentiment-neutral/12",
      icon: null,
    },
    negative: {
      text: "Negatif",
      symbol: "[-]",
      colorClass: "text-sentiment-negative",
      bgClass: "bg-sentiment-negative/10",
      icon: Minus,
    },
  }[sentiment.label];

  const IconComp = labelConfig.icon;
  const confidencePct = Math.round(sentiment.confidence * 100);
  const posPct = Math.round(sentiment.probabilities.positive * 100);
  const neuPct = Math.round(sentiment.probabilities.neutral * 100);
  const negPct = Math.round(sentiment.probabilities.negative * 100);

  return (
    <section
      aria-labelledby="k1-heading"
      className="rounded-[24px] bg-mist-gray p-6 sm:p-8"
    >
      <div className="flex flex-col gap-6 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <p className="text-sm text-ash-gray">K1 &middot; Kesimpulan Sentimen Artikel (Net Tone AG-3)</p>
          <div className="mt-3 flex flex-wrap items-center gap-3">
            <span
              id="k1-heading"
              className={`inline-flex items-center gap-2 rounded-full px-4 py-2 text-[18px] font-medium ${labelConfig.bgClass} ${labelConfig.colorClass}`}
            >
              {IconComp ? (
                <IconComp className="h-5 w-5" aria-hidden="true" />
              ) : (
                <span aria-hidden="true">=</span>
              )}
              <span>
                {labelConfig.symbol} {labelConfig.text}
              </span>
            </span>

            <span className="text-[15px] text-slate-gray">
              Skor Keyakinan:{" "}
              <strong className="text-[20px] font-medium text-ink-black">
                {confidencePct}%
              </strong>
            </span>
          </div>

          {/* Lencana Campuran & Keyakinan Rendah dengan tooltip penjelasan */}
          {(sentiment.mixed || sentiment.low_confidence) && (
            <div className="mt-4 flex flex-wrap items-center gap-2">
              {sentiment.mixed && (
                <button
                  type="button"
                  onClick={() => setActiveTip((prev) => (prev === "mixed" ? null : "mixed"))}
                  className="inline-flex items-center gap-1.5 rounded-full bg-blush-peach px-3.5 py-1.5 text-xs font-medium text-sienna-brown hover:opacity-90 transition cursor-pointer"
                >
                  <Layers className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>Campuran</span>
                  <Info className="h-3.5 w-3.5 opacity-80" aria-hidden="true" />
                </button>
              )}

              {sentiment.low_confidence && (
                <button
                  type="button"
                  onClick={() =>
                    setActiveTip((prev) => (prev === "low_conf" ? null : "low_conf"))
                  }
                  className="inline-flex items-center gap-1.5 rounded-full border border-ink-black/20 bg-paper-white px-3.5 py-1.5 text-xs font-medium text-ink-black hover:bg-fog-white transition cursor-pointer"
                >
                  <AlertTriangle className="h-3.5 w-3.5 text-slate-gray" aria-hidden="true" />
                  <span>Keyakinan Rendah</span>
                  <Info className="h-3.5 w-3.5 text-slate-gray" aria-hidden="true" />
                </button>
              )}
            </div>
          )}

          {activeTip === "mixed" && (
            <p className="mt-3 max-w-xl rounded-[16px] bg-paper-white p-3.5 text-sm leading-relaxed text-slate-gray">
              <strong className="text-ink-black">Lencana Campuran:</strong> Artikel ini memuat
              porsi bobot kalimat positif (&ge; 30%) sekaligus kalimat negatif (&ge; 30%),
              sehingga pemberitaan memuat dua sisi peristiwa yang kontras.
            </p>
          )}
          {activeTip === "low_conf" && (
            <p className="mt-3 max-w-xl rounded-[16px] bg-paper-white p-3.5 text-sm leading-relaxed text-slate-gray">
              <strong className="text-ink-black">Keyakinan Rendah:</strong> Nilai Net Tone berada
              dekat ambang batas keputusan (&tau; = 0,20) atau rata-rata probabilitas kalimat
              berada di bawah 60%. Tinjau grafik alur dan daftar kalimat di bawah untuk konteks
              lebih lengkap.
            </p>
          )}
        </div>

        {/* Metrik Net Tone & Intensitas */}
        <div className="grid grid-cols-2 gap-3 sm:min-w-[280px]">
          <div className="rounded-[16px] bg-paper-white p-4">
            <p className="text-xs text-ash-gray">Net Tone (-1 s.d. +1)</p>
            <p className="mt-1 text-[22px] font-medium text-ink-black">
              {sentiment.net_tone > 0 ? `+${sentiment.net_tone.toFixed(2)}` : sentiment.net_tone.toFixed(2)}
            </p>
          </div>
          <div className="rounded-[16px] bg-paper-white p-4">
            <p className="text-xs text-ash-gray">Intensitas (0 s.d. 1)</p>
            <p className="mt-1 text-[22px] font-medium text-ink-black">
              {sentiment.intensity.toFixed(2)}
            </p>
          </div>
        </div>
      </div>

      {/* Bar Probabilitas 3 Kelas */}
      <div className="mt-6 rounded-[16px] bg-paper-white p-4 sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-gray">
          <span className="font-medium text-ink-black">Distribusi Probabilitas Artikel</span>
          <div className="flex flex-wrap gap-4">
            <span className="text-sentiment-positive">Positif {posPct}%</span>
            <span className="text-sentiment-neutral">Netral {neuPct}%</span>
            <span className="text-sentiment-negative">Negatif {negPct}%</span>
          </div>
        </div>
        <div
          className="mt-3 flex h-3 w-full overflow-hidden rounded-full bg-mist-gray"
          role="img"
          aria-label={`Probabilitas artikel: Positif ${posPct}%, Netral ${neuPct}%, Negatif ${negPct}%`}
        >
          <div
            style={{ width: `${posPct}%` }}
            className="bg-sentiment-positive transition-all"
          />
          <div
            style={{ width: `${neuPct}%` }}
            className="bg-sentiment-neutral transition-all"
          />
          <div
            style={{ width: `${negPct}%` }}
            className="bg-sentiment-negative transition-all"
          />
        </div>
      </div>
    </section>
  );
}

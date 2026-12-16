"use client";

import { useMemo, useState } from "react";
import { ExternalLink, Minus, Plus } from "lucide-react";
import type { SentenceResult, SentimentLabel } from "@/lib/types";

type SentenceFilter = "all" | SentimentLabel;

interface HighlightedSentencesProps {
  sentences: SentenceResult[];
  sourceUrl: string | null;
  portal: string | null;
}

const FILTERS: { value: SentenceFilter; label: string }[] = [
  { value: "all", label: "Semua" },
  { value: "positive", label: "Positif" },
  { value: "neutral", label: "Netral" },
  { value: "negative", label: "Negatif" },
];

const ROW_STYLES: Record<
  SentimentLabel,
  { border: string; bg: string; badge: string; text: string; symbol: string }
> = {
  positive: {
    border: "border-l-sentiment-positive",
    bg: "bg-sentiment-positive/[0.04]",
    badge: "bg-sentiment-positive/10 text-sentiment-positive",
    text: "Positif",
    symbol: "[+]",
  },
  neutral: {
    border: "border-l-sentiment-neutral",
    bg: "bg-paper-white",
    badge: "bg-sentiment-neutral/12 text-sentiment-neutral",
    text: "Netral",
    symbol: "[=]",
  },
  negative: {
    border: "border-l-sentiment-negative",
    bg: "bg-sentiment-negative/[0.04]",
    badge: "bg-sentiment-negative/10 text-sentiment-negative",
    text: "Negatif",
    symbol: "[-]",
  },
};

export function HighlightedSentences({
  sentences,
  sourceUrl,
  portal,
}: HighlightedSentencesProps) {
  const [filter, setFilter] = useState<SentenceFilter>("all");

  const visibleSentences = useMemo(
    () =>
      filter === "all" ? sentences : sentences.filter((sent) => sent.label === filter),
    [sentences, filter]
  );

  return (
    <section aria-labelledby="k4-heading" className="rounded-[24px] bg-mist-gray p-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="text-sm text-ash-gray">
            K4 &middot; Cuplikan Kalimat Privat (&le; 240 Karakter/Kalimat)
          </p>
          <h2 id="k4-heading" className="mt-1 text-[20px] font-medium text-ink-black">
            Highlight Sentimen per Kalimat
          </h2>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {FILTERS.map((opt) => {
            const active = filter === opt.value;
            return (
              <button
                key={opt.value}
                type="button"
                aria-pressed={active}
                onClick={() => setFilter(opt.value)}
                className={`rounded-full px-3.5 py-1.5 text-sm transition cursor-pointer ${
                  active
                    ? "bg-ink-black text-paper-white"
                    : "bg-paper-white text-ink-black hover:bg-fog-white"
                }`}
              >
                {opt.label}
              </button>
            );
          })}
        </div>
      </div>

      {visibleSentences.length === 0 ? (
        <p className="mt-5 rounded-[16px] bg-paper-white p-5 text-sm text-slate-gray">
          Tidak ada kalimat dengan filter kelas tersebut.
        </p>
      ) : (
        <ol className="mt-5 space-y-3">
          {visibleSentences.map((sent) => {
            const style = ROW_STYLES[sent.label];
            const scoreStr = sent.score > 0 ? `+${sent.score.toFixed(2)}` : sent.score.toFixed(2);
            return (
              <li
                key={sent.index}
                className={`rounded-[16px] border border-hairline border-l-4 p-4 ${style.border} ${style.bg}`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-medium text-ink-black">
                      {sent.is_title ? "Judul (Indeks 0)" : `Kalimat #${sent.index}`}
                    </span>
                    <span
                      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 font-medium ${style.badge}`}
                    >
                      {sent.label === "positive" && <Plus className="h-3 w-3" aria-hidden="true" />}
                      {sent.label === "negative" && <Minus className="h-3 w-3" aria-hidden="true" />}
                      {sent.label === "neutral" && <span aria-hidden="true">=</span>}
                      <span>
                        {style.symbol} {style.text}
                      </span>
                    </span>
                  </div>

                  <span className="text-slate-gray">
                    Skor {scoreStr} &middot; Keyakinan {Math.round(sent.confidence * 100)}%
                  </span>
                </div>

                <p className="mt-2 text-[15px] leading-relaxed text-ink-black">
                  {sent.text_snippet}
                </p>

                {sent.top_terms.length > 0 && (
                  <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
                    <span className="text-xs text-ash-gray">Kata pemicu:</span>
                    {sent.top_terms.map((t) => (
                      <span
                        key={`${sent.index}-${t.term}`}
                        className="rounded-full bg-paper-white px-2.5 py-0.5 text-xs text-ink-black border border-hairline"
                      >
                        {t.term} ({t.contribution > 0 ? `+${t.contribution.toFixed(2)}` : t.contribution.toFixed(2)})
                      </span>
                    ))}
                  </div>
                )}
              </li>
            );
          })}
        </ol>
      )}

      {sourceUrl && (
        <div className="mt-5 flex items-center justify-between rounded-[16px] bg-paper-white px-4 py-3 text-sm">
          <span className="text-slate-gray">
            Ingin membaca naskah penuh? Buka langsung di portal asli{" "}
            <strong className="text-ink-black">{portal || "sumber"}</strong>.
          </span>
          <a
            href={sourceUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex shrink-0 items-center gap-1.5 font-medium text-ink-black hover:underline underline-offset-4"
          >
            Buka Artikel Asli
            <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
          </a>
        </div>
      )}
    </section>
  );
}

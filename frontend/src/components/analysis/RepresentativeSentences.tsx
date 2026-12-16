"use client";

import { Minus, Plus, Quote } from "lucide-react";
import type { RepresentativeSentence, RepresentativeSentences as RepSentencesType } from "@/lib/types";

interface RepresentativeSentencesProps {
  representative: RepSentencesType;
}

function QuoteColumn({
  title,
  items,
  tone,
  emptyText,
}: {
  title: string;
  items: RepresentativeSentence[];
  tone: "positive" | "negative";
  emptyText: string;
}) {
  const isPos = tone === "positive";
  return (
    <div className="rounded-[16px] bg-paper-white p-4 sm:p-5">
      <div className="flex items-center gap-2">
        <span
          className={`inline-flex h-6 w-6 items-center justify-center rounded-full ${
            isPos
              ? "bg-sentiment-positive/10 text-sentiment-positive"
              : "bg-sentiment-negative/10 text-sentiment-negative"
          }`}
          aria-hidden="true"
        >
          {isPos ? <Plus className="h-3.5 w-3.5" /> : <Minus className="h-3.5 w-3.5" />}
        </span>
        <h3 className="text-[16px] font-medium text-ink-black">{title}</h3>
      </div>

      {items.length === 0 ? (
        <p className="mt-4 rounded-[12px] bg-fog-white p-4 text-sm text-slate-gray">{emptyText}</p>
      ) : (
        <ul className="mt-4 space-y-3">
          {items.slice(0, 3).map((item) => (
            <li
              key={`${tone}-${item.index}`}
              className="rounded-[14px] border border-hairline bg-fog-white p-4"
            >
              <div className="flex items-center justify-between gap-2 text-xs text-ash-gray">
                <span className="inline-flex items-center gap-1">
                  <Quote className="h-3 w-3" aria-hidden="true" />
                  {item.index === 0 ? "Judul (Indeks 0)" : `Kalimat #${item.index}`}
                </span>
                <span>Margin: {item.margin.toFixed(2)}</span>
              </div>
              <p className="mt-2 text-[15px] leading-relaxed text-ink-black">
                &ldquo;{item.text_snippet}&rdquo;
              </p>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export function RepresentativeSentences({ representative }: RepresentativeSentencesProps) {
  return (
    <section aria-labelledby="k6-heading" className="rounded-[24px] bg-mist-gray p-6">
      <p className="text-sm text-ash-gray">K6 &middot; Kalimat Paling Mewakili</p>
      <h2 id="k6-heading" className="mt-1 text-[20px] font-medium text-ink-black">
        Kutipan Kalimat Paling Positif &amp; Paling Negatif
      </h2>

      <div className="mt-5 grid gap-5 md:grid-cols-2">
        <QuoteColumn
          title="Kalimat Paling Positif"
          items={representative.positive}
          tone="positive"
          emptyText="Tidak ditemukan kalimat berpolaritas positif pada artikel ini."
        />
        <QuoteColumn
          title="Kalimat Paling Negatif"
          items={representative.negative}
          tone="negative"
          emptyText="Tidak ditemukan kalimat berpolaritas negatif pada artikel ini."
        />
      </div>
    </section>
  );
}

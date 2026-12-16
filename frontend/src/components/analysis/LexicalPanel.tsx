"use client";

import { useEffect, useRef, useState } from "react";
import { Info } from "lucide-react";
import type {
  ClassCounts,
  LexicalAnalysis,
  PhraseCountItem,
  WordcloudItem,
  WordCountItem,
} from "@/lib/types";

type LexicalTab = "unigram" | "bigram" | "trigram";

interface LexicalPanelProps {
  lexical: LexicalAnalysis;
  counts: ClassCounts;
}

function WordcloudCanvas({
  items,
  color,
  ariaLabel,
}: {
  items: WordcloudItem[];
  color: string;
  ariaLabel: string;
}) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [rendered, setRendered] = useState(false);

  useEffect(() => {
    let cancelled = false;
    const canvas = canvasRef.current;
    if (!canvas || items.length === 0) return;

    const maxVal = Math.max(...items.map((i) => i.value), 1);
    const list: [string, number][] = items.slice(0, 25).map((item) => [
      item.text,
      Math.max(14, Math.round((item.value / maxVal) * 34)),
    ]);

    import("wordcloud")
      .then((mod) => {
        if (cancelled || !canvasRef.current) return;
        const WordCloud = mod.default;
        if (typeof WordCloud === "function") {
          WordCloud(canvasRef.current, {
            list,
            gridSize: 8,
            weightFactor: 1,
            fontFamily: "Inter, ui-sans-serif, system-ui, sans-serif",
            color: () => color,
            backgroundColor: "#fafafb",
            rotateRatio: 0,
            shrinkToFit: true,
            drawOutOfBound: false,
          });
          setRendered(true);
        }
      })
      .catch(() => {
        if (!cancelled) setRendered(false);
      });

    return () => {
      cancelled = true;
    };
  }, [items, color]);

  return (
    <div className="relative overflow-hidden rounded-[14px] border border-hairline bg-fog-white p-2">
      <canvas
        ref={canvasRef}
        width={420}
        height={180}
        aria-label={ariaLabel}
        className="h-[170px] w-full object-contain"
      />
      {!rendered && items.length > 0 && (
        <div className="absolute inset-0 flex flex-wrap items-center justify-center gap-2 p-4">
          {items.slice(0, 12).map((item) => (
            <span
              key={item.text}
              style={{ color }}
              className="rounded-full bg-paper-white px-2.5 py-1 text-xs font-medium"
            >
              {item.text} ({item.value})
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

function FrequencyBarList({
  rows,
  barColor,
  emptyText,
}: {
  rows: Array<{ label: string; count: number }>;
  barColor: string;
  emptyText: string;
}) {
  if (rows.length === 0) {
    return <p className="py-4 text-sm text-slate-gray">{emptyText}</p>;
  }
  const maxCount = Math.max(...rows.map((r) => r.count), 1);

  return (
    <ul className="space-y-2.5">
      {rows.slice(0, 15).map((row) => (
        <li key={row.label} className="space-y-1">
          <div className="flex items-center justify-between gap-2 text-sm">
            <span className="truncate text-ink-black">{row.label}</span>
            <span className="shrink-0 text-xs font-medium text-slate-gray">{row.count}×</span>
          </div>
          <div className="h-2 w-full overflow-hidden rounded-full bg-mist-gray">
            <div
              style={{
                width: `${Math.max(8, Math.round((row.count / maxCount) * 100))}%`,
                backgroundColor: barColor,
              }}
              className="h-full rounded-full"
            />
          </div>
        </li>
      ))}
    </ul>
  );
}

function LexicalSideColumn({
  tone,
  sufficient,
  sentenceCount,
  threshold,
  topWords,
  bigrams,
  trigrams,
  wordcloud,
  activeTab,
}: {
  tone: "positive" | "negative";
  sufficient: boolean;
  sentenceCount: number;
  threshold: number;
  topWords: WordCountItem[];
  bigrams: PhraseCountItem[];
  trigrams: PhraseCountItem[];
  wordcloud: WordcloudItem[];
  activeTab: LexicalTab;
}) {
  const isPos = tone === "positive";
  const labelName = isPos ? "Positif" : "Negatif";
  const accentHex = isPos ? "#15803d" : "#b91c1c";

  const rows =
    activeTab === "unigram"
      ? topWords.map((w) => ({ label: w.word, count: w.count }))
      : activeTab === "bigram"
        ? bigrams.map((p) => ({ label: p.phrase, count: p.count }))
        : trigrams.map((p) => ({ label: p.phrase, count: p.count }));

  return (
    <div className="rounded-[16px] bg-paper-white p-5">
      <div className="flex items-center justify-between gap-2">
        <h3 className="text-[16px] font-medium text-ink-black">
          Kelompok Kalimat {labelName}
        </h3>
        <span
          style={{ color: accentHex }}
          className="text-xs font-medium"
        >
          {sentenceCount} kalimat
        </span>
      </div>

      {!sufficient ? (
        <div className="mt-4 flex items-start gap-3 rounded-[14px] border border-hairline bg-fog-white p-4 text-sm text-slate-gray">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-ink-black" aria-hidden="true" />
          <p>
            Tidak cukup kalimat {labelName} untuk dianalisis (ditemukan{" "}
            <strong className="text-ink-black">{sentenceCount} kalimat</strong>, minimal{" "}
            {threshold}).
          </p>
        </div>
      ) : (
        <div className="mt-4 space-y-5">
          <WordcloudCanvas
            items={wordcloud}
            color={accentHex}
            ariaLabel={`Wordcloud kelompok kalimat ${labelName}`}
          />

          <FrequencyBarList
            rows={rows}
            barColor={accentHex}
            emptyText={`Belum ada ${activeTab} dominan pada kelompok kalimat ${labelName}.`}
          />
        </div>
      )}
    </div>
  );
}

export function LexicalPanel({ lexical, counts }: LexicalPanelProps) {
  const [activeTab, setActiveTab] = useState<LexicalTab>("unigram");

  const tabs: { id: LexicalTab; label: string }[] = [
    { id: "unigram", label: "Top 15 Kata" },
    { id: "bigram", label: "Bigram" },
    { id: "trigram", label: "Trigram" },
  ];

  return (
    <section aria-labelledby="k7-heading" className="rounded-[24px] bg-mist-gray p-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="text-sm text-ash-gray">
            K7 &middot; Visualisasi Leksikal Per Kelas (Ambang &ge; {lexical.min_sentences_threshold}{" "}
            Kalimat)
          </p>
          <h2 id="k7-heading" className="mt-1 text-[20px] font-medium text-ink-black">
            Wordcloud, Top 15 Kata &amp; N-Gram
          </h2>
        </div>

        <div className="flex flex-wrap gap-2" role="tablist" aria-label="Pilihan tab leksikal">
          {tabs.map((tab) => {
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => setActiveTab(tab.id)}
                className={`rounded-full px-4 py-2 text-sm transition cursor-pointer ${
                  active
                    ? "bg-ink-black text-paper-white"
                    : "bg-paper-white text-ink-black hover:bg-fog-white"
                }`}
              >
                {tab.label}
              </button>
            );
          })}
        </div>
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-2">
        <LexicalSideColumn
          tone="positive"
          sufficient={lexical.sufficient_sentences.positive}
          sentenceCount={counts.positive}
          threshold={lexical.min_sentences_threshold}
          topWords={lexical.top_words.positive}
          bigrams={lexical.ngrams.bigram.positive}
          trigrams={lexical.ngrams.trigram.positive}
          wordcloud={lexical.wordcloud.positive}
          activeTab={activeTab}
        />

        <LexicalSideColumn
          tone="negative"
          sufficient={lexical.sufficient_sentences.negative}
          sentenceCount={counts.negative}
          threshold={lexical.min_sentences_threshold}
          topWords={lexical.top_words.negative}
          bigrams={lexical.ngrams.bigram.negative}
          trigrams={lexical.ngrams.trigram.negative}
          wordcloud={lexical.wordcloud.negative}
          activeTab={activeTab}
        />
      </div>
    </section>
  );
}

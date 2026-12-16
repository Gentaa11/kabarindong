"use client";

import { Activity, AlignLeft, BookOpen, Hash } from "lucide-react";
import type { ArticleStats } from "@/lib/types";

interface StatsBarProps {
  stats: ArticleStats;
}

export function StatsBar({ stats }: StatsBarProps) {
  const densityPct = Math.round(stats.sentiment_density * 100);

  const items = [
    {
      label: "Jumlah Kata",
      value: stats.word_count.toLocaleString("id-ID"),
      icon: AlignLeft,
    },
    {
      label: "Jumlah Kalimat",
      value: stats.sentence_count.toLocaleString("id-ID"),
      icon: Hash,
    },
    {
      label: "Estimasi Waktu Baca",
      value: `${stats.reading_time_minutes} menit`,
      icon: BookOpen,
    },
    {
      label: "Rasio Muatan Sentimen",
      value: `${densityPct}%`,
      icon: Activity,
    },
  ];

  return (
    <section aria-label="K8 Statistik Teks Artikel" className="grid grid-cols-2 gap-4 lg:grid-cols-4">
      {items.map((item) => {
        const Icon = item.icon;
        return (
          <div key={item.label} className="rounded-[20px] bg-mist-gray p-4 sm:p-5">
            <div className="flex items-center gap-2 text-xs text-ash-gray">
              <Icon className="h-3.5 w-3.5" aria-hidden="true" />
              <span>{item.label}</span>
            </div>
            <p className="mt-2 text-[22px] font-medium text-ink-black">{item.value}</p>
          </div>
        );
      })}
    </section>
  );
}

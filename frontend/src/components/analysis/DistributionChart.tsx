"use client";

import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import type { DistributionSummary } from "@/lib/types";

interface DistributionChartProps {
  distribution: DistributionSummary;
}

const COLORS = {
  positive: "#15803d",
  neutral: "#64748b",
  negative: "#b91c1c",
} as const;

export function DistributionChart({ distribution }: DistributionChartProps) {
  const data = [
    {
      key: "positive",
      name: "Positif",
      count: distribution.counts.positive,
      pct: distribution.percentages.positive,
      color: COLORS.positive,
    },
    {
      key: "neutral",
      name: "Netral",
      count: distribution.counts.neutral,
      pct: distribution.percentages.neutral,
      color: COLORS.neutral,
    },
    {
      key: "negative",
      name: "Negatif",
      count: distribution.counts.negative,
      pct: distribution.percentages.negative,
      color: COLORS.negative,
    },
  ];

  return (
    <section
      aria-labelledby="k2-heading"
      className="rounded-[24px] bg-mist-gray p-6"
    >
      <p className="text-sm text-ash-gray">K2 &middot; Distribusi Kalimat</p>
      <h2 id="k2-heading" className="mt-1 text-[20px] font-medium text-ink-black">
        Proporsi Sentimen per Kalimat
      </h2>

      <div className="mt-4 flex flex-col items-center gap-6 sm:flex-row">
        <div className="h-52 w-52 shrink-0">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={data}
                dataKey="count"
                nameKey="name"
                innerRadius={54}
                outerRadius={84}
                paddingAngle={2}
                strokeWidth={0}
              >
                {data.map((entry) => (
                  <Cell key={entry.key} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip
                formatter={(value: number, name: string) => [`${value} kalimat`, name]}
                contentStyle={{
                  borderRadius: "14px",
                  border: "1px solid #ececec",
                  fontSize: "13px",
                }}
              />
            </PieChart>
          </ResponsiveContainer>
        </div>

        <ul className="w-full space-y-3">
          {data.map((item) => (
            <li
              key={item.key}
              className="flex items-center justify-between rounded-[16px] bg-paper-white px-4 py-3 text-[15px]"
            >
              <span className="inline-flex items-center gap-2.5 text-ink-black">
                <span
                  className="h-3 w-3 rounded-full"
                  style={{ backgroundColor: item.color }}
                  aria-hidden="true"
                />
                <span>{item.name}</span>
              </span>
              <span className="text-slate-gray">
                <strong className="font-medium text-ink-black">{item.pct.toFixed(1)}%</strong>{" "}
                ({item.count} kal.)
              </span>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

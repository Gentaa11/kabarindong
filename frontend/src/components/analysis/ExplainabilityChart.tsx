"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ExplainabilitySummary, TermContribution } from "@/lib/types";

interface ExplainabilityChartProps {
  explainability: ExplainabilitySummary;
}

function FeatureSideChart({
  title,
  features,
  color,
  emptyLabel,
}: {
  title: string;
  features: TermContribution[];
  color: string;
  emptyLabel: string;
}) {
  const topFeatures = features.slice(0, 10);

  return (
    <div className="rounded-[16px] bg-paper-white p-4 sm:p-5">
      <h3 className="text-[16px] font-medium text-ink-black">{title}</h3>
      {topFeatures.length === 0 ? (
        <p className="mt-4 text-sm text-slate-gray">{emptyLabel}</p>
      ) : (
        <div className="mt-3" style={{ height: Math.max(180, topFeatures.length * 32) }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={topFeatures}
              layout="vertical"
              margin={{ top: 4, right: 16, left: 8, bottom: 4 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#ececec" horizontal={false} />
              <XAxis type="number" tick={{ fontSize: 12, fill: "#777b86" }} />
              <YAxis
                type="category"
                dataKey="term"
                width={110}
                tick={{ fontSize: 12, fill: "#17191c" }}
              />
              <Tooltip
                formatter={(val: number) => [val.toFixed(3), "Kontribusi"]}
                contentStyle={{
                  borderRadius: "12px",
                  border: "1px solid #ececec",
                  fontSize: "13px",
                }}
              />
              <Bar dataKey="contribution" fill={color} radius={[0, 8, 8, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}

export function ExplainabilityChart({ explainability }: ExplainabilityChartProps) {
  return (
    <section aria-labelledby="k5-heading" className="rounded-[24px] bg-mist-gray p-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="text-sm text-ash-gray">K5 &middot; Explainability Model</p>
          <h2 id="k5-heading" className="mt-1 text-[20px] font-medium text-ink-black">
            Kata &amp; Frasa Pemicu Sentimen
          </h2>
        </div>
        <span className="rounded-full bg-paper-white px-3 py-1 text-xs text-slate-gray">
          Metode: <code>{explainability.method}</code>
        </span>
      </div>

      <div className="mt-5 grid gap-5 md:grid-cols-2">
        <FeatureSideChart
          title="Pendorong Positif"
          features={explainability.top_positive_features}
          color="#15803d"
          emptyLabel="Tidak ada kata pemicu positif dominan pada artikel ini."
        />
        <FeatureSideChart
          title="Pendorong Negatif"
          features={explainability.top_negative_features}
          color="#b91c1c"
          emptyLabel="Tidak ada kata pemicu negatif dominan pada artikel ini."
        />
      </div>
    </section>
  );
}

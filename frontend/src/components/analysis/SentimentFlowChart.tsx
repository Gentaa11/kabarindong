"use client";

import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { SentenceResult, SentimentFlowPoint, SentimentLabel } from "@/lib/types";

interface SentimentFlowChartProps {
  flow: SentimentFlowPoint[];
  sentences: SentenceResult[];
}

interface FlowChartDatum {
  index: number;
  xLabel: string;
  is_title: boolean;
  label: SentimentLabel;
  score: number;
  snippet: string;
}

const DOT_COLORS: Record<SentimentLabel, string> = {
  positive: "#15803d",
  neutral: "#64748b",
  negative: "#b91c1c",
};

const LABEL_ID: Record<SentimentLabel, string> = {
  positive: "Positif",
  neutral: "Netral",
  negative: "Negatif",
};

interface CustomTooltipProps {
  active?: boolean;
  payload?: Array<{ payload: FlowChartDatum }>;
}

function FlowTooltip({ active, payload }: CustomTooltipProps) {
  if (!active || !payload || payload.length === 0) return null;
  const point = payload[0].payload;
  return (
    <div className="max-w-xs rounded-[16px] border border-hairline bg-paper-white p-3.5 shadow-[var(--shadow-popover)]">
      <div className="flex items-center justify-between gap-2 text-xs">
        <span className="font-medium text-ink-black">
          {point.is_title ? "Judul (Indeks 0)" : `Kalimat #${point.index}`}
        </span>
        <span style={{ color: DOT_COLORS[point.label] }} className="font-medium">
          {LABEL_ID[point.label]} ({point.score > 0 ? `+${point.score.toFixed(2)}` : point.score.toFixed(2)})
        </span>
      </div>
      <p className="mt-1.5 text-xs leading-relaxed text-slate-gray">{point.snippet}</p>
    </div>
  );
}

export function SentimentFlowChart({ flow, sentences }: SentimentFlowChartProps) {
  const snippetByIndex = new Map(sentences.map((s) => [s.index, s.text_snippet]));

  const data: FlowChartDatum[] = flow.map((pt) => ({
    index: pt.index,
    xLabel: pt.is_title ? "Judul" : `#${pt.index}`,
    is_title: pt.is_title,
    label: pt.label,
    score: pt.score,
    snippet: snippetByIndex.get(pt.index) ?? "",
  }));

  return (
    <section aria-labelledby="k3-heading" className="rounded-[24px] bg-mist-gray p-6">
      <p className="text-sm text-ash-gray">K3 &middot; Alur Sentimen Artikel</p>
      <h2 id="k3-heading" className="mt-1 text-[20px] font-medium text-ink-black">
        Perubahan Polaritas dari Judul ke Akhir Berita
      </h2>

      <div className="mt-4 h-60 w-full rounded-[16px] bg-paper-white p-3">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 12, right: 16, left: -16, bottom: 4 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#ececec" />
            <XAxis dataKey="xLabel" tick={{ fontSize: 12, fill: "#777b86" }} />
            <YAxis domain={[-1, 1]} ticks={[-1, -0.5, 0, 0.5, 1]} tick={{ fontSize: 12, fill: "#777b86" }} />
            <ReferenceLine y={0} stroke="#17191c" strokeDasharray="4 4" strokeOpacity={0.5} />
            <Tooltip content={<FlowTooltip />} />
            <Line
              type="monotone"
              dataKey="score"
              stroke="#5d2a1a"
              strokeWidth={2}
              dot={(props: { cx?: number; cy?: number; payload?: FlowChartDatum }) => {
                if (props.cx === undefined || props.cy === undefined || !props.payload) {
                  return <g key="empty" />;
                }
                return (
                  <circle
                    key={`dot-${props.payload.index}`}
                    cx={props.cx}
                    cy={props.cy}
                    r={4.5}
                    fill={DOT_COLORS[props.payload.label]}
                    stroke="#ffffff"
                    strokeWidth={1.5}
                  />
                );
              }}
              activeDot={{ r: 6, fill: "#17191c" }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}

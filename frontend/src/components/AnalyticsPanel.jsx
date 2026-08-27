import { useEffect, useState } from "react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  PieChart,
  Pie,
  Cell,
  Legend,
} from "recharts";
import { api } from "../api/api.js";

const COLORS = {
  signal: "#4FD1C5",
  amber: "#F2B84B",
  coral: "#F2646B",
  violet: "#8B7CF6",
  ink2: "#8C9BB8",
};

function StatCard({ label, value }) {
  return (
    <div className="rounded-xl border border-line bg-surface px-4 py-4">
      <p className="text-[11px] uppercase tracking-wide text-ink2">{label}</p>
      <p className="mt-1 font-display text-xl font-semibold text-white">{value}</p>
    </div>
  );
}

export default function AnalyticsPanel({ jobId }) {
  const [data, setData] = useState(null);

  useEffect(() => {
    if (!jobId) return;
    api.getJobAnalytics(jobId).then(setData).catch(() => setData(null));
  }, [jobId]);

  if (!data) {
    return (
      <div className="rounded-xl border border-dashed border-line bg-surface/40 p-10 text-center">
        <p className="text-sm text-ink2">
          Run a match first to see score distribution and category insights here.
        </p>
      </div>
    );
  }

  const bucketData = Object.entries(data.buckets).map(([k, v]) => ({ bucket: k, count: v }));
  const categoryData = Object.entries(data.category_counts).map(([k, v]) => ({ category: k, value: v }));

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-3 gap-3">
        <StatCard label="Semantic similarity" value={Math.round(data.averages.semantic_similarity || 0) + "%"} />
        <StatCard label="Skill overlap" value={Math.round(data.averages.skill_overlap_score || 0) + "%"} />
        <StatCard label="Experience fit" value={Math.round(data.averages.experience_fit_score || 0) + "%"} />
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div className="rounded-xl border border-line bg-surface p-4">
          <h4 className="mb-3 text-[12px] font-medium uppercase tracking-wide text-white">Score distribution</h4>
          <div style={{ width: "100%", height: 240 }}>
            <ResponsiveContainer>
              <BarChart data={bucketData}>
                <XAxis dataKey="bucket" tick={{ fill: "#8C9BB8", fontSize: 11 }} axisLine={{ stroke: "#253150" }} tickLine={{ stroke: "#253150" }} />
                <YAxis allowDecimals={false} tick={{ fill: "#8C9BB8", fontSize: 11 }} axisLine={{ stroke: "#253150" }} tickLine={{ stroke: "#253150" }} />
                <Tooltip
                  contentStyle={{ background: "#182238", border: "1px solid #253150", borderRadius: 8, fontSize: 12 }}
                  labelStyle={{ color: "#E7ECF5" }}
                  itemStyle={{ color: "#4FD1C5" }}
                  cursor={{ fill: "rgba(79, 209, 197, 0.06)" }}
                />
                <Bar dataKey="count" fill={COLORS.signal} radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-line bg-surface p-4">
          <h4 className="mb-3 text-[12px] font-medium uppercase tracking-wide text-white">Category breakdown</h4>
          <div style={{ width: "100%", height: 240 }}>
            <ResponsiveContainer>
              <PieChart>
                <Pie dataKey="value" data={categoryData} outerRadius={90} label={{ fill: "#8C9BB8", fontSize: 11 }}>
                  {categoryData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={[COLORS.signal, COLORS.amber, COLORS.coral, COLORS.violet, COLORS.ink2][index % 5]} stroke="#0B1220" strokeWidth={2} />
                  ))}
                </Pie>
                <Legend wrapperStyle={{ fontSize: 11, color: "#8C9BB8" }} />
                <Tooltip
                  contentStyle={{ background: "#182238", border: "1px solid #253150", borderRadius: 8, fontSize: 12 }}
                  labelStyle={{ color: "#E7ECF5" }}
                  itemStyle={{ color: "#E7ECF5" }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}

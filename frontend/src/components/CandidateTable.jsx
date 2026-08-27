import { ChevronRight, ScanLine, ChevronDown } from "lucide-react";
import { useState } from "react";
import MatchMeter from "./MatchMeter.jsx";

export default function CandidateTable({ results, scanning, onSelect, selectedId, stageFilter = "all", compareSelected = [], onCompareChange = null }) {
  const [sortBy, setSortBy] = useState("score"); // "score", "name", or "category"
  const [sortAsc, setSortAsc] = useState(false);
  const [filterCategory, setFilterCategory] = useState("all");

  if (scanning) {
    return (
      <div className="relative overflow-hidden rounded-xl border border-line bg-surface p-10 text-center">
        <div className="absolute inset-0 -translate-x-full animate-scan bg-gradient-to-r from-transparent via-signal/10 to-transparent" />
        <ScanLine size={22} className="mx-auto mb-3 text-signal" />
        <p className="text-sm text-white">Scoring candidates against the role…</p>
        <p className="mt-1 text-[11px] text-ink2">Running semantic match, skill overlap, and experience fit</p>
      </div>
    );
  }

  if (!results.length) {
    return (
      <div className="rounded-xl border border-dashed border-line bg-surface/40 p-10 text-center">
        <p className="text-sm text-ink2">
          Add a role and upload resumes, then run a match to see ranked candidates here.
        </p>
      </div>
    );
  }

  // Get unique categories
  const categories = ["all", ...new Set(results.map((r) => r.predicted_category).filter(Boolean))].sort();

  // Filter results
  let filtered = results;
  if (filterCategory !== "all") {
    filtered = filtered.filter((r) => r.predicted_category === filterCategory);
  }

  if (stageFilter !== "all") {
    filtered = filtered.filter((r) => r.stage === stageFilter);
  }

  // Sort results
  const sorted = [...filtered].sort((a, b) => {
    let aVal, bVal;
    if (sortBy === "score") {
      aVal = a.overall_score;
      bVal = b.overall_score;
    } else if (sortBy === "name") {
      aVal = (a.candidate_name || a.filename).toLowerCase();
      bVal = (b.candidate_name || b.filename).toLowerCase();
    } else if (sortBy === "category") {
      aVal = a.predicted_category || "";
      bVal = b.predicted_category || "";
    }

    if (aVal < bVal) return sortAsc ? -1 : 1;
    if (aVal > bVal) return sortAsc ? 1 : -1;
    return 0;
  });

  const handleSort = (column) => {
    if (sortBy === column) {
      setSortAsc(!sortAsc);
    } else {
      setSortBy(column);
      setSortAsc(false);
    }
  };

  const SortableHeader = ({ label, column }) => (
    <button
      onClick={() => handleSort(column)}
      className="flex items-center gap-1 text-[11px] font-medium uppercase tracking-wide text-ink2 hover:text-white transition-colors"
    >
      {label}
      {sortBy === column && (
        <ChevronDown
          size={12}
          className={`transform transition-transform ${sortAsc ? "rotate-180" : ""}`}
        />
      )}
    </button>
  );

  return (
    <div className="space-y-4">
      {/* Compare checkbox header is handled in table columns */}
      {/* Filter Controls */}
      <div className="flex items-center gap-3 rounded-lg border border-line bg-surface p-3">
        <label className="text-[12px] font-medium uppercase tracking-wide text-ink2">Filter by:</label>
        <select
          value={filterCategory}
          onChange={(e) => setFilterCategory(e.target.value)}
          className="rounded-lg border border-line bg-ink px-3 py-1.5 text-[12px] text-white outline-none focus:border-signal"
        >
          {categories.map((cat) => (
            <option key={cat} value={cat}>
              {cat === "all" ? "All Categories" : cat}
            </option>
          ))}
        </select>
        {filtered.length < results.length && (
          <span className="text-[11px] text-ink2">
            Showing {filtered.length} of {results.length}
          </span>
        )}
      </div>

      {/* Table */}
      <div className="overflow-hidden rounded-xl border border-line bg-surface">
          <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b border-line bg-ink px-5 py-3">
              <th className="px-5 py-3">
                {/* compare column */}
                <span className="sr-only">Select</span>
              </th>
              <th className="px-5 py-3">
                <SortableHeader label="Candidate" column="name" />
              </th>
              <th className="px-5 py-3">
                <SortableHeader label="Category" column="category" />
              </th>
              <th className="px-5 py-3">
                <SortableHeader label="Match signal" column="score" />
              </th>
              <th className="px-5 py-3 text-right"></th>
            </tr>
          </thead>
          <tbody>
            {sorted.length === 0 ? (
              <tr>
                <td colSpan={5} className="px-5 py-10 text-center text-[13px] text-ink2">
                  No candidates match the current filters.
                </td>
              </tr>
            ) : (
              sorted.map((r, i) => (
              <tr
                key={r.match_id}
                className={`animate-fade-up border-b border-line/60 last:border-0 transition-colors hover:bg-surface-2 ${
                  selectedId === r.match_id ? "bg-surface-2" : ""
                }`}
                style={{ animationDelay: `${i * 40}ms` }}
              >
                <td className="px-5 py-3.5">
                  <input
                    type="checkbox"
                    className="h-4 w-4"
                    checked={Array.isArray(compareSelected) && compareSelected.includes(r.match_id)}
                    onChange={(e) => {
                      const checked = e.target.checked;
                      if (typeof onCompareChange === "function") onCompareChange(r.match_id, checked);
                    }}
                    onClick={(e) => e.stopPropagation()}
                  />
                </td>
                <td className="px-5 py-3.5" onClick={() => onSelect(r)}>
                  <div className="font-medium text-white">{r.candidate_name || r.filename}</div>
                  <div className="text-[11px] text-ink2">{r.filename}</div>
                </td>
                <td className="px-5 py-3.5">
                  <div className="flex flex-col gap-1">
                    {r.predicted_category ? (
                      <span className="rounded-full border border-violet/30 bg-violet/10 px-2 py-0.5 text-[11px] text-violet inline-block">
                        {r.predicted_category}
                      </span>
                    ) : (
                      <span className="text-[11px] text-ink2">—</span>
                    )}

                    {/* Stage badge */}
                    {r.stage ? (
                      <span className={`rounded-full px-2 py-0.5 text-[11px] font-medium ${
                        r.stage === "shortlisted" || r.stage === "hired"
                          ? "border border-signal/30 bg-signal/10 text-signal"
                          : r.stage === "interviewing"
                          ? "border border-amber/30 bg-amber/10 text-amber"
                          : r.stage === "rejected"
                          ? "border border-coral/30 bg-coral/10 text-coral"
                          : "text-ink2"
                      }`}> 
                        {r.stage}
                      </span>
                    ) : (
                      <span className="text-[11px] text-ink2">—</span>
                    )}
                  </div>
                </td>
                <td className="px-5 py-3.5">
                  <MatchMeter score={r.overall_score} size="sm" />
                </td>
                <td className="px-5 py-3.5 text-right">
                  <ChevronRight size={16} className="inline text-ink2" />
                </td>
              </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

import { useEffect, useMemo, useState } from "react";
import { Search, FileText, ArrowDown, ChevronDown } from "lucide-react";
import { api } from "../api/api.js";
import CandidateDetail from "../components/CandidateDetail.jsx";
import MatchMeter from "../components/MatchMeter.jsx";

const STAGES = ["new", "screened", "shortlisted", "interviewing", "rejected", "hired"];

function StatCard({ label, value }) {
  return (
    <div className="rounded-xl border border-line bg-surface px-4 py-4">
      <p className="text-[11px] uppercase tracking-wide text-ink2">{label}</p>
      <p className="mt-1 font-display text-2xl font-semibold text-white">{value}</p>
    </div>
  );
}

function SkillPill({ skill }) {
  return (
    <span className="inline-flex items-center rounded-full border border-surface/60 bg-surface px-2.5 py-1 text-[11px] text-ink2">
      {skill}
    </span>
  );
}

function StageBadge({ stage }) {
  const classes = {
    new: "border border-surface-2 bg-surface text-ink2",
    screened: "border border-amber/30 bg-amber/10 text-amber",
    shortlisted: "border border-signal/30 bg-signal/10 text-signal",
    interviewing: "border border-amber/30 bg-amber/10 text-amber",
    rejected: "border border-coral/30 bg-coral/10 text-coral",
    hired: "border border-signal/30 bg-signal/10 text-signal",
  };
  return (
    <span className={`rounded-full px-2 py-1 text-[11px] font-semibold ${classes[stage] || classes.new}`}>
      {stage}
    </span>
  );
}

export default function CandidateDirectory() {
  const [candidates, setCandidates] = useState([]);
  const [hasEverLoadedAny, setHasEverLoadedAny] = useState(null); // null = unknown yet, true/false once known
  const [stageSummary, setStageSummary] = useState(null);
  const [searchInput, setSearchInput] = useState("");
  const [searchTerm, setSearchTerm] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("all");
  const [stageFilter, setStageFilter] = useState("all");
  const [selected, setSelected] = useState(null);
  const [filters, setFilters] = useState({});
  const [loading, setLoading] = useState(true);

  // Debounce the raw search input so typing doesn't fire a request per keystroke.
  useEffect(() => {
    const t = setTimeout(() => setSearchTerm(searchInput.trim()), 350);
    return () => clearTimeout(t);
  }, [searchInput]);

  useEffect(() => {
    const params = {
      ...(searchTerm ? { search: searchTerm } : {}),
      ...(categoryFilter !== "all" ? { category: categoryFilter } : {}),
      ...(stageFilter !== "all" ? { stage: stageFilter } : {}),
    };
    setFilters(params);
  }, [searchTerm, categoryFilter, stageFilter]);

  const hasActiveFilters = Boolean(searchTerm || categoryFilter !== "all" || stageFilter !== "all");

  useEffect(() => {
    const controller = new AbortController();
    const fetchCandidates = async () => {
      setLoading(true);
      try {
        const data = await api.getCandidates(filters, { signal: controller.signal });
        setCandidates(data);
        // Only trust this to mean "the directory is truly empty" when no
        // filters are active — a filtered zero-result set says nothing about
        // whether candidates exist overall.
        if (!hasActiveFilters) setHasEverLoadedAny(data.length > 0);
      } catch (e) {
        if (e.name !== "CanceledError") console.error(e);
      } finally {
        setLoading(false);
      }
    };
    fetchCandidates();
    return () => controller.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filters]);

  useEffect(() => {
    const controller = new AbortController();
    const fetchSummary = async () => {
      try {
        const data = await api.getCandidateStageSummary();
        setStageSummary(data);
      } catch (e) {
        if (e.name !== "CanceledError") console.error(e);
      }
    };
    fetchSummary();
    return () => controller.abort();
  }, [candidates.length]);

  const [totalCount, setTotalCount] = useState(null);

  useEffect(() => {
    // Fetch the true unfiltered total once on mount (and whenever the
    // filtered list changes size, in case a new upload just landed) — kept
    // separate from `candidates` so the stat card doesn't misleadingly
    // shrink when the user applies a search/category/stage filter.
    let cancelled = false;
    api.getCandidates({}).then((data) => {
      if (!cancelled) setTotalCount(data.length);
    }).catch(() => {});
    return () => { cancelled = true; };
  }, [candidates.length]);

  const categoryOptions = useMemo(() => {
    const categories = [...new Set(candidates.map((candidate) => candidate.predicted_category).filter(Boolean))];
    return ["all", ...categories];
  }, [candidates]);

  const downloadCsv = async () => {
    try {
      const blob = await api.exportCandidatesCSV(filters);
      const url = window.URL.createObjectURL(new Blob([blob]));
      const a = document.createElement("a");
      a.href = url;
      a.download = "candidates_export.csv";
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    } catch (e) {
      console.error(e);
    }
  };

  const downloadReport = async (resumeId) => {
    try {
      const blob = await api.downloadResumeReport(resumeId);
      const url = window.URL.createObjectURL(new Blob([blob]));
      const a = document.createElement("a");
      a.href = url;
      a.download = `candidate_${resumeId}_report.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    } catch (e) {
      console.error(e);
    }
  };

  if (hasEverLoadedAny === false && !hasActiveFilters) {
    return (
      <div className="mx-auto max-w-6xl px-8 py-8">
        <div className="rounded-xl border border-line bg-surface p-8 text-center">
          <h2 className="text-xl font-semibold text-white">No candidates yet</h2>
          <p className="mt-2 text-sm text-ink2">
            Upload resumes from the Screening console to populate the candidate directory.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl px-8 py-8">
      <div className="mb-6 flex flex-col gap-4 xl:flex-row xl:items-center xl:justify-between">
        <div>
          <h2 className="font-display text-xl font-semibold text-white">Candidates directory</h2>
          <p className="text-[13px] text-ink2">Browse every uploaded candidate and review their match history across roles.</p>
        </div>
        <button
          onClick={downloadCsv}
          className="rounded-lg border border-line bg-surface px-4 py-2.5 text-[13px] font-medium text-ink transition-colors hover:bg-surface-2"
        >
          Export all to CSV
        </button>
      </div>

      <div className="mb-6 grid gap-3 lg:grid-cols-3">
        <StatCard label="Total candidates" value={totalCount != null ? totalCount : "—"} />
        <StatCard label="Matched stages" value={stageSummary ? Object.values(stageSummary).reduce((sum, count) => sum + count, 0) : "—"} />
        <StatCard label="Categories represented" value={categoryOptions.length - 1 || "—"} />
      </div>

      <div className="mb-6 grid gap-3 lg:grid-cols-3">
        <div className="rounded-xl border border-line bg-surface p-4">
          <label className="block text-[11px] font-medium uppercase tracking-wide text-ink2">Search</label>
          <div className="mt-2 flex items-center gap-2 rounded-lg border border-line bg-ink px-3 py-2">
            <Search size={16} className="text-ink2" />
            <input
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              placeholder="Name, filename, skill..."
              className="w-full bg-transparent text-sm text-white outline-none"
            />
          </div>
        </div>

        <div className="rounded-xl border border-line bg-surface p-4">
          <label className="block text-[11px] font-medium uppercase tracking-wide text-ink2">Category</label>
          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="mt-2 w-full rounded-lg border border-line bg-ink px-3 py-2 text-sm text-white outline-none"
          >
            {categoryOptions.map((cat) => (
              <option key={cat} value={cat}>
                {cat === "all" ? "All categories" : cat}
              </option>
            ))}
          </select>
        </div>

        <div className="rounded-xl border border-line bg-surface p-4">
          <label className="block text-[11px] font-medium uppercase tracking-wide text-ink2">Stage</label>
          <select
            value={stageFilter}
            onChange={(e) => setStageFilter(e.target.value)}
            className="mt-2 w-full rounded-lg border border-line bg-ink px-3 py-2 text-sm text-white outline-none"
          >
            <option value="all">All stages</option>
            {STAGES.map((stage) => (
              <option key={stage} value={stage}>
                {stage}
              </option>
            ))}
          </select>
        </div>
      </div>

      {loading ? (
        <div className="rounded-xl border border-line bg-surface p-10 text-center text-[13px] text-ink2">
          Loading candidates…
        </div>
      ) : candidates.length === 0 ? (
        <div className="rounded-xl border border-dashed border-line bg-surface/40 p-10 text-center">
          <p className="text-sm text-ink2">No candidates match the current search/filters.</p>
          <button
            onClick={() => {
              setSearchInput("");
              setCategoryFilter("all");
              setStageFilter("all");
            }}
            className="mt-3 rounded-lg border border-line px-3 py-1.5 text-[12px] text-ink2 transition-colors hover:border-signal/40 hover:text-white"
          >
            Clear filters
          </button>
        </div>
      ) : (
      <div className="overflow-hidden rounded-xl border border-line bg-surface">
        <table className="min-w-full text-left text-sm">
          <thead>
            <tr className="border-b border-line bg-ink">
              <th className="px-5 py-4 text-[11px] uppercase tracking-wide text-ink2">Candidate</th>
              <th className="px-5 py-4 text-[11px] uppercase tracking-wide text-ink2">Category</th>
              <th className="px-5 py-4 text-[11px] uppercase tracking-wide text-ink2">Skills</th>
              <th className="px-5 py-4 text-[11px] uppercase tracking-wide text-ink2">Matches</th>
              <th className="px-5 py-4 text-[11px] uppercase tracking-wide text-ink2"></th>
            </tr>
          </thead>
          <tbody>
            {candidates.map((candidate) => (
              <tr
                key={candidate.id}
                className="border-b border-line/60 transition-colors hover:bg-surface-2 cursor-pointer"
                onClick={() =>
                  setSelected({
                    ...candidate,
                    // ensure CandidateDetail can rely on `resume_id` and a top-match `job_id`
                    resume_id: candidate.resume_id || candidate.id,
                    job_id:
                      candidate.match_history && candidate.match_history.length
                        ? candidate.match_history[0].job_id
                        : null,
                  })
                }
              >
                <td className="px-5 py-4 align-top">
                  <div className="font-medium text-white">{candidate.candidate_name || candidate.filename}</div>
                  <div className="text-[11px] text-ink2">{candidate.filename}</div>
                  <div className="mt-2 text-[11px] text-ink2">
                    {candidate.years_experience != null ? `${candidate.years_experience.toFixed(1)} yrs` : "—"}
                  </div>
                </td>
                <td className="px-5 py-4 align-top">
                  {candidate.predicted_category ? (
                    <span className="rounded-full border border-violet/30 bg-violet/10 px-2 py-1 text-[11px] text-violet">
                      {candidate.predicted_category}
                    </span>
                  ) : (
                    <span className="text-[11px] text-ink2">Unknown</span>
                  )}
                </td>
                <td className="px-5 py-4 align-top">
                  <div className="flex flex-wrap gap-2">
                    {candidate.extracted_skills.slice(0, 5).map((skill) => (
                      <SkillPill key={skill.skill} skill={skill.skill} />
                    ))}
                    {candidate.extracted_skills.length > 5 && (
                      <span className="text-[11px] text-ink2">+{candidate.extracted_skills.length - 5} more</span>
                    )}
                  </div>
                </td>
                <td className="px-5 py-4 align-top">
                  <div className="space-y-2">
                    {candidate.match_history.length === 0 ? (
                      <span className="text-[11px] text-ink2">No matches yet</span>
                    ) : (
                      candidate.match_history.slice(0, 2).map((match) => (
                        <div key={`${candidate.id}-${match.job_id}`} className="rounded-2xl border border-line/50 bg-ink/80 p-3">
                          <div className="flex items-center justify-between gap-3">
                            <p className="text-[13px] text-white">{match.job_title}</p>
                            <StageBadge stage={match.stage} />
                          </div>
                          <div className="mt-2 flex items-center justify-between gap-3">
                            <MatchMeter score={match.overall_score || 0} size="sm" />
                          </div>
                        </div>
                      ))
                    )}
                    {candidate.match_history.length > 2 && (
                      <p className="text-[11px] text-ink2">+{candidate.match_history.length - 2} more matches</p>
                    )}
                  </div>
                </td>
                <td className="px-5 py-4 align-top text-right">
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      downloadReport(candidate.id);
                    }}
                    className="inline-flex items-center gap-2 rounded-lg border border-line bg-surface px-3 py-2 text-[12px] font-medium text-ink transition-colors hover:bg-surface-2"
                  >
                    <FileText size={14} /> Report
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      )}

      <CandidateDetail result={selected} onClose={() => setSelected(null)} />
    </div>
  );
}

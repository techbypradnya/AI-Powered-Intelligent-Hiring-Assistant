import { useEffect, useState } from "react";
import { PlayCircle, TrendingUp, Users, BarChart3 } from "lucide-react";
import { api } from "../api/api.js";
import JobPanel from "../components/JobPanel.jsx";
import UploadResumes from "../components/UploadResumes.jsx";
import CandidateTable from "../components/CandidateTable.jsx";
import CandidateDetail from "../components/CandidateDetail.jsx";
import AnalyticsPanel from "../components/AnalyticsPanel.jsx";
import PipelineBoard from "../components/PipelineBoard.jsx";

function StatCard({ icon: Icon, label, value, trend }) {
  return (
    <div className="rounded-xl border border-line bg-surface px-4 py-4">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-[11px] uppercase tracking-wide text-ink2">{label}</p>
          <p className="mt-1 font-display text-2xl font-semibold text-white">{value}</p>
          {trend && <p className="mt-0.5 text-[11px] text-signal">{trend}</p>}
        </div>
        <Icon size={20} className="text-ink2" />
      </div>
    </div>
  );
}

export default function Dashboard() {
  const [jobs, setJobs] = useState([]);
  const [activeJob, setActiveJob] = useState(null);
  const [resumes, setResumes] = useState([]);
  const [results, setResults] = useState([]);
  const [selected, setSelected] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [scanning, setScanning] = useState(false);
  const [error, setError] = useState("");
  const [stageFilter, setStageFilter] = useState("all");
  const [viewMode, setViewMode] = useState("candidates"); // 'candidates', 'pipeline', or 'analytics'
  const [compareSelected, setCompareSelected] = useState([]);

  useEffect(() => {
    api.listJobs().then(setJobs).catch(() => {});
    api.listResumes().then(setResumes).catch(() => {});
  }, []);

  const createJob = async (payload) => {
    const job = await api.createJob(payload);
    setJobs((j) => [...j, job]);
    setActiveJob(job);
  };

  const uploadResumes = async (fileList) => {
    setUploading(true);
    setError("");
    try {
      const uploaded = await api.uploadResumes(fileList);
      setResumes((r) => [...r, ...uploaded]);
    } catch (e) {
      setError("Upload failed — check that the backend is running and the file types are supported.");
    } finally {
      setUploading(false);
    }
  };

  const runMatch = async () => {
    if (!activeJob || resumes.length === 0) return;
    setScanning(true);
    setError("");
    try {
      const matches = await api.runMatch(activeJob.id, resumes.map((r) => r.id));
      setResults(matches);
    } catch (e) {
      const detail = e?.response?.data?.detail;
      setError(
        detail
          ? `Matching failed: ${detail}`
          : "Matching failed — check the backend terminal for the full error (often a missing sentence-transformers/faiss install, or a blocked model download on first run)."
      );
    } finally {
      setScanning(false);
    }
  };

  // Calculate summary stats
  const totalCandidates = results.length;
  const avgScore =
    results.length > 0
      ? (results.reduce((sum, r) => sum + r.overall_score, 0) / results.length).toFixed(0)
      : "—";

  const categoryFreq = {};
  results.forEach((r) => {
    if (r.predicted_category) {
      categoryFreq[r.predicted_category] = (categoryFreq[r.predicted_category] || 0) + 1;
    }
  });

  const updateMatchStage = async (matchId, stage) => {
    if (!matchId) return;
    try {
      const updated = await api.updateMatch(matchId, { stage });
      setResults((current) =>
        current.map((item) =>
          item.match_id === updated.match_id ? { ...item, stage: updated.stage } : item
        )
      );
    } catch (e) {
      console.error("Failed to update stage", e);
    }
  };
  const mostCommonCategory =
    Object.keys(categoryFreq).length > 0
      ? Object.keys(categoryFreq).reduce((a, b) => (categoryFreq[a] > categoryFreq[b] ? a : b))
      : "—";

  return (
    <div className="mx-auto max-w-6xl px-8 py-8">
      <div className="mb-6 flex items-end justify-between">
        <div>
          <h2 className="font-display text-xl font-semibold text-white">Screening console</h2>
          <p className="text-[13px] text-ink2">
            Define a role, load candidate resumes, and run an explainable match.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={runMatch}
            disabled={!activeJob || resumes.length === 0 || scanning}
            className="flex items-center gap-2 rounded-lg bg-signal px-4 py-2.5 text-[13px] font-medium text-ink transition-colors hover:bg-signal/90 disabled:cursor-not-allowed disabled:opacity-40"
          >
            <PlayCircle size={16} />
            Run match
          </button>
          <button
            onClick={async () => {
              if (!activeJob) return;
              try {
                const blob = await api.exportJobCSV(activeJob.id);
                const url = window.URL.createObjectURL(new Blob([blob]));
                const a = document.createElement("a");
                a.href = url;
                a.download = `job_${activeJob.id}_matches.csv`;
                document.body.appendChild(a);
                a.click();
                a.remove();
                window.URL.revokeObjectURL(url);
              } catch (e) {
                // ignore
              }
            }}
            disabled={!activeJob}
            className="rounded-lg border border-line bg-surface px-3 py-2.5 text-[13px] font-medium text-ink transition-colors hover:bg-surface-2 disabled:cursor-not-allowed disabled:opacity-40"
          >
            Export CSV
          </button>
        </div>
      </div>

      {error && (
        <div className="mb-5 rounded-lg border border-coral/30 bg-coral/10 px-4 py-2.5 text-[12px] text-coral">
          {error}
        </div>
      )}

      {/* Summary Stats */}
      {results.length > 0 && (
        <div className="mb-6 grid grid-cols-3 gap-3">
          <StatCard
            icon={Users}
            label="Candidates Screened"
            value={totalCandidates}
          />
          <StatCard
            icon={TrendingUp}
            label="Average Match Score"
            value={avgScore === "—" ? "—" : `${avgScore}%`}
          />
          <StatCard
            icon={BarChart3}
            label="Most Common Category"
            value={mostCommonCategory}
          />
        </div>
      )}

      <div className="grid grid-cols-[320px_1fr] gap-6">
        <div className="space-y-5">
          <JobPanel jobs={jobs} activeJob={activeJob} onSelectJob={setActiveJob} onCreateJob={createJob} />
          <UploadResumes onUpload={uploadResumes} resumeCount={resumes.length} uploading={uploading} />
        </div>

        <div className="space-y-4">
          <div className="flex items-center gap-3">
            <label className="text-[12px] font-medium uppercase tracking-wide text-ink2">Stage:</label>
            <select
              value={stageFilter}
              onChange={(e) => setStageFilter(e.target.value)}
              className="rounded-lg border border-line bg-ink px-3 py-1.5 text-[12px] text-white outline-none focus:border-signal"
            >
              {['all','new','screened','shortlisted','interviewing','rejected','hired'].map((s) => (
                <option key={s} value={s}>{s === 'all' ? 'All Stages' : s}</option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={() => setViewMode("candidates")}
              className={`rounded-lg px-3 py-1.5 text-[13px] font-medium ${viewMode === 'candidates' ? 'bg-surface-2 text-white' : 'text-ink2'}`}
            >
              Table view
            </button>
            <button
              onClick={() => setViewMode("pipeline")}
              className={`rounded-lg px-3 py-1.5 text-[13px] font-medium ${viewMode === 'pipeline' ? 'bg-surface-2 text-white' : 'text-ink2'}`}
            >
              Pipeline view
            </button>
            <button
              onClick={() => setViewMode("analytics")}
              className={`rounded-lg px-3 py-1.5 text-[13px] font-medium ${viewMode === 'analytics' ? 'bg-surface-2 text-white' : 'text-ink2'}`}
            >
              Analytics
            </button>
          </div>

          {viewMode === 'candidates' ? (
            <>
              <CandidateTable
                results={results}
                scanning={scanning}
                onSelect={setSelected}
                selectedId={selected?.match_id}
                stageFilter={stageFilter}
                compareSelected={compareSelected}
                onCompareChange={(matchId, checked) => {
                  setCompareSelected((prev) => {
                    const next = prev.slice();
                    if (checked) {
                      if (!next.includes(matchId)) next.push(matchId);
                      // limit to 3
                      if (next.length > 3) next.shift();
                    } else {
                      return next.filter((x) => x !== matchId);
                    }
                    return next;
                  });
                }}
              />

              {compareSelected.length >= 2 && (
                <div className="mt-4 rounded-xl border border-line bg-surface p-4">
                  <h4 className="mb-3 text-[12px] font-medium uppercase tracking-wide text-white">Compare candidates</h4>
                  <div className="grid" style={{ gridTemplateColumns: `repeat(${compareSelected.length}, 1fr)` }}>
                    {compareSelected.map((mid) => {
                      const item = results.find((r) => r.match_id === mid);
                      return (
                        <div key={mid} className="rounded-lg border border-line/50 bg-ink p-3 m-2">
                          <h5 className="font-medium text-white">{item?.candidate_name || item?.filename}</h5>
                          <p className="text-[12px] text-ink2">Score: {Math.round(item?.overall_score || 0)}%</p>
                          <ul className="mt-2 text-[12px] text-ink2">
                            <li>Semantic: {Math.round(item?.semantic_similarity || 0)}%</li>
                            <li>Skill overlap: {Math.round(item?.skill_overlap_score || 0)}%</li>
                            <li>Experience fit: {Math.round(item?.experience_fit_score || 0)}%</li>
                          </ul>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}
            </>
          ) : viewMode === 'pipeline' ? (
            <PipelineBoard results={results} onUpdateStage={updateMatchStage} />
          ) : (
            <AnalyticsPanel jobId={activeJob?.id} />
          )}
        </div>
      </div>

      <CandidateDetail result={selected} onClose={() => setSelected(null)} />
    </div>
  );
}

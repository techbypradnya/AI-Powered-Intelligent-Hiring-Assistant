import { X, CheckCircle2, AlertCircle, FileText, Briefcase } from "lucide-react";
import { useState, useEffect } from "react";
import MatchMeter from "./MatchMeter.jsx";
import ChatPanel from "./ChatPanel.jsx";
import AIInterviewPanel from "./AIInterviewPanel.jsx";
import ScorecardForm from "./ScorecardForm.jsx";
import { api } from "../api/api.js";

function SubScore({ label, value }) {
  return (
    <div className="rounded-lg border border-line bg-ink px-3 py-2.5">
      <p className="text-[10px] uppercase tracking-wide text-ink2">{label}</p>
      <p className="font-mono text-lg font-medium text-white">{value.toFixed(0)}</p>
    </div>
  );
}

function SkillsGrouped({ matched, missing }) {
  // Group matched skills by category
  const skillsByCategory = {};
  matched.forEach((item) => {
    const skill = item.skill || item;
    const category = item.category || "other";
    if (!skillsByCategory[category]) {
      skillsByCategory[category] = [];
    }
    skillsByCategory[category].push(skill);
  });

  const categoryLabels = {
    programming_languages: "Programming Languages",
    web_frameworks: "Web Frameworks",
    data_ml: "Data & ML",
    cloud_devops: "Cloud & DevOps",
    databases: "Databases",
    soft_skills: "Soft Skills",
    other: "Other",
  };

  const sortedCategories = Object.keys(skillsByCategory).sort((a, b) => {
    const order = [
      "programming_languages",
      "web_frameworks",
      "data_ml",
      "cloud_devops",
      "databases",
      "soft_skills",
      "other",
    ];
    return order.indexOf(a) - order.indexOf(b);
  });

  return (
    <div className="space-y-4">
      {sortedCategories.map((category) => (
        <div key={category} className="space-y-2">
          <h4 className="text-[12px] font-medium uppercase tracking-wide text-ink2">
            {categoryLabels[category] || category}
          </h4>
          <div className="flex flex-wrap gap-2">
            {skillsByCategory[category].map((skill) => (
              <span
                key={skill}
                className="rounded-full border border-signal/30 bg-signal/10 px-2.5 py-1 text-[11px] font-medium text-signal"
              >
                {skill}
              </span>
            ))}
          </div>
        </div>
      ))}

      {missing.length > 0 && (
        <div className="border-t border-line/50 pt-4">
          <h4 className="mb-2 text-[12px] font-medium uppercase tracking-wide text-coral">
            Missing Skills ({missing.length})
          </h4>
          <div className="flex flex-wrap gap-2">
            {missing.map((item) => {
              const skill = item.skill || item;
              return (
                <span
                  key={skill}
                  className="rounded-full border border-coral/30 bg-coral/10 px-2.5 py-1 text-[11px] line-through text-coral/70"
                >
                  {skill}
                </span>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}

const TABS = ["Overview", "Skills", "Experience & Education", "Ask", "Interview"];

export default function CandidateDetail({ result, onClose }) {
  const [activeTab, setActiveTab] = useState(0);
  const [stage, setStage] = useState(result?.stage || "new");
  const [notes, setNotes] = useState(result?.notes || "");
  // Which job/match we're currently viewing (job_id)
  const [selectedJobId, setSelectedJobId] = useState(
    result?.job_id || (result?.match_history && result.match_history[0] && result.match_history[0].job_id) || null
  );
  // Full MatchResult fetched from server when opening from a CandidateWithMatches context
  const [fullMatch, setFullMatch] = useState(null);
  const [availableJobs, setAvailableJobs] = useState([]);

  useEffect(() => {
    setStage(result?.stage || "new");
    setNotes(result?.notes || "");
  }, [result]);

  useEffect(() => {
    // reset selected job when a new candidate is opened
    setSelectedJobId(result?.job_id || (result?.match_history && result.match_history[0] && result.match_history[0].job_id) || null);
    setFullMatch(null);
  }, [result]);

  useEffect(() => {
    // If `result` already contains a full MatchResult (from Screening), use it.
    if (!result) return;
    const hasFullMatchShape = !!result.match_id || typeof result.overall_score !== "undefined";
    if (hasFullMatchShape) {
      setFullMatch(result);
      return;
    }

    // Otherwise, if we have a selectedJobId, fetch matches for that job and find this resume's match
    async function fetchMatch() {
      if (!selectedJobId) {
        setFullMatch(null);
        return;
      }
      try {
        const matches = await api.getMatches(selectedJobId);
        const resumeId = result.resume_id || result.id;
        const found = matches.find((m) => m.resume_id === resumeId);
        setFullMatch(found || null);
      } catch (e) {
        console.error(e);
        setFullMatch(null);
      }
    }

    fetchMatch();
  }, [result, selectedJobId]);

  useEffect(() => {
    // load jobs list for job picker when needed
    async function loadJobs() {
      try {
        const jobs = await api.listJobs();
        setAvailableJobs(jobs || []);
      } catch (e) {
        // ignore
      }
    }
    loadJobs();
  }, []);

  const updateMatchField = async (field, value) => {
    const matchId = view.match_id;
    if (!matchId) return;
    try {
      const updated = await api.updateMatch(matchId, { [field]: value });
      // update the locally cached fullMatch (if any) and displayed notes/stage
      setFullMatch(updated);
      setStage(updated.stage);
      setNotes(updated.notes || "");
    } catch (e) {
      // ignore for now; could show toast
    }
  };

  if (!result) return null;

  // Compose a view object that prefers fullMatch values when available,
  // falling back to candidate-level fields (so opening from the directory
  // doesn't crash the UI that expects a MatchResult shape).
  const view = {
    // candidate-level
    id: result.id,
    resume_id: result.resume_id || result.id,
    candidate_name: result.candidate_name || result.filename,
    filename: result.filename,
    predicted_category: result.predicted_category,
    years_experience: result.years_experience,
    extracted_skills: result.extracted_skills || [],
    raw_text_preview: result.raw_text_preview || "",
    match_history: result.match_history || [],
    // match-level (prefer fullMatch)
    match_id: fullMatch?.match_id || fullMatch?.match_id || result.match_id,
    job_id: fullMatch?.job_id || selectedJobId || result.job_id || (result.match_history && result.match_history[0] && result.match_history[0].job_id) || null,
    overall_score: typeof fullMatch?.overall_score !== "undefined" ? fullMatch.overall_score : result.overall_score,
    semantic_similarity: typeof fullMatch?.semantic_similarity !== "undefined" ? fullMatch.semantic_similarity : result.semantic_similarity || 0,
    skill_overlap_score: typeof fullMatch?.skill_overlap_score !== "undefined" ? fullMatch.skill_overlap_score : result.skill_overlap_score || 0,
    experience_fit_score: typeof fullMatch?.experience_fit_score !== "undefined" ? fullMatch.experience_fit_score : result.experience_fit_score || 0,
    matched_skills: fullMatch?.matched_skills || result.matched_skills || [],
    missing_skills: fullMatch?.missing_skills || result.missing_skills || [],
    feedback_summary: fullMatch?.feedback_summary || result.feedback_summary || "",
    strengths: fullMatch?.strengths || result.strengths || [],
    gaps: fullMatch?.gaps || result.gaps || [],
    stage: fullMatch?.stage || result.stage,
    notes: fullMatch?.notes || result.notes || "",
  };
  // Handle both old string format and new dict format for skills (use view)
  const matchedSkills = (view.matched_skills || []).map((s) =>
    typeof s === "string" ? { skill: s, category: "other" } : s
  );
  const missingSkills = (view.missing_skills || []).map((s) =>
    typeof s === "string" ? { skill: s, category: "other" } : s
  );

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/50 backdrop-blur-[2px]" onClick={onClose}>
      <div
        onClick={(e) => e.stopPropagation()}
        className="flex h-full w-full max-w-2xl animate-fade-up flex-col border-l border-line bg-surface"
      >
        {/* Header */}
        <div className="flex items-start justify-between border-b border-line px-6 py-5">
          <div>
            <h2 className="font-display text-lg font-semibold text-white">
              {view.candidate_name || view.filename}
            </h2>
            <p className="text-[12px] text-ink2">{view.filename}</p>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={async () => {
                  try {
                    const blob = await api.downloadResumeReport(view.resume_id);
                  const url = window.URL.createObjectURL(new Blob([blob]));
                  const a = document.createElement("a");
                  a.href = url;
                  a.download = `${view.candidate_name || view.filename}_report.pdf`;
                  document.body.appendChild(a);
                  a.click();
                  a.remove();
                  window.URL.revokeObjectURL(url);
                } catch (e) {
                  // ignore
                }
              }}
              className="rounded-lg bg-signal px-3 py-1.5 text-[13px] font-medium text-ink hover:bg-signal/90"
            >
              Download report
            </button>
            <button onClick={onClose} className="rounded-md p-1.5 text-ink2 hover:bg-surface-2 hover:text-white">
              <X size={18} />
            </button>
          </div>
        </div>

        {/* Tab Navigation */}
        <div className="flex border-b border-line bg-ink">
          {/* If candidate has multiple matches, let the user pick which one to view */}
          {result.match_history && result.match_history.length > 1 && (
            <div className="px-4 py-3">
              <label className="mr-2 text-ink2">Viewing match for:</label>
              <select
                value={selectedJobId || ""}
                onChange={(e) => setSelectedJobId(e.target.value ? Number(e.target.value) : null)}
                className="rounded-md bg-ink text-white"
              >
                {result.match_history.map((m) => (
                  <option key={m.job_id} value={m.job_id}>
                    {m.job_title} — {m.stage} {m.overall_score ? `(${m.overall_score})` : ""}
                  </option>
                ))}
              </select>
            </div>
          )}
          {TABS.map((tab, i) => (
            <button
              key={i}
              onClick={() => setActiveTab(i)}
              className={`flex-1 border-b-2 px-4 py-3 text-center text-[13px] font-medium transition-colors ${
                activeTab === i
                  ? "border-signal text-white"
                  : "border-transparent text-ink2 hover:text-white"
              }`}
            >
              {tab}
            </button>
          ))}
        </div>

        {/* Tab Content */}
        <div className="flex-1 overflow-y-auto">
          {/* Overview Tab */}
          {activeTab === 0 && (
            <div className="space-y-5 p-6">
              <div>
                <div className="mb-4">
                  <MatchMeter score={Number(view.overall_score || 0)} />
                </div>

                  <div className="mb-4 flex flex-col gap-3">
                    <p className="text-[13px] leading-relaxed text-ink2">{view.feedback_summary}</p>

                  <div className="flex items-center gap-3">
                    <label className="text-[12px] font-medium uppercase tracking-wide text-ink2">Stage</label>
                    <select
                      value={stage}
                      onChange={(e) => {
                        setStage(e.target.value);
                        updateMatchField("stage", e.target.value);
                      }}
                      className="rounded-lg border border-line bg-ink px-3 py-1.5 text-[12px] text-white outline-none focus:border-signal"
                    >
                      {['new','screened','shortlisted','interviewing','rejected','hired'].map((s) => (
                        <option key={s} value={s}>{s}</option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label className="mb-2 block text-[12px] font-medium text-ink2">Notes</label>
                    <textarea
                      value={notes}
                      onChange={(e) => setNotes(e.target.value)}
                      onBlur={() => updateMatchField("notes", notes)}
                      className="w-full rounded-lg border border-line bg-ink p-3 text-[13px] text-white outline-none"
                      rows={4}
                    />
                  </div>
                </div>
              </div>
              {view.match_id || (view.match_history && view.match_history.length > 0) ? (
                <>
                  <div>
                    <h3 className="mb-3 text-[12px] font-medium uppercase tracking-wide text-white">
                      Score Breakdown
                    </h3>
                    <div className="grid grid-cols-3 gap-2">
                      <SubScore label="Semantic fit" value={Number(view.semantic_similarity || 0)} />
                      <SubScore label="Skill coverage" value={Number(view.skill_overlap_score || 0)} />
                      <SubScore label="Experience" value={Number(view.experience_fit_score || 0)} />
                    </div>
                  </div>

                  <div className="space-y-4 border-t border-line pt-5">
                    <div>
                      <div className="mb-2 flex items-center gap-1.5 text-[12px] font-medium text-signal">
                        <CheckCircle2 size={14} /> Strengths
                      </div>
                      <ul className="space-y-1.5">
                        {view.strengths.map((s, i) => (
                          <li key={i} className="text-[13px] leading-relaxed text-ink2">· {s}</li>
                        ))}
                      </ul>
                    </div>
                    <div>
                      <div className="mb-2 flex items-center gap-1.5 text-[12px] font-medium text-amber">
                        <AlertCircle size={14} /> Gaps
                      </div>
                      <ul className="space-y-1.5">
                        {view.gaps.map((g, i) => (
                          <li key={i} className="text-[13px] leading-relaxed text-ink2">· {g}</li>
                        ))}
                      </ul>
                    </div>
                  </div>
                </>
              ) : null}
            </div>
          )}

          {/* Skills Tab */}
          {activeTab === 1 && (
            <div className="p-6">
              <SkillsGrouped matched={matchedSkills} missing={missingSkills} />
            </div>
          )}

          {/* Experience & Education Tab */}
          {activeTab === 2 && (
            <div className="space-y-4 p-6">
              <div className="space-y-3 rounded-lg border border-line/50 bg-ink p-4">
                <div className="flex items-center gap-2">
                  <Briefcase size={14} className="text-signal" />
                  <h3 className="text-[12px] font-medium uppercase tracking-wide text-white">Years of Experience</h3>
                </div>
                <p className="text-[14px] font-medium text-white">
                  {view.years_experience != null
                    ? `${Number(view.years_experience).toFixed(1)} years`
                    : "Not specified"}
                </p>
              </div>

              <div className="space-y-3 rounded-lg border border-line/50 bg-ink p-4">
                <div className="flex items-center gap-2">
                  <FileText size={14} className="text-amber" />
                  <h3 className="text-[12px] font-medium uppercase tracking-wide text-white">Background</h3>
                </div>
                <p className="whitespace-pre-wrap text-[12px] leading-relaxed text-ink2">
                  {view.raw_text_preview || "No preview available"}
                </p>
              </div>
            </div>
          )}

          {/* Ask Tab */}
          {activeTab === 3 && (
            <div className="h-full">
              <ChatPanel resumeId={view.resume_id} />
            </div>
          )}
          {/* Interview Tab */}
          {activeTab === 4 && (
            <div className="h-full space-y-4 p-4">
              {(() => {
                const resumeId = view.resume_id;
                const jobId = selectedJobId || view.job_id || null;
                return (
                  <div className="space-y-4">
                    <div className="rounded-lg border border-line bg-ink p-3">
                      {!jobId && (
                        <div className="mb-3">
                          <label className="text-[12px] text-ink2 mr-2">Select job for interview:</label>
                          <select
                            value={selectedJobId || ""}
                            onChange={(e) => setSelectedJobId(e.target.value ? Number(e.target.value) : null)}
                            className="rounded-md bg-ink text-white"
                          >
                            <option value="">Choose a job…</option>
                            {availableJobs.map((j) => (
                              <option key={j.id} value={j.id}>{j.title} @{j.company || ""}</option>
                            ))}
                          </select>
                        </div>
                      )}
                      <AIInterviewPanel resumeId={resumeId} jobId={jobId} />
                    </div>
                    <div className="rounded-lg border border-line bg-ink p-3">
                      <ScorecardForm resumeId={resumeId} jobId={jobId} matchId={view.match_id} onSubmitted={() => {}} />
                    </div>
                  </div>
                );
              })()}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

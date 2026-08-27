import { useState, useEffect } from "react";
import { Star, Trash2, Plus, ClipboardCheck, ArrowUpRight } from "lucide-react";
import { api } from "../api/api.js";

const RECOMMENDATIONS = [
  { id: "strong_hire", label: "Strong hire", tone: "signal" },
  { id: "hire", label: "Hire", tone: "signal" },
  { id: "no_hire", label: "No hire", tone: "coral" },
  { id: "strong_no_hire", label: "Strong no hire", tone: "coral" },
];

const toneClasses = {
  signal: {
    active: "border-signal/50 bg-signal/10 text-signal",
    inactive: "border-line text-ink2 hover:border-signal/30 hover:text-white",
  },
  coral: {
    active: "border-coral/50 bg-coral/10 text-coral",
    inactive: "border-line text-ink2 hover:border-coral/30 hover:text-white",
  },
};

function StarRating({ value, onChange }) {
  return (
    <div className="flex items-center gap-0.5">
      {[1, 2, 3, 4, 5].map((n) => (
        <button
          key={n}
          type="button"
          onClick={() => onChange(n)}
          className="p-0.5 text-ink2 transition-colors hover:text-amber"
          aria-label={`Rate ${n}`}
        >
          <Star size={16} className={n <= value ? "fill-amber text-amber" : ""} />
        </button>
      ))}
    </div>
  );
}

export default function ScorecardForm({ resumeId, jobId, matchId = null, onSubmitted }) {
  const [history, setHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [interviewer, setInterviewer] = useState("");
  const [questions, setQuestions] = useState([
    { question: "Tell me about your relevant experience.", rating: 3, notes: "" },
    { question: "Describe a technical challenge you solved.", rating: 3, notes: "" },
  ]);
  const [recommendation, setRecommendation] = useState("hire");
  const [overallNotes, setOverallNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [suggestion, setSuggestion] = useState(null);

  useEffect(() => {
    let mounted = true;
    const load = async () => {
      setHistoryLoading(true);
      try {
        const res = await api.listScorecards(resumeId, jobId);
        if (mounted) setHistory(res || []);
      } catch (e) {
        // ignore
      } finally {
        if (mounted) setHistoryLoading(false);
      }
    };
    if (resumeId) load();
    return () => (mounted = false);
  }, [resumeId, jobId]);

  const addQuestion = () => setQuestions((q) => [...q, { question: "", rating: 3, notes: "" }]);
  const updateQuestion = (i, patch) => setQuestions((q) => q.map((it, idx) => (idx === i ? { ...it, ...patch } : it)));
  const removeQuestion = (i) => setQuestions((q) => q.filter((_, idx) => idx !== i));

  const submit = async () => {
    if (!resumeId || !jobId) return;
    setSubmitting(true);
    setSuggestion(null);
    try {
      const payload = {
        resume_id: resumeId,
        job_id: jobId,
        interviewer_name: interviewer || "",
        question_ratings: questions.map((q) => ({ question: q.question, rating: q.rating, notes: q.notes })),
        overall_recommendation: recommendation,
        overall_notes: overallNotes,
      };
      const res = await api.createScorecard(payload);
      const updated = await api.listScorecards(resumeId, jobId);
      setHistory(updated || []);
      if (onSubmitted) onSubmitted(res);
      setSuggestion(res && res.suggestion ? res.suggestion : null);
      setInterviewer("");
      setQuestions([
        { question: "Tell me about your relevant experience.", rating: 3, notes: "" },
        { question: "Describe a technical challenge you solved.", rating: 3, notes: "" },
      ]);
      setOverallNotes("");
    } catch (e) {
      console.error(e);
    } finally {
      setSubmitting(false);
    }
  };

  const applySuggestion = async () => {
    if (!matchId || !suggestion) return;
    try {
      await api.updateMatch(matchId, { stage: suggestion.suggest_stage });
      const updated = await api.listScorecards(resumeId, jobId);
      setHistory(updated || []);
      setSuggestion(null);
    } catch (e) {
      console.error(e);
    }
  };

  const inputClass =
    "w-full rounded-lg border border-line bg-ink px-3 py-2 text-[13px] text-white placeholder:text-ink2/60 outline-none focus:border-signal transition-colors";

  return (
    <div className="space-y-5 p-4">
      {/* History */}
      <div>
        <div className="mb-2 flex items-center gap-2">
          <ClipboardCheck size={14} className="text-ink2" />
          <h4 className="text-[13px] font-medium text-white">Past scorecards</h4>
        </div>

        {historyLoading ? (
          <div className="rounded-lg border border-line bg-ink px-3 py-3 text-[12px] text-ink2">Loading history…</div>
        ) : history.length === 0 ? (
          <div className="rounded-lg border border-dashed border-line/60 bg-ink/30 px-3 py-4 text-center text-[12px] text-ink2">
            No scorecards submitted yet for this role.
          </div>
        ) : (
          <div className="space-y-2">
            {history.map((h) => (
              <details key={h.id} className="group rounded-lg border border-line bg-ink p-3">
                <summary className="flex cursor-pointer list-none items-center justify-between text-[13px] text-white">
                  <span className="truncate pr-2">
                    {h.interviewer_name || "(anonymous)"}
                    <span className="ml-2 text-[11px] text-ink2">{new Date(h.created_at).toLocaleString()}</span>
                  </span>
                  <span
                    className={`shrink-0 rounded-full border px-2 py-0.5 text-[11px] ${
                      h.overall_recommendation.includes("no_hire")
                        ? "border-coral/30 bg-coral/10 text-coral"
                        : "border-signal/30 bg-signal/10 text-signal"
                    }`}
                  >
                    {h.overall_recommendation.replace(/_/g, " ")}
                  </span>
                </summary>
                <div className="mt-3 space-y-2 border-t border-line/60 pt-3 text-[13px] text-ink2">
                  {h.question_ratings.map((qr, i) => (
                    <div key={i}>
                      <div className="font-medium text-white">{qr.question}</div>
                      <div className="mt-0.5 flex items-center gap-1">
                        {[1, 2, 3, 4, 5].map((n) => (
                          <Star key={n} size={12} className={n <= qr.rating ? "fill-amber text-amber" : "text-line"} />
                        ))}
                      </div>
                      {qr.notes && <div className="mt-0.5 text-[12px] text-ink2">{qr.notes}</div>}
                    </div>
                  ))}
                  {h.overall_notes && (
                    <div className="border-t border-line/60 pt-2 text-[12px]">{h.overall_notes}</div>
                  )}
                </div>
              </details>
            ))}
          </div>
        )}
      </div>

      {/* New scorecard form */}
      <div className="rounded-xl border border-line bg-surface p-4">
        <label className="mb-1.5 block text-[11px] font-medium uppercase tracking-wide text-ink2">
          Interviewer name
        </label>
        <input
          value={interviewer}
          onChange={(e) => setInterviewer(e.target.value)}
          placeholder="Your name"
          className={inputClass}
        />

        <div className="mt-4 space-y-3">
          <label className="block text-[11px] font-medium uppercase tracking-wide text-ink2">Questions</label>
          {questions.map((q, i) => (
            <div key={i} className="rounded-lg border border-line/70 bg-ink p-3">
              <div className="flex items-start justify-between gap-2">
                <textarea
                  value={q.question}
                  onChange={(e) => updateQuestion(i, { question: e.target.value })}
                  placeholder="Interview question"
                  className="flex-1 resize-none bg-transparent text-[13px] text-white placeholder:text-ink2/60 outline-none"
                  rows={2}
                />
                <button
                  onClick={() => removeQuestion(i)}
                  className="shrink-0 rounded-md p-1 text-ink2 transition-colors hover:bg-coral/10 hover:text-coral"
                  aria-label="Remove question"
                >
                  <Trash2 size={14} />
                </button>
              </div>
              <div className="mt-2 flex flex-wrap items-center gap-3">
                <StarRating value={q.rating} onChange={(n) => updateQuestion(i, { rating: n })} />
                <input
                  value={q.notes}
                  onChange={(e) => updateQuestion(i, { notes: e.target.value })}
                  placeholder="Notes (optional)"
                  className="min-w-[140px] flex-1 rounded-md border border-line/60 bg-transparent px-2 py-1 text-[12px] text-white placeholder:text-ink2/60 outline-none focus:border-signal"
                />
              </div>
            </div>
          ))}
          <button
            onClick={addQuestion}
            className="flex items-center gap-1.5 rounded-lg border border-line px-3 py-1.5 text-[12px] text-ink2 transition-colors hover:border-signal/40 hover:text-white"
          >
            <Plus size={13} />
            Add custom question
          </button>
        </div>

        <div className="mt-4">
          <label className="mb-2 block text-[11px] font-medium uppercase tracking-wide text-ink2">
            Overall recommendation
          </label>
          <div className="flex flex-wrap gap-2">
            {RECOMMENDATIONS.map((r) => {
              const isActive = recommendation === r.id;
              const classes = toneClasses[r.tone][isActive ? "active" : "inactive"];
              return (
                <button
                  key={r.id}
                  onClick={() => setRecommendation(r.id)}
                  className={`rounded-full border px-3 py-1.5 text-[12px] font-medium transition-colors ${classes}`}
                >
                  {r.label}
                </button>
              );
            })}
          </div>
        </div>

        <div className="mt-4">
          <label className="mb-1.5 block text-[11px] font-medium uppercase tracking-wide text-ink2">
            Overall notes
          </label>
          <textarea
            value={overallNotes}
            onChange={(e) => setOverallNotes(e.target.value)}
            placeholder="Summary of the interview, key takeaways, concerns…"
            className={`${inputClass} resize-none`}
            rows={4}
          />
        </div>

        <div className="mt-4 flex flex-wrap items-center justify-end gap-3 border-t border-line/60 pt-4">
          {suggestion && (
            <div className="flex items-center gap-2 rounded-lg border border-amber/30 bg-amber/10 px-3 py-1.5 text-[12px] text-amber">
              <span>Move candidate to <strong className="capitalize">{suggestion.suggest_stage}</strong>?</span>
              {matchId && (
                <button
                  onClick={applySuggestion}
                  className="flex items-center gap-1 rounded-md border border-amber/40 px-2 py-0.5 text-[11px] font-medium hover:bg-amber/10"
                >
                  Apply <ArrowUpRight size={12} />
                </button>
              )}
            </div>
          )}
          <button
            onClick={submit}
            disabled={submitting || !resumeId || !jobId}
            className="rounded-lg bg-signal px-4 py-2 text-[13px] font-medium text-ink transition-colors hover:bg-signal/90 disabled:cursor-not-allowed disabled:opacity-40"
          >
            {submitting ? "Submitting…" : "Submit scorecard"}
          </button>
        </div>
      </div>
    </div>
  );
}

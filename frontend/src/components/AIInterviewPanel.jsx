import { useState, useEffect, useRef } from "react";
import { Play, Send, RotateCcw, Sparkles, CheckCircle2, AlertTriangle, XCircle } from "lucide-react";
import { api } from "../api/api.js";

const RECOMMENDATION_STYLES = {
  strong_fit: { label: "Strong fit", classes: "border-signal/30 bg-signal/10 text-signal", icon: CheckCircle2 },
  fit: { label: "Fit", classes: "border-signal/30 bg-signal/10 text-signal", icon: CheckCircle2 },
  weak_fit: { label: "Weak fit", classes: "border-amber/30 bg-amber/10 text-amber", icon: AlertTriangle },
  not_fit: { label: "Not a fit", classes: "border-coral/30 bg-coral/10 text-coral", icon: XCircle },
  // Honest neutral state for when no LLM evaluation ran at all — this is NOT
  // a negative assessment, so it must never render as coral/red, which would
  // unfairly imply the candidate was judged unsuitable.
  not_evaluated: { label: "Not evaluated", classes: "border-line bg-surface-2 text-ink2", icon: AlertTriangle },
};

function RecommendationBadge({ recommendation }) {
  const style = RECOMMENDATION_STYLES[recommendation] || RECOMMENDATION_STYLES.not_evaluated;
  const Icon = style.icon;
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[12px] font-medium ${style.classes}`}>
      <Icon size={13} />
      {style.label}
    </span>
  );
}

function ProgressBar({ current, total }) {
  const pct = total > 0 ? Math.min(100, Math.round((current / total) * 100)) : 0;
  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between text-[11px] text-ink2">
        <span>Question {Math.min(current, total)} of {total}</span>
        <span>{pct}%</span>
      </div>
      <div className="h-1.5 w-full overflow-hidden rounded-full bg-surface-2">
        <div
          className="h-full rounded-full bg-signal transition-all duration-500 ease-out"
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}

function EvaluationNote({ evaluation }) {
  if (!evaluation) return null;
  // Backend may return a plain string or a structured object depending on
  // whether an LLM key is configured — handle both without ever dumping raw JSON.
  const text = typeof evaluation === "string" ? evaluation : evaluation.summary || evaluation.note || null;
  if (!text) return null;
  return (
    <div className="mt-2 flex items-start gap-1.5 rounded-lg border border-line/60 bg-surface-2 px-3 py-2 text-[12px] text-ink2">
      <Sparkles size={12} className="mt-0.5 shrink-0 text-signal" />
      <span>{text}</span>
    </div>
  );
}

export default function AIInterviewPanel({ resumeId, jobId }) {
  const [session, setSession] = useState(null);
  const [question, setQuestion] = useState("");
  const [qIndex, setQIndex] = useState(0);
  const [total, setTotal] = useState(0);
  const [answer, setAnswer] = useState("");
  const [transcript, setTranscript] = useState([]);
  const [overallEvaluation, setOverallEvaluation] = useState(null);
  const [status, setStatus] = useState("idle"); // idle | in_progress | completed
  const [loading, setLoading] = useState(false);
  const scrollRef = useRef(null);

  useEffect(() => {
    setSession(null);
    setQuestion("");
    setQIndex(0);
    setTotal(0);
    setAnswer("");
    setTranscript([]);
    setOverallEvaluation(null);
    setStatus("idle");
  }, [resumeId, jobId]);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [transcript, status]);

  const start = async () => {
    if (!resumeId || !jobId) return;
    setLoading(true);
    setTranscript([]);
    setOverallEvaluation(null);
    try {
      const res = await api.startAIInterview({ resume_id: resumeId, job_id: jobId });
      setSession(res.session_id);
      setQuestion(res.question || "");
      setQIndex(res.question_number || 1);
      setTotal(res.total_questions || 0);
      setStatus("in_progress");
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const submitAnswer = async () => {
    if (!session || !answer.trim()) return;
    setLoading(true);
    const askedQuestion = question;
    const givenAnswer = answer.trim();
    try {
      const res = await api.answerAIInterview(session, { answer: givenAnswer });
      setTranscript((t) => [...t, { question: askedQuestion, answer: givenAnswer, evaluation: res.evaluation || null }]);
      setAnswer("");

      if (res.done) {
        setStatus("completed");
        setQuestion("");
        try {
          const full = await api.getAIInterview(session);
          setOverallEvaluation(full.overall_evaluation || res.overall_evaluation || null);
        } catch {
          setOverallEvaluation(res.overall_evaluation || null);
        }
      } else {
        setQuestion(res.question || "");
        setQIndex(res.question_number || qIndex + 1);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const retake = () => {
    setSession(null);
    setQuestion("");
    setQIndex(0);
    setTotal(0);
    setAnswer("");
    setTranscript([]);
    setOverallEvaluation(null);
    setStatus("idle");
  };

  return (
    <div className="flex h-full flex-col">
      <div className="flex items-center gap-2 border-b border-line px-4 py-3">
        <Play size={14} className="text-signal" />
        <span className="text-[13px] font-medium text-white">AI Screening Interview</span>
      </div>

      <div ref={scrollRef} className="flex-1 space-y-4 overflow-y-auto px-4 py-4">
        {status === "idle" && (
          <div className="rounded-lg border border-dashed border-line px-4 py-8 text-center text-[12px] text-ink2">
            {!jobId
              ? "Select a job above to enable the AI screening interview."
              : "Start an AI-conducted screening interview — it will ask role-focused questions based on this candidate's matched and missing skills."}
          </div>
        )}

        {transcript.map((t, i) => (
          <div key={i} className="animate-fade-up space-y-1.5">
            <div className="text-[11px] font-medium uppercase tracking-wide text-ink2">Q{i + 1}: {t.question}</div>
            <div className="rounded-lg border border-line/60 bg-surface-2 px-3 py-2.5 text-[13px] text-white">
              {t.answer}
            </div>
            <EvaluationNote evaluation={t.evaluation} />
          </div>
        ))}

        {status === "in_progress" && question && (
          <div className="animate-fade-up space-y-3 rounded-xl border border-signal/30 bg-signal/5 p-4">
            <ProgressBar current={qIndex} total={total} />
            <div className="text-[14px] font-medium leading-relaxed text-white">{question}</div>
          </div>
        )}

        {status === "completed" && (
          <div className="animate-fade-up space-y-4 rounded-xl border border-line bg-ink p-4">
            <div className="flex items-center justify-between">
              <h4 className="text-[12px] font-medium uppercase tracking-wide text-white">Interview complete</h4>
              {overallEvaluation?.recommendation && (
                <RecommendationBadge recommendation={overallEvaluation.recommendation} />
              )}
            </div>

            {overallEvaluation?.summary ? (
              <p className="text-[13px] leading-relaxed text-ink2">{overallEvaluation.summary}</p>
            ) : (
              <p className="text-[13px] leading-relaxed text-ink2">
                Interview completed — no automated evaluation is available for this session. Review the transcript above manually.
              </p>
            )}

            {overallEvaluation?.strengths?.length > 0 && (
              <div>
                <div className="mb-1.5 flex items-center gap-1.5 text-[11px] font-medium text-signal">
                  <CheckCircle2 size={13} /> Strengths
                </div>
                <ul className="space-y-1">
                  {overallEvaluation.strengths.map((s, i) => (
                    <li key={i} className="text-[12px] text-ink2">· {s}</li>
                  ))}
                </ul>
              </div>
            )}

            {overallEvaluation?.concerns?.length > 0 && (
              <div>
                <div className="mb-1.5 flex items-center gap-1.5 text-[11px] font-medium text-amber">
                  <AlertTriangle size={13} /> Concerns
                </div>
                <ul className="space-y-1">
                  {overallEvaluation.concerns.map((c, i) => (
                    <li key={i} className="text-[12px] text-ink2">· {c}</li>
                  ))}
                </ul>
              </div>
            )}

            <button
              onClick={retake}
              className="flex items-center gap-1.5 rounded-lg border border-line px-3 py-1.5 text-[12px] text-ink2 transition-colors hover:border-signal/40 hover:text-white"
            >
              <RotateCcw size={13} />
              Retake interview
            </button>
          </div>
        )}
      </div>

      <div className="flex items-center gap-2 border-t border-line p-3">
        {status === "idle" && (
          <button
            onClick={start}
            disabled={!jobId || loading}
            className="flex items-center gap-2 rounded-lg bg-signal px-3.5 py-2 text-[13px] font-medium text-ink transition-colors hover:bg-signal/90 disabled:cursor-not-allowed disabled:opacity-40"
          >
            <Play size={14} />
            {loading ? "Starting…" : "Start screening"}
          </button>
        )}

        {status === "in_progress" && (
          <>
            <input
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && !loading && submitAnswer()}
              placeholder="Type the candidate's answer…"
              disabled={loading}
              className="flex-1 rounded-lg border border-line bg-ink px-3 py-2 text-[13px] text-white outline-none focus:border-signal disabled:opacity-60"
            />
            <button
              onClick={submitAnswer}
              disabled={loading || !answer.trim()}
              className="flex h-9 w-9 items-center justify-center rounded-lg bg-signal text-ink transition-colors hover:bg-signal/90 disabled:cursor-not-allowed disabled:opacity-40"
            >
              <Send size={16} />
            </button>
          </>
        )}
      </div>
    </div>
  );
}

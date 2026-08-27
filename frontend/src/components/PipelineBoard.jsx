import { useMemo, useState } from "react";
import { api } from "../api/api.js";
import MatchMeter from "./MatchMeter.jsx";

const STAGES = [
  { id: "new", label: "New" },
  { id: "screened", label: "Screened" },
  { id: "shortlisted", label: "Shortlisted" },
  { id: "interviewing", label: "Interviewing" },
  { id: "rejected", label: "Rejected" },
  { id: "hired", label: "Hired" },
];

const stageClasses = {
  new: "border-surface-2 bg-surface text-ink2",
  screened: "border-amber/30 bg-amber/10 text-amber",
  shortlisted: "border-signal/30 bg-signal/10 text-signal",
  interviewing: "border-amber/30 bg-amber/10 text-amber",
  rejected: "border-coral/30 bg-coral/10 text-coral",
  hired: "border-signal/30 bg-signal/10 text-signal",
};

const normalizeStage = (stage) => stage || "new";

const stageOptions = STAGES.map((stage) => (
  <option key={stage.id} value={stage.id}>
    {stage.label}
  </option>
));

export default function PipelineBoard({ results, onUpdateStage }) {
  const [draggingId, setDraggingId] = useState(null);

  const grouped = useMemo(() => {
    const groups = STAGES.reduce((acc, stage) => {
      acc[stage.id] = [];
      return acc;
    }, {});

    results.forEach((result) => {
      const stage = normalizeStage(result.stage);
      if (!groups[stage]) {
        groups.new.push(result);
      } else {
        groups[stage].push(result);
      }
    });

    return groups;
  }, [results]);

  const handleDragStart = (event, matchId) => {
    event.dataTransfer.effectAllowed = "move";
    event.dataTransfer.setData("text/plain", String(matchId));
    setDraggingId(matchId);
  };

  const handleDrop = async (event, targetStage) => {
    event.preventDefault();
    const matchId = event.dataTransfer.getData("text/plain");
    if (!matchId) return;
    setDraggingId(null);
    if (typeof onUpdateStage === "function") {
      onUpdateStage(Number(matchId), targetStage);
    }
  };

  const handleStageSelect = (matchId, newStage) => {
    if (typeof onUpdateStage === "function") {
      onUpdateStage(matchId, newStage);
    }
  };

  return (
    <div className="space-y-4">
      <div className="grid gap-4 xl:grid-cols-3">
        {STAGES.map((stage) => {
          const items = grouped[stage.id] || [];
          return (
            <div
              key={stage.id}
              className="rounded-xl border border-line bg-surface p-4"
              onDragOver={(event) => event.preventDefault()}
              onDrop={(event) => handleDrop(event, stage.id)}
            >
              <div className="mb-4 flex items-center justify-between gap-3">
                <div>
                  <h3 className="text-sm font-semibold text-white">{stage.label}</h3>
                  <p className="text-[11px] text-ink2">{items.length} candidate{items.length === 1 ? "" : "s"}</p>
                </div>
                <span
                  className={`rounded-full border px-2 py-1 text-[11px] font-semibold ${stageClasses[stage.id]}`}
                >
                  {items.length}
                </span>
              </div>

              {items.length === 0 ? (
                <div className="rounded-xl border border-dashed border-line/50 bg-ink/20 px-4 py-8 text-center text-[12px] text-ink2">
                  No candidates here yet
                </div>
              ) : (
                <div className="space-y-3">
                  {items.map((result) => (
                    <div
                      key={result.match_id}
                      draggable
                      onDragStart={(event) => handleDragStart(event, result.match_id)}
                      className={`overflow-hidden rounded-2xl border border-line/70 bg-ink px-4 py-4 shadow-sm transition duration-150 ${
                        draggingId === result.match_id ? "opacity-60 ring-2 ring-signal/30" : ""
                      }`}
                    >
                      <div className="mb-3 flex items-start justify-between gap-2">
                        <div className="min-w-0 flex-1">
                          <p className="truncate text-sm font-medium text-white" title={result.candidate_name || result.filename}>
                            {result.candidate_name || result.filename}
                          </p>
                          <p className="truncate text-[11px] text-ink2" title={result.filename}>{result.filename}</p>
                        </div>
                        {result.predicted_category ? (
                          <span
                            className="shrink-0 whitespace-nowrap rounded-full border border-violet/30 bg-violet/10 px-2 py-0.5 text-[11px] text-violet max-w-[45%] truncate"
                            title={result.predicted_category}
                          >
                            {result.predicted_category}
                          </span>
                        ) : (
                          <span className="shrink-0 whitespace-nowrap rounded-full border border-surface-2 bg-surface px-2 py-0.5 text-[11px] text-ink2">
                            Unknown
                          </span>
                        )}
                      </div>

                      <div className="mb-3">
                        <MatchMeter score={result.overall_score} size="sm" />
                      </div>

                      <div className="flex flex-col gap-2">
                        <label className="text-[11px] font-medium uppercase tracking-wide text-ink2">Stage</label>
                        <select
                          value={normalizeStage(result.stage)}
                          onChange={(event) => handleStageSelect(result.match_id, event.target.value)}
                          className="rounded-lg border border-line bg-ink px-3 py-2 text-[12px] text-white outline-none"
                        >
                          {stageOptions}
                        </select>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

const SEGMENTS = 20;

function bandColor(score) {
  if (score >= 75) return { fill: "bg-signal", text: "text-signal" };
  if (score >= 50) return { fill: "bg-amber", text: "text-amber" };
  return { fill: "bg-coral", text: "text-coral" };
}

/**
 * The product's signature visual: a segmented signal meter (like an audio
 * equalizer / RF signal strength indicator) rather than a generic progress
 * bar or donut chart — it reads instantly as "how strong is this signal"
 * which is exactly the mental model recruiters need when scanning a list.
 */
export default function MatchMeter({ score, size = "md" }) {
  // Defensive: don't trust every caller to pass a valid number. This used to
  // crash the whole detail drawer (score.toFixed on undefined) whenever a
  // candidate was opened before their match data had fully loaded — now it
  // just renders an empty/neutral meter instead of throwing.
  const safeScore = Number.isFinite(score) ? Math.max(0, Math.min(100, score)) : 0;
  const filled = Math.round((safeScore / 100) * SEGMENTS);
  const { fill, text } = bandColor(safeScore);
  const height = size === "sm" ? "h-3" : "h-4";

  return (
    <div className="flex items-center gap-3">
      <div className="flex gap-[2px]">
        {Array.from({ length: SEGMENTS }).map((_, i) => (
          <div
            key={i}
            className={`w-[3px] ${height} rounded-sm transition-colors duration-300 ${
              i < filled ? fill : "bg-surface-3"
            }`}
            style={{ transitionDelay: `${i * 12}ms` }}
          />
        ))}
      </div>
      <span className={`font-mono text-sm font-medium ${text}`}>{safeScore.toFixed(0)}</span>
    </div>
  );
}

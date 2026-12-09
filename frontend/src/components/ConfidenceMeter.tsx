import { Info } from "lucide-react";

export function ConfidenceMeter({
  confidenceLevel,
  evidenceScore,
  detectorScore,
  detectorLabel,
}: {
  confidenceLevel: string;
  evidenceScore?: number | null;
  detectorScore?: number | null;
  detectorLabel?: string | null;
}) {
  const hasEvidenceScore = typeof evidenceScore === "number";
  const hasDetectorScore = typeof detectorScore === "number";
  const pct = hasEvidenceScore
    ? Math.max(0, Math.min(100, evidenceScore!))
    : confidenceLevel === "High"
      ? 85
      : confidenceLevel === "Moderate"
        ? 60
        : confidenceLevel === "Low"
          ? 32
          : 12;

  const barColor =
    confidenceLevel === "High"
      ? "from-emerald-500 to-teal-400"
      : confidenceLevel === "Moderate"
        ? "from-cyan-500 to-blue-400"
        : confidenceLevel === "Low"
          ? "from-amber-500 to-orange-400"
          : "from-slate-600 to-slate-500";

  return (
    <div className="rounded-xl border border-slate-800 bg-navy-950/75 p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="text-[11px] font-mono uppercase tracking-wider text-slate-400">
            Overall Evidence Confidence
          </p>
          <p className="text-sm font-semibold text-white">
            {confidenceLevel}
            {hasEvidenceScore ? ` (${evidenceScore}/100)` : " — Qualitative"}
          </p>
        </div>
        {hasDetectorScore && (
          <div className="text-right">
            <p className="text-[11px] font-mono uppercase tracking-wider text-slate-400">
              Underlying Detector Score
            </p>
            <p className="text-sm font-mono font-semibold text-cyan-300">
              {Math.round(detectorScore! * 100)}%
              {detectorLabel ? ` (${detectorLabel.replace("_", " ")})` : ""}
            </p>
          </div>
        )}
      </div>

      <div className="h-2 w-full rounded-full bg-slate-800 overflow-hidden">
        <div className={`h-full bg-gradient-to-r ${barColor}`} style={{ width: `${pct}%` }} />
      </div>

      <p className="flex items-start gap-1.5 text-[11px] text-slate-400">
        <Info className="h-3.5 w-3.5 text-cyan-400 shrink-0 mt-0.5" />
        <span>
          Evidence confidence reflects corroborated metadata, OSINT sources, and visual clues—kept strictly separate from standalone AI detector probabilities.
        </span>
      </p>
    </div>
  );
}

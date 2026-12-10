import { Info } from "lucide-react";

export function ConfidenceMeter({
  confidenceLevel,
  evidenceScore,
}: {
  confidenceLevel: string;
  evidenceScore?: number | null;
  detectorScore?: number | null;
  detectorLabel?: string | null;
}) {
  const hasEvidenceScore = typeof evidenceScore === "number";
  const pct = hasEvidenceScore
    ? Math.max(0, Math.min(100, evidenceScore!))
    : confidenceLevel === "High"
      ? 85
      : confidenceLevel === "Moderate"
        ? 62
        : confidenceLevel === "Low"
          ? 34
          : 15;

  const barColor =
    confidenceLevel === "High"
      ? "from-emerald-500 to-teal-500"
      : confidenceLevel === "Moderate"
        ? "from-violet-600 to-teal-500"
        : confidenceLevel === "Low"
          ? "from-amber-400 to-orange-400"
          : "from-slate-400 to-slate-300";

  return (
    <div className="rounded-2xl border border-violet-100 bg-gradient-to-br from-violet-50/70 via-white to-teal-50/50 p-4 space-y-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-violet-700">
            How Confident Is GeoTraceAI?
          </p>
          <p className="text-base font-display font-bold text-[#1E1B4B]">
            {confidenceLevel}
            {hasEvidenceScore ? ` — ${Math.round(evidenceScore!)} out of 100` : " — Qualitative Assessment"}
          </p>
        </div>
        <span className="rounded-full bg-white border border-violet-200 px-3 py-1 text-xs font-semibold text-violet-800 shadow-sm">
          {Math.round(pct)}% Strength
        </span>
      </div>

      <div className="h-2.5 w-full rounded-full bg-violet-100 overflow-hidden">
        <div
          className={`h-full rounded-full bg-gradient-to-r ${barColor} transition-all duration-700`}
          style={{ width: `${pct}%` }}
        />
      </div>

      <p className="flex items-start gap-1.5 text-xs text-slate-600">
        <Info className="h-3.5 w-3.5 text-teal-600 shrink-0 mt-0.5" />
        <span>
          Confidence reflects how many independent checks (file tags, location clues, caption consistency, and forensic signals) backed up this result.
        </span>
      </p>
    </div>
  );
}

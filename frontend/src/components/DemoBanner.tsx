import { AlertTriangle } from "lucide-react";

export function DemoBanner({ compact = false }: { compact?: boolean }) {
  return (
    <div
      className={`flex items-start gap-3 rounded-xl border border-amber-500/40 bg-amber-500/10 text-amber-200 ${
        compact ? "px-3 py-2 text-xs" : "p-4 text-sm"
      }`}
    >
      <AlertTriangle className="h-5 w-5 shrink-0 text-amber-400 mt-0.5" />
      <div>
        <span className="font-mono font-semibold uppercase tracking-wider text-amber-300">
          DEMO DATA ACTIVE:
        </span>{" "}
        One or more external AI/OSINT APIs were not configured, so simulated demonstration adapters were used.
        Local EXIF and image header checks remain real, but simulated findings must never be treated as real investigative evidence.
      </div>
    </div>
  );
}

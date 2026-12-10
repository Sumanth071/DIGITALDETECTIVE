import { Info } from "lucide-react";

export function DemoBanner({ compact = false }: { compact?: boolean }) {
  return (
    <div
      className={`flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50/90 text-amber-900 ${
        compact ? "px-3.5 py-2.5 text-xs" : "p-4 text-sm"
      }`}
    >
      <Info className="h-5 w-5 shrink-0 text-amber-600 mt-0.5" />
      <div>
        <span className="font-semibold text-amber-900">Note on External Search Demo Mode:</span>{" "}
        Some online reverse-search keys were not configured, so a demonstration lookup was used for that step.
        All file, metadata, pixel, and consistency checks shown here ran genuinely on your uploaded content.
      </div>
    </div>
  );
}

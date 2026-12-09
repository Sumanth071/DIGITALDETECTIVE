import { Check, Loader2, Circle, AlertCircle } from "lucide-react";

export interface PipelineStepDef {
  key: string;
  label: string;
}

export const IMAGE_PIPELINE_STEPS: PipelineStepDef[] = [
  { key: "upload", label: "Image Upload" },
  { key: "metadata", label: "Metadata Analysis" },
  { key: "reverse_search", label: "Reverse Search" },
  { key: "geolocation", label: "Geolocation" },
  { key: "ai_detection", label: "AI Detection" },
  { key: "synthesis", label: "Evidence Synthesis" },
  { key: "report", label: "Final Report" },
];

export const TEXT_PIPELINE_STEPS: PipelineStepDef[] = [
  { key: "intake", label: "Text Intake" },
  { key: "ai_detection", label: "AI Text Detection" },
  { key: "claim_extraction", label: "Claim Extraction" },
  { key: "source_discovery", label: "Source Discovery" },
  { key: "contextual_analysis", label: "Context Analysis" },
  { key: "synthesis", label: "Evidence Synthesis" },
  { key: "report", label: "Final Report" },
];

export function PipelineStepper({
  contentType,
  stagesStatus,
  overallStatus,
}: {
  contentType: "image" | "text";
  stagesStatus: Record<string, string>;
  overallStatus: string;
}) {
  const steps = contentType === "image" ? IMAGE_PIPELINE_STEPS : TEXT_PIPELINE_STEPS;

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-7 gap-3">
      {steps.map((step, idx) => {
        const state = stagesStatus?.[step.key] || "pending";
        const isDone = state === "completed" || overallStatus === "completed";
        const isRunning = state === "in_progress" && overallStatus === "processing";
        const isFailed = overallStatus === "failed" && state === "in_progress";

        return (
          <div
            key={step.key}
            className={`relative flex flex-col justify-between rounded-xl border p-3.5 transition-all ${
              isFailed
                ? "border-rose-500/50 bg-rose-950/30"
                : isDone
                  ? "border-emerald-500/40 bg-emerald-950/20"
                  : isRunning
                    ? "border-cyan-400/60 bg-cyan-950/30 shadow-lg shadow-cyan-500/10"
                    : "border-slate-800 bg-navy-900/50 opacity-70"
            }`}
          >
            <div className="flex items-center justify-between mb-2">
              <span className="text-[11px] font-mono text-slate-400">0{idx + 1}</span>
              {isFailed ? (
                <AlertCircle className="h-4 w-4 text-rose-400" />
              ) : isDone ? (
                <span className="flex h-5 w-5 items-center justify-center rounded-full bg-emerald-500/20 text-emerald-400">
                  <Check className="h-3.5 w-3.5" />
                </span>
              ) : isRunning ? (
                <Loader2 className="h-4 w-4 animate-spin text-cyan-400" />
              ) : (
                <Circle className="h-4 w-4 text-slate-600" />
              )}
            </div>
            <p className="text-xs font-semibold text-slate-100 leading-snug">{step.label}</p>
            <p className="mt-1 text-[11px] capitalize text-slate-400">
              {isFailed ? "Failed" : isDone ? "Completed" : isRunning ? "Running..." : "Queued"}
            </p>
          </div>
        );
      })}
    </div>
  );
}

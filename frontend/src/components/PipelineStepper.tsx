import { Check, Loader2, Circle, AlertCircle } from "lucide-react";
import type { ContentType } from "@/types";

export interface PipelineStepDef {
  key: string;
  label: string;
}

export const IMAGE_PIPELINE_STEPS: PipelineStepDef[] = [
  { key: "upload", label: "Upload Check" },
  { key: "metadata", label: "File Details" },
  { key: "reverse_search", label: "Web Search" },
  { key: "geolocation", label: "Location Check" },
  { key: "ai_detection", label: "Deepfake Scan" },
  { key: "synthesis", label: "Combine Clues" },
  { key: "report", label: "Final Summary" },
];

export const VIDEO_PIPELINE_STEPS: PipelineStepDef[] = [
  { key: "upload", label: "Video Upload" },
  { key: "container_forensics", label: "Container Scan" },
  { key: "geolocation", label: "Location Check" },
  { key: "deepfake_analysis", label: "Deepfake Scan" },
  { key: "context_check", label: "Caption Check" },
  { key: "synthesis", label: "Combine Clues" },
  { key: "report", label: "Final Summary" },
];

export const AUDIO_PIPELINE_STEPS: PipelineStepDef[] = [
  { key: "upload", label: "Audio Upload" },
  { key: "signal_forensics", label: "Sound Forensics" },
  { key: "transcription", label: "Speech Review" },
  { key: "voice_ai_detection", label: "AI Voice Check" },
  { key: "context_check", label: "Context Check" },
  { key: "synthesis", label: "Combine Clues" },
  { key: "report", label: "Final Summary" },
];

export const TEXT_PIPELINE_STEPS: PipelineStepDef[] = [
  { key: "intake", label: "Text Intake" },
  { key: "ai_detection", label: "Writing Style" },
  { key: "claim_extraction", label: "Extract Claims" },
  { key: "source_discovery", label: "Find Sources" },
  { key: "contextual_analysis", label: "Context Check" },
  { key: "synthesis", label: "Combine Clues" },
  { key: "report", label: "Final Summary" },
];

export function PipelineStepper({
  contentType,
  stagesStatus,
  overallStatus,
}: {
  contentType: ContentType;
  stagesStatus: Record<string, string>;
  overallStatus: string;
}) {
  const steps =
    contentType === "image"
      ? IMAGE_PIPELINE_STEPS
      : contentType === "video"
        ? VIDEO_PIPELINE_STEPS
        : contentType === "audio"
          ? AUDIO_PIPELINE_STEPS
          : TEXT_PIPELINE_STEPS;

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
            className={`relative flex flex-col justify-between rounded-2xl border p-3.5 transition-all ${
              isFailed
                ? "border-rose-200 bg-rose-50"
                : isDone
                  ? "border-teal-200 bg-teal-50/70"
                  : isRunning
                    ? "border-violet-300 bg-violet-50 shadow-sm"
                    : "border-slate-200 bg-white/70 opacity-75"
            }`}
          >
            <div className="flex items-center justify-between mb-2">
              <span className="text-[11px] font-mono font-semibold text-violet-500">0{idx + 1}</span>
              {isFailed ? (
                <AlertCircle className="h-4 w-4 text-rose-500" />
              ) : isDone ? (
                <span className="flex h-5 w-5 items-center justify-center rounded-full bg-teal-100 text-teal-700">
                  <Check className="h-3.5 w-3.5" />
                </span>
              ) : isRunning ? (
                <Loader2 className="h-4 w-4 animate-spin text-violet-600" />
              ) : (
                <Circle className="h-4 w-4 text-slate-300" />
              )}
            </div>
            <p className="text-xs font-semibold text-[#1E1B4B] leading-snug">{step.label}</p>
            <p className="mt-1 text-[11px] font-medium text-slate-500">
              {isFailed ? "Failed" : isDone ? "Completed" : isRunning ? "Checking..." : "Waiting"}
            </p>
          </div>
        );
      })}
    </div>
  );
}

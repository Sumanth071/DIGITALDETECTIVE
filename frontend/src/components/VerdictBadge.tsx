import { AlertTriangle, CheckCircle2, HelpCircle, ShieldAlert, Sparkles } from "lucide-react";
import { getVerdictStyle } from "@/lib/utils";

export function VerdictBadge({
  verdict,
  size = "sm",
}: {
  verdict?: string | null;
  size?: "sm" | "lg";
}) {
  const label = verdict || "Inconclusive";
  const style = getVerdictStyle(label);

  const Icon =
    label === "Likely Authentic"
      ? CheckCircle2
      : label === "Likely AI-Generated"
        ? Sparkles
        : label === "Potentially Manipulated"
          ? ShieldAlert
          : label === "Contextually Misleading"
            ? AlertTriangle
            : HelpCircle;

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border font-medium ${style.bg} ${style.text} ${style.border} ${
        size === "lg" ? "px-3.5 py-1.5 text-sm" : "px-2.5 py-0.5 text-xs"
      }`}
    >
      <Icon className={size === "lg" ? "h-4 w-4" : "h-3.5 w-3.5"} />
      {label}
    </span>
  );
}

import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function formatDate(iso: string): string {
  try {
    return new Date(iso).toLocaleString(undefined, {
      year: "numeric",
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return iso;
  }
}

export function getVerdictStyle(verdict?: string | null): {
  bg: string;
  text: string;
  border: string;
  dot: string;
} {
  switch (verdict) {
    case "Likely Authentic":
      return {
        bg: "bg-emerald-500/15",
        text: "text-emerald-300",
        border: "border-emerald-500/40",
        dot: "bg-emerald-400",
      };
    case "Potentially Manipulated":
      return {
        bg: "bg-amber-500/15",
        text: "text-amber-300",
        border: "border-amber-500/40",
        dot: "bg-amber-400",
      };
    case "Likely AI-Generated":
      return {
        bg: "bg-rose-500/15",
        text: "text-rose-300",
        border: "border-rose-500/40",
        dot: "bg-rose-400",
      };
    case "Contextually Misleading":
      return {
        bg: "bg-orange-500/15",
        text: "text-orange-300",
        border: "border-orange-500/40",
        dot: "bg-orange-400",
      };
    default:
      return {
        bg: "bg-slate-500/15",
        text: "text-slate-300",
        border: "border-slate-500/40",
        dot: "bg-slate-400",
      };
  }
}

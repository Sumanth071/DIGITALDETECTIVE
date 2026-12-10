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
  plainLabel: string;
} {
  switch (verdict) {
    case "Likely Authentic":
      return {
        bg: "bg-emerald-50",
        text: "text-emerald-800",
        border: "border-emerald-200",
        dot: "bg-emerald-500",
        plainLabel: "Looks Genuine",
      };
    case "Potentially Manipulated":
      return {
        bg: "bg-amber-50",
        text: "text-amber-800",
        border: "border-amber-200",
        dot: "bg-amber-500",
        plainLabel: "Signs of Editing",
      };
    case "Likely AI-Generated":
      return {
        bg: "bg-rose-50",
        text: "text-rose-800",
        border: "border-rose-200",
        dot: "bg-rose-500",
        plainLabel: "Likely AI-Created",
      };
    case "Contextually Misleading":
      return {
        bg: "bg-orange-50",
        text: "text-orange-800",
        border: "border-orange-200",
        dot: "bg-orange-500",
        plainLabel: "Misleading Context",
      };
    default:
      return {
        bg: "bg-violet-50",
        text: "text-violet-800",
        border: "border-violet-200",
        dot: "bg-violet-400",
        plainLabel: "Needs More Evidence",
      };
  }
}

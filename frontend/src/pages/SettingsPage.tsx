import { useEffect, useState } from "react";
import { Lock, Server, Shield } from "lucide-react";
import { DashboardLayout } from "@/components/layout/DashboardLayout";
import { Badge, Card, CardContent, CardHeader, CardTitle, Skeleton } from "@/components/ui/primitives";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";
import { api } from "@/lib/api";

export function SettingsPage() {
  const { user, setUser } = useAuth();
  const { toast } = useToast();
  const [health, setHealth] = useState<{
    status: string;
    demo_mode_enabled: boolean;
    max_upload_size_mb?: number;
    max_media_upload_size_mb?: number;
    data_retention_days?: number;
    integrations: Record<string, { configured: boolean; label: string; mode: string }>;
  } | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .getHealth()
      .then(setHealth)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const toggleDemoPreference = async () => {
    if (!user) return;
    try {
      const updated = await api.updateMe({ preferred_demo_mode: !user.preferred_demo_mode });
      setUser(updated);
      toast({
        type: "info",
        title: "Preference Saved",
        description: updated.preferred_demo_mode
          ? "Fallback adapter enabled when optional paid search keys are absent."
          : "Strict mode enabled (unconfigured external APIs report unavailable).",
      });
    } catch (err: any) {
      toast({ type: "error", title: "Failed to save", description: err.message });
    }
  };

  return (
    <DashboardLayout
      title="System & Verification Modules"
      subtitle="Inspect local forensic engines and external OSINT/AI service connections"
    >
      <div className="max-w-4xl space-y-6">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Shield className="h-4 w-4 text-violet-600" />
              External Search Mode Preference
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-violet-100 bg-violet-50/50 p-4">
              <div className="max-w-xl">
                <p className="text-sm font-bold text-[#1E1B4B]">
                  Fallback Mode for Unconfigured Paid Search APIs
                </p>
                <p className="text-xs text-slate-600 mt-1 leading-relaxed">
                  Local pixel, metadata, audio, video, stylometry, and public OSINT checks always run live.
                  This toggle controls whether unconfigured paid web search keys show demonstration alerts or strictly report unavailable.
                </p>
              </div>
              <button
                onClick={toggleDemoPreference}
                className={`rounded-full px-4 py-1.5 text-xs font-semibold border transition-colors ${
                  user?.preferred_demo_mode
                    ? "bg-violet-100 text-violet-900 border-violet-300"
                    : "bg-teal-100 text-teal-900 border-teal-300"
                }`}
              >
                {user?.preferred_demo_mode ? "Fallback: ON" : "Strict Mode: ON"}
              </button>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Server className="h-4 w-4 text-teal-600" />
              AI &amp; OSINT Engine Status
            </CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="space-y-2">
                <Skeleton className="h-10 w-full" />
                <Skeleton className="h-10 w-full" />
              </div>
            ) : (
              <div className="divide-y divide-violet-100">
                {health &&
                  Object.entries(health.integrations).map(([key, item]) => (
                    <div key={key} className="py-3 flex items-center justify-between gap-4 text-sm">
                      <div>
                        <p className="font-semibold text-[#1E1B4B]">{item.label}</p>
                        <p className="text-xs text-slate-500">
                          {item.configured
                            ? "Active and ready on the backend server."
                            : "Optional cloud key not set; using GeoTraceAI built-in local/public engine."}
                        </p>
                      </div>
                      <Badge variant={item.mode === "live" ? "success" : "purple"}>
                        {item.mode.replace("_", " ").toUpperCase()}
                      </Badge>
                    </div>
                  ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="p-4 bg-teal-50/40 border-teal-200/70">
          <div className="flex items-start gap-3 text-xs text-teal-950">
            <Lock className="h-4 w-4 text-teal-600 shrink-0 mt-0.5" />
            <div className="space-y-1">
              <p>
                All optional API keys remain strictly on the backend server (`.env`) and are never exposed in the browser.
              </p>
              {health && (
                <p className="font-mono text-[11px] text-teal-800">
                  Image Limit: {health.max_upload_size_mb ?? 15} MB • Video/Audio Limit:{" "}
                  {health.max_media_upload_size_mb ?? 50} MB • Retention: {health.data_retention_days ?? 30} days
                </p>
              )}
            </div>
          </div>
        </Card>
      </div>
    </DashboardLayout>
  );
}

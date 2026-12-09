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
          ? "Simulated DEMO DATA fallback enabled when API keys are missing."
          : "Strict real-only mode enabled (unconfigured modules report unavailable).",
      });
    } catch (err: any) {
      toast({ type: "error", title: "Failed to save", description: err.message });
    }
  };

  return (
    <DashboardLayout
      title="Platform Settings & Integrations"
      subtitle="Control verification fallback behavior and inspect backend OSINT/AI service readiness"
    >
      <div className="max-w-4xl space-y-6">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Shield className="h-4 w-4 text-cyan-400" />
              Verification Mode Preference
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-800 bg-navy-900/60 p-4">
              <div className="max-w-xl">
                <p className="text-sm font-semibold text-white">
                  Simulated Demo Fallback for Unconfigured APIs
                </p>
                <p className="text-xs text-slate-400 mt-1">
                  When enabled, modules without configured external API keys return clearly badged{" "}
                  <span className="text-amber-300 font-mono">DEMO DATA</span> adapters for demonstration.
                  When disabled, unconfigured modules strictly report Unavailable.
                </p>
              </div>
              <button
                onClick={toggleDemoPreference}
                className={`rounded-full px-4 py-1.5 text-xs font-semibold border transition-colors ${
                  user?.preferred_demo_mode
                    ? "bg-amber-500/20 text-amber-300 border-amber-500/40"
                    : "bg-emerald-500/20 text-emerald-300 border-emerald-500/40"
                }`}
              >
                {user?.preferred_demo_mode ? "Demo Fallback: ON" : "Strict Real-Only: ON"}
              </button>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Server className="h-4 w-4 text-cyan-400" />
              Backend AI &amp; OSINT Integration Status
            </CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="space-y-2">
                <Skeleton className="h-10 w-full" />
                <Skeleton className="h-10 w-full" />
              </div>
            ) : (
              <div className="divide-y divide-slate-800/80">
                {health &&
                  Object.entries(health.integrations).map(([key, item]) => (
                    <div key={key} className="py-3 flex items-center justify-between gap-4 text-sm">
                      <div>
                        <p className="font-medium text-slate-100">{item.label}</p>
                        <p className="text-xs text-slate-400">
                          {item.configured
                            ? "API credentials loaded on backend server."
                            : "No API key detected in backend .env configuration."}
                        </p>
                      </div>
                      <Badge
                        variant={
                          item.mode === "live" ? "success" : item.mode === "demo" ? "demo" : "default"
                        }
                      >
                        {item.mode.toUpperCase()}
                      </Badge>
                    </div>
                  ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="p-4 border-slate-800">
          <div className="flex items-start gap-3 text-xs text-slate-400">
            <Lock className="h-4 w-4 text-cyan-400 shrink-0 mt-0.5" />
            <div className="space-y-1">
              <p>
                All AI and OSINT API keys are stored exclusively in backend environment variables (`.env`)
                and are never transmitted to or exposed within the browser frontend.
              </p>
              {health && (
                <p className="font-mono text-[11px] text-slate-300">
                  Max Upload Size: {health.max_upload_size_mb ?? 15} MB • Retention Window:{" "}
                  {health.data_retention_days ?? 30} days
                </p>
              )}
            </div>
          </div>
        </Card>
      </div>
    </DashboardLayout>
  );
}

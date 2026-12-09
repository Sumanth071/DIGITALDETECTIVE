import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowUpRight,
  FileText,
  Image as ImageIcon,
  Plus,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { DashboardLayout } from "@/components/layout/DashboardLayout";
import { VerdictBadge } from "@/components/VerdictBadge";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Skeleton } from "@/components/ui/primitives";
import { api } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import type { DashboardStats } from "@/types";

const VERDICT_COLORS: Record<string, string> = {
  "Likely Authentic": "#10B981",
  "Potentially Manipulated": "#F59E0B",
  "Likely AI-Generated": "#F43F5E",
  "Contextually Misleading": "#FB923C",
  Inconclusive: "#64748B",
};

export function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getDashboardStats()
      .then(setStats)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  const verdictChartData = stats
    ? Object.entries(stats.verdict_breakdown).map(([name, count]) => ({
        name: name.replace("Contextually ", "Ctx. ").replace("Potentially ", "Pot. "),
        fullName: name,
        count,
      }))
    : [];

  return (
    <DashboardLayout
      title="Investigation Command Center"
      subtitle="Multimodal media authenticity telemetry, activity metrics, and quick investigation launch"
      actions={
        <>
          <Link to="/investigate/image">
            <Button size="sm">
              <ImageIcon className="h-4 w-4" />
              New Image Check
            </Button>
          </Link>
          <Link to="/investigate/text">
            <Button size="sm" variant="outline">
              <FileText className="h-4 w-4" />
              New Text Check
            </Button>
          </Link>
        </>
      }
    >
      {error && (
        <div className="mb-6 rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300">
          {error}
        </div>
      )}

      {/* KPI Metric Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        {loading ? (
          Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-28 w-full" />)
        ) : (
          <>
            <Card className="p-5 border-cyan-500/20 bg-gradient-to-br from-navy-900/90 to-navy-950/90">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-400">Total Investigations</span>
                <div className="rounded-lg bg-cyan-500/15 p-1.5 text-cyan-400">
                  <Activity className="h-4 w-4" />
                </div>
              </div>
              <p className="mt-2 text-3xl font-bold text-white font-mono">
                {stats?.total_investigations ?? 0}
              </p>
              <p className="mt-1 text-xs text-slate-400">All image &amp; text cases</p>
            </Card>

            <Card className="p-5 border-blue-500/20 bg-gradient-to-br from-navy-900/90 to-navy-950/90">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-400">Images Analyzed</span>
                <div className="rounded-lg bg-blue-500/15 p-1.5 text-blue-400">
                  <ImageIcon className="h-4 w-4" />
                </div>
              </div>
              <p className="mt-2 text-3xl font-bold text-white font-mono">
                {stats?.images_analyzed ?? 0}
              </p>
              <p className="mt-1 text-xs text-slate-400">Completed visual pipelines</p>
            </Card>

            <Card className="p-5 border-teal-500/20 bg-gradient-to-br from-navy-900/90 to-navy-950/90">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-400">Text Analyses Completed</span>
                <div className="rounded-lg bg-teal-500/15 p-1.5 text-teal-400">
                  <FileText className="h-4 w-4" />
                </div>
              </div>
              <p className="mt-2 text-3xl font-bold text-white font-mono">
                {stats?.text_analyses_completed ?? 0}
              </p>
              <p className="mt-1 text-xs text-slate-400">Claims &amp; article checks</p>
            </Card>

            <Card className="p-5 border-rose-500/20 bg-gradient-to-br from-navy-900/90 to-navy-950/90">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-400">Potentially AI / Flagged</span>
                <div className="rounded-lg bg-rose-500/15 p-1.5 text-rose-400">
                  <Sparkles className="h-4 w-4" />
                </div>
              </div>
              <p className="mt-2 text-3xl font-bold text-white font-mono">
                {stats?.potentially_ai_detected ?? 0}
              </p>
              <p className="mt-1 text-xs text-slate-400">AI-generated or manipulated flags</p>
            </Card>
          </>
        )}
      </div>

      {/* Main Grid: Charts + Quick Actions & Integrations */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
        <div className="lg:col-span-2 space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>7-Day Verification Activity</CardTitle>
            </CardHeader>
            <CardContent>
              {loading ? (
                <Skeleton className="h-60 w-full" />
              ) : (
                <div className="h-60 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={stats?.activity_series || []}>
                      <defs>
                        <linearGradient id="gradImages" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#3B82F6" stopOpacity={0.45} />
                          <stop offset="95%" stopColor="#3B82F6" stopOpacity={0} />
                        </linearGradient>
                        <linearGradient id="gradText" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#06B6D4" stopOpacity={0.45} />
                          <stop offset="95%" stopColor="#06B6D4" stopOpacity={0} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis dataKey="date" stroke="#64748b" fontSize={12} />
                      <YAxis allowDecimals={false} stroke="#64748b" fontSize={12} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#0a1122",
                          border: "1px solid #1e293b",
                          borderRadius: "0.75rem",
                          color: "#f8fafc",
                        }}
                      />
                      <Area
                        type="monotone"
                        dataKey="images"
                        name="Images"
                        stroke="#3B82F6"
                        fillOpacity={1}
                        fill="url(#gradImages)"
                      />
                      <Area
                        type="monotone"
                        dataKey="text"
                        name="Text Claims"
                        stroke="#06B6D4"
                        fillOpacity={1}
                        fill="url(#gradText)"
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Verdict Distribution</CardTitle>
            </CardHeader>
            <CardContent>
              {loading ? (
                <Skeleton className="h-48 w-full" />
              ) : (
                <div className="h-48 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={verdictChartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis dataKey="name" stroke="#64748b" fontSize={11} />
                      <YAxis allowDecimals={false} stroke="#64748b" fontSize={12} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#0a1122",
                          border: "1px solid #1e293b",
                          borderRadius: "0.75rem",
                          color: "#f8fafc",
                        }}
                      />
                      <Bar dataKey="count" name="Cases" radius={[6, 6, 0, 0]}>
                        {verdictChartData.map((entry) => (
                          <Cell
                            key={entry.fullName}
                            fill={VERDICT_COLORS[entry.fullName] || "#38BDF8"}
                          />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Quick Shortcuts</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <Link
                to="/investigate/image"
                className="group flex items-center justify-between rounded-xl border border-slate-800 bg-navy-900/70 p-3.5 hover:border-cyan-500/40 transition-colors"
              >
                <div className="flex items-center gap-3">
                  <img
                    src="/samples/sample_landmark_street.jpg"
                    alt="Sample street verification"
                    className="h-11 w-11 rounded-lg object-cover border border-slate-700"
                  />
                  <div>
                    <p className="text-sm font-medium text-white group-hover:text-cyan-300 transition-colors">
                      Verify Image
                    </p>
                    <p className="text-xs text-slate-400">EXIF, Reverse Search, Geo, AI</p>
                  </div>
                </div>
                <Plus className="h-4 w-4 text-slate-400" />
              </Link>

              <Link
                to="/investigate/text"
                className="group flex items-center justify-between rounded-xl border border-slate-800 bg-navy-900/70 p-3.5 hover:border-cyan-500/40 transition-colors"
              >
                <div className="flex items-center gap-3">
                  <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-cyan-500/15 text-cyan-400 border border-cyan-500/30">
                    <FileText className="h-5 w-5" />
                  </div>
                  <div>
                    <p className="text-sm font-medium text-white group-hover:text-cyan-300 transition-colors">
                      Verify Text / URL
                    </p>
                    <p className="text-xs text-slate-400">Claims, Sources, AI Text</p>
                  </div>
                </div>
                <Plus className="h-4 w-4 text-slate-400" />
              </Link>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center justify-between">
                <span>Module Status</span>
                <Link to="/settings" className="text-xs font-normal text-cyan-400 hover:underline">
                  Configure
                </Link>
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2.5">
              {stats &&
                Object.entries(stats.integrations).map(([key, info]) => (
                  <div key={key} className="flex items-center justify-between text-xs py-1">
                    <span className="text-slate-300 truncate pr-2">{info.label}</span>
                    <Badge
                      variant={
                        info.mode === "live" ? "success" : info.mode === "demo" ? "demo" : "default"
                      }
                    >
                      {info.mode === "live" ? "Live" : info.mode === "demo" ? "Demo" : "Off"}
                    </Badge>
                  </div>
                ))}
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Recent Investigations */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle>Recent Investigations</CardTitle>
          <Link to="/history" className="text-xs text-cyan-400 hover:underline inline-flex items-center gap-1">
            View All <ArrowUpRight className="h-3.5 w-3.5" />
          </Link>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="space-y-3">
              <Skeleton className="h-14 w-full" />
              <Skeleton className="h-14 w-full" />
            </div>
          ) : !stats?.recent_investigations.length ? (
            <div className="rounded-xl border border-dashed border-slate-800 p-10 text-center">
              <ShieldAlert className="h-8 w-8 text-slate-500 mx-auto mb-2" />
              <p className="text-sm font-medium text-slate-200">No investigations yet</p>
              <p className="text-xs text-slate-400 mt-1">
                Start by uploading an image, loading a realistic sample preset, or submitting a text claim.
              </p>
            </div>
          ) : (
            <div className="divide-y divide-slate-800/80">
              {stats.recent_investigations.map((inv) => (
                <div
                  key={inv.id}
                  className="py-3.5 flex flex-wrap items-center justify-between gap-3"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="rounded-lg bg-navy-800 p-2 text-cyan-400 border border-slate-700/70">
                      {inv.content_type === "image" ? (
                        <ImageIcon className="h-4 w-4" />
                      ) : (
                        <FileText className="h-4 w-4" />
                      )}
                    </div>
                    <div className="min-w-0">
                      <p className="text-sm font-medium text-white truncate max-w-md">{inv.title}</p>
                      <p className="text-xs text-slate-400 font-mono">
                        {formatDate(inv.created_at)}
                        {inv.is_demo_data ? " • DEMO DATA" : ""}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    {inv.verdict_category ? (
                      <VerdictBadge verdict={inv.verdict_category} />
                    ) : (
                      <Badge variant="cyan">{inv.status}</Badge>
                    )}
                    <Link
                      to={
                        inv.status === "completed"
                          ? `/investigations/${inv.id}/results`
                          : `/investigations/${inv.id}/progress`
                      }
                    >
                      <Button size="sm" variant="secondary">
                        Open
                      </Button>
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </DashboardLayout>
  );
}

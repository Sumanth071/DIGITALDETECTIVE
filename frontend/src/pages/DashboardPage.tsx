import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  Activity,
  ArrowUpRight,
  FileText,
  Image as ImageIcon,
  MapPin,
  Mic,
  Plus,
  ShieldAlert,
  Sparkles,
  Video,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { DashboardLayout } from "@/components/layout/DashboardLayout";
import { VerdictBadge } from "@/components/VerdictBadge";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Skeleton } from "@/components/ui/primitives";
import { api } from "@/lib/api";
import { PROJECT_FULL_TITLE } from "@/lib/constants";
import { formatDate } from "@/lib/utils";
import type { DashboardStats } from "@/types";

const VERDICT_COLORS: Record<string, string> = {
  "Likely Authentic": "#10B981",
  "Potentially Manipulated": "#F59E0B",
  "Likely AI-Generated": "#F43F5E",
  "Contextually Misleading": "#FB923C",
  Inconclusive: "#8B5CF6",
};

const MODALITY_COLORS = ["#7C3AED", "#0D9488", "#EC4899", "#F59E0B"];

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

  const modalityPieData = stats
    ? Object.entries(stats.modality_breakdown || {})
        .map(([name, value]) => ({ name, value }))
        .filter((d) => d.value > 0)
    : [];

  return (
    <DashboardLayout
      title="Verification Dashboard"
      subtitle={PROJECT_FULL_TITLE}
      actions={
        <div className="flex flex-wrap gap-2">
          <Link to="/investigate/image">
            <Button size="sm">
              <ImageIcon className="h-4 w-4" /> Image
            </Button>
          </Link>
          <Link to="/investigate/video">
            <Button size="sm" variant="secondary">
              <Video className="h-4 w-4" /> Video
            </Button>
          </Link>
          <Link to="/investigate/audio">
            <Button size="sm" variant="secondary">
              <Mic className="h-4 w-4" /> Audio
            </Button>
          </Link>
          <Link to="/investigate/text">
            <Button size="sm" variant="outline">
              <FileText className="h-4 w-4" /> Text
            </Button>
          </Link>
        </div>
      }
    >
      {error && (
        <div className="mb-6 rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700 font-medium">
          {error}
        </div>
      )}

      {/* KPI Cards */}
      <motion.div
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.35 }}
        className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6"
      >
        {loading ? (
          Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-32 w-full" />)
        ) : (
          <>
            <Card className="p-5 bg-gradient-to-br from-white via-violet-50/70 to-purple-50/80 border-violet-200/70">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-violet-800">Total Cases Verified</span>
                <div className="rounded-xl bg-violet-100 p-2 text-violet-700">
                  <Activity className="h-4 w-4" />
                </div>
              </div>
              <p className="mt-2.5 text-3xl font-display font-extrabold text-[#1E1B4B]">
                {stats?.total_investigations ?? 0}
              </p>
              <p className="mt-1 text-xs text-slate-600">
                Avg. confidence:{" "}
                <strong className="text-violet-800">
                  {stats?.average_confidence_score !== null && stats?.average_confidence_score !== undefined
                    ? `${stats.average_confidence_score}/100`
                    : "—"}
                </strong>
              </p>
            </Card>

            <Card className="p-5 bg-gradient-to-br from-white via-teal-50/70 to-emerald-50/60 border-teal-200/70">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-teal-800">Visual Media (Image &amp; Video)</span>
                <div className="rounded-xl bg-teal-100 p-2 text-teal-700">
                  <ImageIcon className="h-4 w-4" />
                </div>
              </div>
              <p className="mt-2.5 text-3xl font-display font-extrabold text-[#1E1B4B]">
                {(stats?.images_analyzed ?? 0) + (stats?.videos_analyzed ?? 0)}
              </p>
              <p className="mt-1 text-xs text-slate-600">
                {stats?.images_analyzed ?? 0} images • {stats?.videos_analyzed ?? 0} videos
              </p>
            </Card>

            <Card className="p-5 bg-gradient-to-br from-white via-fuchsia-50/60 to-pink-50/60 border-pink-200/70">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-fuchsia-900">Audio &amp; Text Checks</span>
                <div className="rounded-xl bg-pink-100 p-2 text-pink-700">
                  <Mic className="h-4 w-4" />
                </div>
              </div>
              <p className="mt-2.5 text-3xl font-display font-extrabold text-[#1E1B4B]">
                {(stats?.audio_analyzed ?? 0) + (stats?.text_analyses_completed ?? 0)}
              </p>
              <p className="mt-1 text-xs text-slate-600">
                {stats?.audio_analyzed ?? 0} audio • {stats?.text_analyses_completed ?? 0} text claims
              </p>
            </Card>

            <Card className="p-5 bg-gradient-to-br from-white via-rose-50/70 to-amber-50/60 border-rose-200/70">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-rose-900">AI / Manipulation Flags</span>
                <div className="rounded-xl bg-rose-100 p-2 text-rose-700">
                  <Sparkles className="h-4 w-4" />
                </div>
              </div>
              <p className="mt-2.5 text-3xl font-display font-extrabold text-[#1E1B4B]">
                {stats?.potentially_ai_detected ?? 0}
              </p>
              <p className="mt-1 text-xs text-slate-600 inline-flex items-center gap-1">
                <MapPin className="h-3.5 w-3.5 text-teal-600" />
                {stats?.geolocated_count ?? 0} locations mapped
              </p>
            </Card>
          </>
        )}
      </motion.div>

      {/* Quick Launch All 4 Modalities */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        {[
          {
            to: "/investigate/image",
            title: "Verify Image",
            desc: "EXIF, pixel noise, geolocation & caption check",
            icon: ImageIcon,
            pill: "bg-violet-100 text-violet-700",
            border: "hover:border-violet-300",
          },
          {
            to: "/investigate/video",
            title: "Verify Video",
            desc: "MP4/MOV container, GPS tags & AI tool scan",
            icon: Video,
            pill: "bg-teal-100 text-teal-700",
            border: "hover:border-teal-300",
          },
          {
            to: "/investigate/audio",
            title: "Verify Audio",
            desc: "Voice deepfake, silence gaps & splice detection",
            icon: Mic,
            pill: "bg-pink-100 text-pink-700",
            border: "hover:border-pink-300",
          },
          {
            to: "/investigate/text",
            title: "Verify Text / URL",
            desc: "Claim extraction, source lookup & stylometry",
            icon: FileText,
            pill: "bg-amber-100 text-amber-800",
            border: "hover:border-amber-300",
          },
        ].map((item) => {
          const Icon = item.icon;
          return (
            <Link key={item.to} to={item.to}>
              <Card className={`surface-card-hover p-4 h-full flex items-center justify-between gap-3 ${item.border}`}>
                <div className="flex items-center gap-3 min-w-0">
                  <div className={`rounded-xl p-2.5 shrink-0 ${item.pill}`}>
                    <Icon className="h-5 w-5" />
                  </div>
                  <div className="min-w-0">
                    <p className="text-sm font-display font-bold text-[#1E1B4B]">{item.title}</p>
                    <p className="text-xs text-slate-500 truncate">{item.desc}</p>
                  </div>
                </div>
                <Plus className="h-4 w-4 text-violet-400 shrink-0" />
              </Card>
            </Link>
          );
        })}
      </div>

      {/* Charts + System Status */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
        <div className="lg:col-span-2 space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>7-Day Multimodal Activity</CardTitle>
            </CardHeader>
            <CardContent>
              {loading ? (
                <Skeleton className="h-60 w-full" />
              ) : (
                <div className="h-60 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={stats?.activity_series || []}>
                      <defs>
                        <linearGradient id="gradPurple" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#7C3AED" stopOpacity={0.32} />
                          <stop offset="95%" stopColor="#7C3AED" stopOpacity={0} />
                        </linearGradient>
                        <linearGradient id="gradTeal" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#0D9488" stopOpacity={0.32} />
                          <stop offset="95%" stopColor="#0D9488" stopOpacity={0} />
                        </linearGradient>
                        <linearGradient id="gradPink" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#EC4899" stopOpacity={0.28} />
                          <stop offset="95%" stopColor="#EC4899" stopOpacity={0} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="#EDE9FE" />
                      <XAxis dataKey="date" stroke="#64748B" fontSize={12} />
                      <YAxis allowDecimals={false} stroke="#64748B" fontSize={12} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#FFFFFF",
                          border: "1px solid #DDD6FE",
                          borderRadius: "0.75rem",
                          color: "#1E1B4B",
                          boxShadow: "0 8px 24px -6px rgba(91,33,182,0.12)",
                        }}
                      />
                      <Area type="monotone" dataKey="images" name="Images" stroke="#7C3AED" strokeWidth={2} fillOpacity={1} fill="url(#gradPurple)" />
                      <Area type="monotone" dataKey="videos" name="Videos" stroke="#0D9488" strokeWidth={2} fillOpacity={1} fill="url(#gradTeal)" />
                      <Area type="monotone" dataKey="audio" name="Audio" stroke="#EC4899" strokeWidth={2} fillOpacity={1} fill="url(#gradPink)" />
                      <Area type="monotone" dataKey="text" name="Text" stroke="#F59E0B" strokeWidth={2} fillOpacity={0.15} fill="#FDE68A" />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Verification Outcomes Breakdown</CardTitle>
            </CardHeader>
            <CardContent>
              {loading ? (
                <Skeleton className="h-48 w-full" />
              ) : (
                <div className="h-48 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={verdictChartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#EDE9FE" />
                      <XAxis dataKey="name" stroke="#64748B" fontSize={11} />
                      <YAxis allowDecimals={false} stroke="#64748B" fontSize={12} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#FFFFFF",
                          border: "1px solid #DDD6FE",
                          borderRadius: "0.75rem",
                          color: "#1E1B4B",
                        }}
                      />
                      <Bar dataKey="count" name="Cases" radius={[8, 8, 0, 0]}>
                        {verdictChartData.map((entry) => (
                          <Cell key={entry.fullName} fill={VERDICT_COLORS[entry.fullName] || "#7C3AED"} />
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
              <CardTitle>Input Modality Mix</CardTitle>
            </CardHeader>
            <CardContent>
              {loading ? (
                <Skeleton className="h-44 w-full" />
              ) : modalityPieData.length === 0 ? (
                <div className="h-40 flex items-center justify-center text-xs text-slate-500 text-center">
                  Run your first Image, Video, Audio, or Text check to see breakdown charts.
                </div>
              ) : (
                <div className="flex items-center gap-4">
                  <div className="h-40 w-40 shrink-0">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={modalityPieData}
                          dataKey="value"
                          nameKey="name"
                          innerRadius={36}
                          outerRadius={60}
                          paddingAngle={4}
                        >
                          {modalityPieData.map((_, idx) => (
                            <Cell key={idx} fill={MODALITY_COLORS[idx % MODALITY_COLORS.length]} />
                          ))}
                        </Pie>
                        <Tooltip />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="space-y-2 text-xs">
                    {modalityPieData.map((m, idx) => (
                      <div key={m.name} className="flex items-center gap-2">
                        <span
                          className="h-2.5 w-2.5 rounded-full"
                          style={{ backgroundColor: MODALITY_COLORS[idx % MODALITY_COLORS.length] }}
                        />
                        <span className="font-semibold text-[#1E1B4B]">{m.name}:</span>
                        <span className="text-slate-600">{m.value}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center justify-between">
                <span>AI &amp; OSINT Engine Status</span>
                <Link to="/settings" className="text-xs font-semibold text-violet-700 hover:underline">
                  Details
                </Link>
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              {stats &&
                Object.entries(stats.integrations).map(([key, info]) => (
                  <div key={key} className="flex items-center justify-between text-xs py-1.5 border-b border-violet-50 last:border-0">
                    <span className="text-slate-700 truncate pr-2 font-medium">{info.label}</span>
                    <Badge variant={info.mode === "live" ? "success" : "purple"}>
                      {info.mode === "live" ? "Active" : info.mode.replace("_", " ")}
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
          <CardTitle>Recent Verifications</CardTitle>
          <Link to="/history" className="text-xs font-semibold text-violet-700 hover:underline inline-flex items-center gap-1">
            View All Cases <ArrowUpRight className="h-3.5 w-3.5" />
          </Link>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="space-y-3">
              <Skeleton className="h-14 w-full" />
              <Skeleton className="h-14 w-full" />
            </div>
          ) : !stats?.recent_investigations.length ? (
            <div className="rounded-2xl border border-dashed border-violet-200 bg-violet-50/40 p-10 text-center">
              <ShieldAlert className="h-8 w-8 text-violet-400 mx-auto mb-2" />
              <p className="text-sm font-semibold text-[#1E1B4B]">No investigations yet</p>
              <p className="text-xs text-slate-600 mt-1">
                Pick Image, Video, Audio, or Text above to run your first verification.
              </p>
            </div>
          ) : (
            <div className="divide-y divide-violet-100">
              {stats.recent_investigations.map((inv) => {
                const Icon =
                  inv.content_type === "image"
                    ? ImageIcon
                    : inv.content_type === "video"
                      ? Video
                      : inv.content_type === "audio"
                        ? Mic
                        : FileText;
                return (
                  <div key={inv.id} className="py-3.5 flex flex-wrap items-center justify-between gap-3">
                    <div className="flex items-center gap-3 min-w-0">
                      <div className="rounded-xl bg-violet-50 p-2.5 text-violet-700 border border-violet-100">
                        <Icon className="h-4 w-4" />
                      </div>
                      <div className="min-w-0">
                        <p className="text-sm font-semibold text-[#1E1B4B] truncate max-w-md">{inv.title}</p>
                        <p className="text-xs text-slate-500">
                          <span className="uppercase font-semibold text-teal-700">{inv.content_type}</span> •{" "}
                          {formatDate(inv.created_at)}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      {inv.verdict_category ? (
                        <VerdictBadge verdict={inv.verdict_category} plain />
                      ) : (
                        <Badge variant="purple">{inv.status}</Badge>
                      )}
                      <Link
                        to={
                          inv.status === "completed"
                            ? `/investigations/${inv.id}/results`
                            : `/investigations/${inv.id}/progress`
                        }
                      >
                        <Button size="sm" variant="secondary">
                          View Report
                        </Button>
                      </Link>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </CardContent>
      </Card>
    </DashboardLayout>
  );
}

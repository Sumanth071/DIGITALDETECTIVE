import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { CheckCircle2, Loader2, ShieldCheck, Sparkles, Upload, Video, X } from "lucide-react";
import { DashboardLayout } from "@/components/layout/DashboardLayout";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Input, Textarea } from "@/components/ui/primitives";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";
import { api } from "@/lib/api";
import { formatBytes } from "@/lib/utils";

const ALLOWED_EXTS = ["mp4", "mov", "webm", "avi", "mkv"];
const MAX_SIZE_BYTES = 50 * 1024 * 1024;

const SAMPLE_VIDEOS = [
  {
    id: "video-authentic",
    label: "Smartphone Video (With GPS)",
    tag: "Intact Metadata + GPS",
    badgeVariant: "success" as const,
    url: "/samples/sample_video_authentic.mp4",
    filename: "sample_video_authentic.mp4",
    title: "Paris Street Video Verification",
    context: "Video recorded in Paris in 2025 showing street traffic.",
    description: "Contains 2025 recording timestamp, QuickTime encoder tag, and Paris GPS coordinates.",
  },
  {
    id: "video-ai",
    label: "AI-Generated Video Clip",
    tag: "AI Video Signature",
    badgeVariant: "danger" as const,
    url: "/samples/sample_video_ai_tagged.mp4",
    filename: "sample_video_ai_tagged.mp4",
    title: "Suspicious Viral Clip Check",
    context: "Claimed to be an unedited raw camera video from today.",
    description: "Contains embedded Runway Gen-3 AI video software signature in container atoms.",
  },
];

export function VideoInvestigationPage() {
  const { user } = useAuth();
  const { toast } = useToast();
  const navigate = useNavigate();
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [activeSampleId, setActiveSampleId] = useState<string | null>(null);
  const [loadingSample, setLoadingSample] = useState<string | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const [title, setTitle] = useState("");
  const [sourceUrl, setSourceUrl] = useState("");
  const [context, setContext] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const selectFile = (candidate: File, customTitle?: string) => {
    setError(null);
    const ext = candidate.name.split(".").pop()?.toLowerCase() || "";
    if (!ALLOWED_EXTS.includes(ext)) {
      setError("Unsupported video format. Please upload MP4, MOV, WEBM, AVI, or MKV.");
      return;
    }
    if (candidate.size > MAX_SIZE_BYTES) {
      setError("Video exceeds the 50 MB upload limit.");
      return;
    }
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(candidate);
    setPreviewUrl(URL.createObjectURL(candidate));
    if (customTitle) setTitle(customTitle);
    else if (!title) setTitle(`Video Verification: ${candidate.name}`);
  };

  const loadSample = async (sample: (typeof SAMPLE_VIDEOS)[number]) => {
    setLoadingSample(sample.id);
    setError(null);
    try {
      const res = await fetch(sample.url);
      if (!res.ok) throw new Error("Unable to load sample video.");
      const blob = await res.blob();
      const loaded = new File([blob], sample.filename, { type: "video/mp4" });
      setActiveSampleId(sample.id);
      selectFile(loaded, sample.title);
      setContext(sample.context);
      toast({ type: "info", title: "Sample Video Loaded", description: `${sample.label} ready.` });
    } catch (err: any) {
      setError(err.message || "Failed to load sample video.");
    } finally {
      setLoadingSample(null);
    }
  };

  const clearFile = () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(null);
    setPreviewUrl(null);
    setActiveSampleId(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      setError("Please upload or choose a sample video first.");
      return;
    }
    setError(null);
    setSubmitting(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      if (title.trim()) formData.append("title", title.trim());
      if (sourceUrl.trim()) formData.append("source_url", sourceUrl.trim());
      if (context.trim()) formData.append("context", context.trim());
      formData.append("use_demo_fallback", String(user?.preferred_demo_mode ?? true));

      const res = await api.analyzeVideo(formData);
      toast({ type: "success", title: "Video Pipeline Started", description: "Inspecting video container, GPS, and AI tags." });
      navigate(`/investigations/${res.investigation_id}/progress`);
    } catch (err: any) {
      setError(err.message || "Failed to start video verification.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <DashboardLayout
      title="Video Verification"
      subtitle="Inspect MP4, MOV, WebM, AVI, or MKV video clips for deepfake software tags, re-encoding, timestamps, and embedded GPS"
    >
      <Card className="mb-6">
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center gap-2 text-base">
            <Sparkles className="h-4 w-4 text-teal-600" />
            Try Sample Video Clips
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {SAMPLE_VIDEOS.map((sample) => {
              const selected = activeSampleId === sample.id;
              return (
                <button
                  key={sample.id}
                  type="button"
                  onClick={() => loadSample(sample)}
                  className={`text-left rounded-2xl border p-4 transition-all bg-white ${
                    selected
                      ? "border-teal-500 ring-2 ring-teal-200 shadow-md"
                      : "border-violet-100 hover:border-teal-300"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2 mb-2">
                    <Badge variant={sample.badgeVariant}>{sample.tag}</Badge>
                    {selected && <CheckCircle2 className="h-4 w-4 text-teal-600" />}
                    {loadingSample === sample.id && <Loader2 className="h-4 w-4 animate-spin text-teal-600" />}
                  </div>
                  <p className="text-sm font-bold text-[#1E1B4B]">{sample.label}</p>
                  <p className="text-xs text-slate-600 mt-1">{sample.description}</p>
                </button>
              );
            })}
          </div>
        </CardContent>
      </Card>

      <form onSubmit={handleSubmit} className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>1. Upload Video File</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {error && (
              <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700 font-medium">
                {error}
              </div>
            )}

            {!file ? (
              <div
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragActive(true);
                }}
                onDragLeave={() => setDragActive(false)}
                onDrop={(e) => {
                  e.preventDefault();
                  setDragActive(false);
                  if (e.dataTransfer.files?.[0]) selectFile(e.dataTransfer.files[0]);
                }}
                onClick={() => fileInputRef.current?.click()}
                className={`cursor-pointer rounded-2xl border-2 border-dashed p-10 text-center transition-all ${
                  dragActive
                    ? "border-teal-500 bg-teal-50"
                    : "border-violet-200 bg-violet-50/40 hover:border-teal-400"
                }`}
              >
                <Video className="h-12 w-12 text-teal-600 mx-auto mb-3" />
                <p className="text-sm font-bold text-[#1E1B4B]">
                  Drag and drop a video file here, or click to browse
                </p>
                <p className="text-xs text-slate-500 mt-1">
                  Supported: MP4, MOV, WEBM, AVI, MKV • Max size: 50 MB
                </p>
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".mp4,.mov,.webm,.avi,.mkv,video/*"
                  className="hidden"
                  onChange={(e) => {
                    setActiveSampleId(null);
                    if (e.target.files?.[0]) selectFile(e.target.files[0]);
                  }}
                />
              </div>
            ) : (
              <div className="rounded-2xl border border-teal-200 bg-teal-50/40 p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-[#1E1B4B] truncate">{file.name}</p>
                    <p className="text-xs text-slate-500 font-mono">{formatBytes(file.size)}</p>
                  </div>
                  <Button type="button" variant="ghost" size="sm" onClick={clearFile}>
                    <X className="h-4 w-4" /> Remove
                  </Button>
                </div>
                {previewUrl && (
                  <video src={previewUrl} controls className="max-h-64 w-full rounded-xl bg-slate-900/5 border border-teal-100" />
                )}
              </div>
            )}

            <div className="space-y-4 pt-2">
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-700">Case Title</label>
                <Input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="e.g., Viral Clip Authenticity Check" />
              </div>
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-700">Source Link (Optional)</label>
                <Input type="url" value={sourceUrl} onChange={(e) => setSourceUrl(e.target.value)} placeholder="https://example.com/post" />
              </div>
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-700">Caption or Claim Shared With This Video (Optional)</label>
                <Textarea
                  value={context}
                  onChange={(e) => setContext(e.target.value)}
                  placeholder="Describe where and when this video is claimed to have been filmed..."
                />
              </div>
            </div>
          </CardContent>
        </Card>

        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>2. Video Forensic Checks</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <ol className="space-y-2.5 text-xs text-slate-600">
                <li className="flex gap-2.5"><span className="font-mono font-bold text-teal-600">01</span><span>Container header, resolution &amp; codec inspection</span></li>
                <li className="flex gap-2.5"><span className="font-mono font-bold text-teal-600">02</span><span>QuickTime / MP4 embedded GPS coordinate extraction</span></li>
                <li className="flex gap-2.5"><span className="font-mono font-bold text-teal-600">03</span><span>AI video generator &amp; editing software tag scan</span></li>
                <li className="flex gap-2.5"><span className="font-mono font-bold text-teal-600">04</span><span>Recording date vs. caption out-of-context check</span></li>
                <li className="flex gap-2.5"><span className="font-mono font-bold text-teal-600">05</span><span>Unified plain-English report &amp; PDF export</span></li>
              </ol>

              <Button type="submit" size="lg" className="w-full" disabled={submitting || !file}>
                {submitting ? <><Loader2 className="h-4 w-4 animate-spin" /> Analyzing...</> : <><Upload className="h-4 w-4" /> Analyze Video</>}
              </Button>
            </CardContent>
          </Card>

          <Card className="p-4 bg-violet-50/50 border-violet-200/70">
            <div className="flex items-start gap-2.5 text-xs text-violet-900">
              <ShieldCheck className="h-4 w-4 text-violet-600 shrink-0 mt-0.5" />
              <p>Video headers are parsed safely without executing media scripts.</p>
            </div>
          </Card>
        </div>
      </form>
    </DashboardLayout>
  );
}

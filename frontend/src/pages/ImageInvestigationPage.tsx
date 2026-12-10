import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { CheckCircle2, ImagePlus, Loader2, ShieldCheck, Sparkles, Upload, X } from "lucide-react";
import { DashboardLayout } from "@/components/layout/DashboardLayout";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Input, Textarea } from "@/components/ui/primitives";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";
import { api } from "@/lib/api";
import { formatBytes } from "@/lib/utils";

const ALLOWED_TYPES = ["image/jpeg", "image/jpg", "image/png", "image/webp"];
const MAX_SIZE_BYTES = 15 * 1024 * 1024;

const REALISTIC_SAMPLES = [
  {
    id: "street-exif",
    label: "European Street Landmark",
    tag: "Real Camera GPS",
    badgeVariant: "success" as const,
    url: "/samples/sample_landmark_street.jpg",
    filename: "sample_landmark_street.jpg",
    title: "Historic Square Street Verification",
    context: "Afternoon tram and street signage photographed in Central Europe.",
    description: "Includes Canon EOS R6 camera tags & Prague GPS coordinates for map plotting.",
  },
  {
    id: "harbor-mismatch",
    label: "Harbor Storm Surge",
    tag: "Out-of-Context Test",
    badgeVariant: "warning" as const,
    url: "/samples/sample_harbor_storm.jpg",
    filename: "sample_harbor_storm.jpg",
    title: "Harbor Storm Repost Check",
    context: "Breaking flood in 2026 impacting downtown harbor district",
    description: "Archived 2019 coastal photo paired with a breaking 2026 flood caption.",
  },
  {
    id: "ai-city",
    label: "Neon Metropolis Canal",
    tag: "AI Metadata Signature",
    badgeVariant: "danger" as const,
    url: "/samples/sample_ai_city.png",
    filename: "sample_ai_city.png",
    title: "Synthetic Cityscape Inspection",
    context: "Claimed to be an unedited real-world night photograph.",
    description: "Contains embedded Stable Diffusion XL creation tags inside the PNG file.",
  },
];

export function ImageInvestigationPage() {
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
  const [useDemoFallback, setUseDemoFallback] = useState(user?.preferred_demo_mode ?? true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const selectFile = (candidate: File, customTitle?: string) => {
    setError(null);
    const ext = candidate.name.split(".").pop()?.toLowerCase() || "";
    const validExt = ["jpg", "jpeg", "png", "webp"].includes(ext);
    if (!ALLOWED_TYPES.includes(candidate.type) && !validExt) {
      setError("Unsupported file format. Please upload JPG, JPEG, PNG, or WEBP.");
      return;
    }
    if (candidate.size > MAX_SIZE_BYTES) {
      setError("File exceeds the 15 MB upload limit.");
      return;
    }
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(candidate);
    setPreviewUrl(URL.createObjectURL(candidate));
    if (customTitle) {
      setTitle(customTitle);
    } else if (!title) {
      setTitle(`Image Verification: ${candidate.name}`);
    }
  };

  const loadPresetSample = async (sample: (typeof REALISTIC_SAMPLES)[number]) => {
    setLoadingSample(sample.id);
    setError(null);
    try {
      const res = await fetch(sample.url);
      if (!res.ok) throw new Error("Unable to load sample image.");
      const blob = await res.blob();
      const loadedFile = new File([blob], sample.filename, { type: blob.type || "image/jpeg" });
      setActiveSampleId(sample.id);
      selectFile(loadedFile, sample.title);
      setContext(sample.context);
      setSourceUrl("");
      toast({
        type: "info",
        title: "Sample Loaded",
        description: `${sample.label} is ready for verification.`,
      });
    } catch (err: any) {
      setError(err.message || "Failed to load preset sample.");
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

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragActive(false);
    setActiveSampleId(null);
    if (e.dataTransfer.files?.[0]) {
      selectFile(e.dataTransfer.files[0]);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      setError("Please select, drop, or load a sample image first.");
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
      formData.append("use_demo_fallback", String(useDemoFallback));

      const res = await api.analyzeImage(formData);
      toast({
        type: "success",
        title: "Verification Started",
        description: "Checking file tags, pixels, location, and caption consistency.",
      });
      navigate(`/investigations/${res.investigation_id}/progress`);
    } catch (err: any) {
      setError(err.message || "Failed to start image verification.");
      toast({ type: "error", title: "Submission Failed", description: err.message });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <DashboardLayout
      title="Image Verification"
      subtitle="Upload a photo (JPG, PNG, WEBP) or try a built-in sample to check authenticity, location, and caption accuracy"
    >
      {/* Sample Presets */}
      <Card className="mb-6">
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center gap-2 text-base">
            <Sparkles className="h-4 w-4 text-violet-600" />
            Try Realistic Sample Images
          </CardTitle>
          <p className="text-xs text-slate-500">
            Click any card below to load a ready-made test image and see how GeoTraceAI explains the results.
          </p>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {REALISTIC_SAMPLES.map((sample) => {
              const isSelected = activeSampleId === sample.id;
              return (
                <button
                  key={sample.id}
                  type="button"
                  onClick={() => loadPresetSample(sample)}
                  className={`group text-left rounded-2xl border overflow-hidden transition-all bg-white ${
                    isSelected
                      ? "border-violet-500 ring-2 ring-violet-200 shadow-md"
                      : "border-violet-100 hover:border-violet-300 hover:shadow-sm"
                  }`}
                >
                  <div className="relative h-36 w-full overflow-hidden bg-violet-50">
                    <img
                      src={sample.url}
                      alt={sample.label}
                      className="h-full w-full object-cover group-hover:scale-105 transition-transform duration-300"
                    />
                    <div className="absolute top-2.5 left-2.5">
                      <Badge variant={sample.badgeVariant}>{sample.tag}</Badge>
                    </div>
                    {isSelected && (
                      <div className="absolute top-2.5 right-2.5 rounded-full bg-violet-600 p-1 text-white shadow">
                        <CheckCircle2 className="h-3.5 w-3.5" />
                      </div>
                    )}
                  </div>
                  <div className="p-3.5">
                    <div className="flex items-center justify-between gap-2">
                      <p className="text-sm font-bold text-[#1E1B4B]">{sample.label}</p>
                      {loadingSample === sample.id && (
                        <Loader2 className="h-3.5 w-3.5 animate-spin text-violet-600" />
                      )}
                    </div>
                    <p className="text-xs text-slate-600 mt-1 line-clamp-2">{sample.description}</p>
                  </div>
                </button>
              );
            })}
          </div>
        </CardContent>
      </Card>

      <form onSubmit={handleSubmit} className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>1. Upload Photo &amp; Optional Caption</CardTitle>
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
                onDrop={handleDrop}
                onClick={() => fileInputRef.current?.click()}
                className={`cursor-pointer rounded-2xl border-2 border-dashed p-10 text-center transition-all ${
                  dragActive
                    ? "border-violet-500 bg-violet-50"
                    : "border-violet-200 bg-violet-50/40 hover:border-violet-400 hover:bg-violet-50/70"
                }`}
              >
                <ImagePlus className="h-12 w-12 text-violet-600 mx-auto mb-3" />
                <p className="text-sm font-bold text-[#1E1B4B]">
                  Drag and drop a photo here, or click to browse
                </p>
                <p className="text-xs text-slate-500 mt-1">
                  Supported formats: JPG, JPEG, PNG, WEBP • Maximum size: 15 MB
                </p>
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
                  className="hidden"
                  onChange={(e) => {
                    setActiveSampleId(null);
                    if (e.target.files?.[0]) selectFile(e.target.files[0]);
                  }}
                />
              </div>
            ) : (
              <div className="rounded-2xl border border-violet-200 bg-violet-50/40 p-4">
                <div className="flex items-center justify-between mb-3">
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-[#1E1B4B] truncate">{file.name}</p>
                    <p className="text-xs text-slate-500 font-mono">
                      {formatBytes(file.size)} • {file.type || "image"}
                    </p>
                  </div>
                  <Button type="button" variant="ghost" size="sm" onClick={clearFile}>
                    <X className="h-4 w-4" /> Remove
                  </Button>
                </div>
                {previewUrl && (
                  <img
                    src={previewUrl}
                    alt="Uploaded preview"
                    className="max-h-72 w-full rounded-xl object-contain bg-white border border-violet-100"
                  />
                )}
              </div>
            )}

            <div className="space-y-4 pt-2">
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-700">Case Title</label>
                <Input
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g., Street Photograph Check"
                />
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-700">
                  Link Where You Found This Image (Optional)
                </label>
                <Input
                  type="url"
                  value={sourceUrl}
                  onChange={(e) => setSourceUrl(e.target.value)}
                  placeholder="https://example.com/news-story"
                />
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-700">
                  Caption or Story Shared With This Image (Optional)
                </label>
                <Textarea
                  value={context}
                  onChange={(e) => setContext(e.target.value)}
                  placeholder="Paste the post caption or claim (helps detect out-of-context or mismatched dates/locations)..."
                />
              </div>
            </div>
          </CardContent>
        </Card>

        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>2. What GeoTraceAI Will Check</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <ol className="space-y-2.5 text-xs text-slate-600">
                <li className="flex gap-2.5">
                  <span className="font-mono font-bold text-violet-600">01</span>
                  <span>Camera details, hidden AI tags &amp; compression check (ELA)</span>
                </li>
                <li className="flex gap-2.5">
                  <span className="font-mono font-bold text-violet-600">02</span>
                  <span>Reverse search, perceptual hash &amp; source webpage check</span>
                </li>
                <li className="flex gap-2.5">
                  <span className="font-mono font-bold text-violet-600">03</span>
                  <span>Location clues &amp; GPS map verification</span>
                </li>
                <li className="flex gap-2.5">
                  <span className="font-mono font-bold text-violet-600">04</span>
                  <span>Pixel-level AI generation &amp; manipulation scan</span>
                </li>
                <li className="flex gap-2.5">
                  <span className="font-mono font-bold text-violet-600">05</span>
                  <span>Caption consistency &amp; plain-English final report</span>
                </li>
              </ol>

              <label className="flex items-start gap-2.5 rounded-xl border border-violet-100 bg-violet-50/50 p-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={useDemoFallback}
                  onChange={(e) => setUseDemoFallback(e.target.checked)}
                  className="mt-0.5 rounded border-violet-300 text-violet-600 focus:ring-violet-500"
                />
                <span className="text-xs text-slate-600">
                  <strong className="text-[#1E1B4B] block">Allow external demo fallback</strong>
                  Only used if paid web reverse-search keys are unconfigured. All local pixel and metadata checks run live.
                </span>
              </label>

              <Button type="submit" size="lg" className="w-full" disabled={submitting || !file}>
                {submitting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" /> Starting...
                  </>
                ) : (
                  <>
                    <Upload className="h-4 w-4" /> Analyze Image
                  </>
                )}
              </Button>
            </CardContent>
          </Card>

          <Card className="p-4 bg-teal-50/50 border-teal-200/70">
            <div className="flex items-start gap-2.5 text-xs text-teal-900">
              <ShieldCheck className="h-4 w-4 text-teal-600 shrink-0 mt-0.5" />
              <p>
                Your uploaded image stays private inside your account and is never published or shared externally unless a configured search API requires it.
              </p>
            </div>
          </Card>
        </div>
      </form>
    </DashboardLayout>
  );
}

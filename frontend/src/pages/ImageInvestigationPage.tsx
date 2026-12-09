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
    tag: "Real EXIF + GPS",
    badgeVariant: "success" as const,
    url: "/samples/sample_landmark_street.jpg",
    filename: "sample_landmark_street.jpg",
    title: "Historic Square Street Verification",
    context: "Afternoon tram and street signage photographed in Central Europe.",
    description: "Includes embedded Canon EOS R6 EXIF & Prague GPS coordinates for real map plotting.",
  },
  {
    id: "harbor-mismatch",
    label: "Harbor Storm Surge",
    tag: "Context Mismatch Test",
    badgeVariant: "warning" as const,
    url: "/samples/sample_harbor_storm.jpg",
    filename: "sample_harbor_storm.jpg",
    title: "Harbor Storm Repost Check",
    context: "Breaking flood in 2026 impacting downtown harbor district",
    description: "Stripped EXIF photojournalism image paired with a breaking 2026 flood claim.",
  },
  {
    id: "ai-city",
    label: "Neon Metropolis Canal",
    tag: "AI Metadata Chunk",
    badgeVariant: "danger" as const,
    url: "/samples/sample_ai_city.png",
    filename: "sample_ai_city.png",
    title: "Synthetic Cityscape Inspection",
    context: "Claimed to be an unedited real-world night photograph.",
    description: "Contains embedded Stable Diffusion XL generation parameters in PNG text chunks.",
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
      setTitle(`Image Analysis: ${candidate.name}`);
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
        title: "Pipeline Initiated",
        description: "Running metadata, reverse search, geolocation, and AI forensics.",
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
      title="Image Verification Pipeline"
      subtitle="Upload JPG, JPEG, PNG, or WEBP media — or test immediately with realistic forensic sample photographs"
    >
      {/* Realistic Sample Evidence Presets */}
      <Card className="mb-6 border-cyan-500/20">
        <CardHeader className="pb-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <CardTitle className="flex items-center gap-2 text-base">
                <Sparkles className="h-4 w-4 text-cyan-400" />
                Realistic Sample Evidence Presets
              </CardTitle>
              <p className="text-xs text-slate-400 mt-0.5">
                Click any sample photograph below to load realistic media with embedded forensic signatures into the pipeline.
              </p>
            </div>
          </div>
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
                  className={`group text-left rounded-xl border overflow-hidden transition-all bg-navy-950/75 ${
                    isSelected
                      ? "border-cyan-400 ring-2 ring-cyan-400/25"
                      : "border-slate-800 hover:border-cyan-500/45"
                  }`}
                >
                  <div className="relative h-36 w-full overflow-hidden bg-navy-900">
                    <img
                      src={sample.url}
                      alt={sample.label}
                      className="h-full w-full object-cover group-hover:scale-105 transition-transform duration-300"
                    />
                    <div className="absolute inset-0 bg-gradient-to-t from-navy-950 via-transparent to-transparent" />
                    <div className="absolute top-2.5 left-2.5">
                      <Badge variant={sample.badgeVariant}>{sample.tag}</Badge>
                    </div>
                    {isSelected && (
                      <div className="absolute top-2.5 right-2.5 rounded-full bg-cyan-500 p-1 text-navy-950 shadow-lg">
                        <CheckCircle2 className="h-3.5 w-3.5" />
                      </div>
                    )}
                  </div>
                  <div className="p-3.5">
                    <div className="flex items-center justify-between gap-2">
                      <p className="text-sm font-semibold text-white">{sample.label}</p>
                      {loadingSample === sample.id && (
                        <Loader2 className="h-3.5 w-3.5 animate-spin text-cyan-400" />
                      )}
                    </div>
                    <p className="text-xs text-slate-400 mt-1 line-clamp-2">{sample.description}</p>
                  </div>
                </button>
              );
            })}
          </div>
        </CardContent>
      </Card>

      <form onSubmit={handleSubmit} className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Upload Zone */}
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>1. Upload Media Evidence</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {error && (
              <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-xs text-rose-300">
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
                    ? "border-cyan-400 bg-cyan-500/10"
                    : "border-slate-700 bg-navy-950/60 hover:border-cyan-500/50"
                }`}
              >
                <ImagePlus className="h-12 w-12 text-cyan-400 mx-auto mb-3" />
                <p className="text-sm font-semibold text-white">
                  Drag and drop an image here, or click to browse
                </p>
                <p className="text-xs text-slate-400 mt-1">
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
              <div className="rounded-2xl border border-cyan-500/30 bg-navy-950/75 p-4">
                <div className="flex items-center justify-between mb-3">
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-white truncate">{file.name}</p>
                    <p className="text-xs text-slate-400 font-mono">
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
                    className="max-h-80 w-full rounded-xl object-contain bg-black/50 border border-slate-800"
                  />
                )}
              </div>
            )}

            <div className="space-y-4 pt-2">
              <div className="space-y-1.5">
                <label className="text-xs font-medium text-slate-300">Investigation Title</label>
                <Input
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g., Viral Flood Photograph Verification"
                />
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-medium text-slate-300">
                  Optional Source URL (where the image was found)
                </label>
                <Input
                  type="url"
                  value={sourceUrl}
                  onChange={(e) => setSourceUrl(e.target.value)}
                  placeholder="https://example.com/post/12345"
                />
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-medium text-slate-300">
                  Optional Claim / Caption Context
                </label>
                <Textarea
                  value={context}
                  onChange={(e) => setContext(e.target.value)}
                  placeholder="Paste the caption or claim accompanying this image (used to detect context mismatches)..."
                />
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Pipeline Info & Launch */}
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>2. Pipeline Execution</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <ol className="space-y-2.5 text-xs text-slate-300">
                <li className="flex gap-2">
                  <span className="font-mono text-cyan-400">01</span>
                  <span>EXIF, PNG chunk &amp; Error Level Analysis (ELA)</span>
                </li>
                <li className="flex gap-2">
                  <span className="font-mono text-cyan-400">02</span>
                  <span>Reverse Image Search &amp; Context Mismatch Check</span>
                </li>
                <li className="flex gap-2">
                  <span className="font-mono text-cyan-400">03</span>
                  <span>Visual Geolocation Clue Estimation</span>
                </li>
                <li className="flex gap-2">
                  <span className="font-mono text-cyan-400">04</span>
                  <span>AI-Generated Image Forensic Analysis</span>
                </li>
                <li className="flex gap-2">
                  <span className="font-mono text-cyan-400">05</span>
                  <span>LLM Evidence Synthesis &amp; Verdict Report</span>
                </li>
              </ol>

              <label className="flex items-start gap-2.5 rounded-xl border border-slate-800 bg-navy-900/70 p-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={useDemoFallback}
                  onChange={(e) => setUseDemoFallback(e.target.checked)}
                  className="mt-0.5 rounded border-slate-600 bg-navy-950 text-cyan-500"
                />
                <span className="text-xs text-slate-300">
                  <strong className="text-white block">Allow DEMO DATA fallback</strong>
                  When external AI/OSINT API keys are unconfigured, use clearly labeled simulated adapters instead of marking modules unavailable.
                </span>
              </label>

              <Button type="submit" size="lg" className="w-full" disabled={submitting || !file}>
                {submitting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" /> Uploading...
                  </>
                ) : (
                  <>
                    <Upload className="h-4 w-4" /> Start Verification
                  </>
                )}
              </Button>
            </CardContent>
          </Card>

          <Card className="p-4 border-cyan-500/20">
            <div className="flex items-start gap-2.5 text-xs text-slate-400">
              <ShieldCheck className="h-4 w-4 text-cyan-400 shrink-0 mt-0.5" />
              <p>
                Uploaded images are validated strictly as image headers, stored privately under UUID keys,
                and never executed or published.
              </p>
            </div>
          </Card>
        </div>
      </form>
    </DashboardLayout>
  );
}

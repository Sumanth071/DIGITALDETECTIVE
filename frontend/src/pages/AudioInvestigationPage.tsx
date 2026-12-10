import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { CheckCircle2, Loader2, Mic, ShieldCheck, Sparkles, Upload, X } from "lucide-react";
import { DashboardLayout } from "@/components/layout/DashboardLayout";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Input, Textarea } from "@/components/ui/primitives";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";
import { api } from "@/lib/api";
import { formatBytes } from "@/lib/utils";

const ALLOWED_EXTS = ["wav", "mp3", "ogg", "m4a", "flac", "aac"];
const MAX_SIZE_BYTES = 50 * 1024 * 1024;

const SAMPLE_AUDIO = [
  {
    id: "audio-natural",
    label: "Natural Voice Recording (WAV)",
    tag: "Organic Acoustics",
    badgeVariant: "success" as const,
    url: "/samples/sample_audio_natural.wav",
    filename: "sample_audio_natural.wav",
    title: "Natural Microphone Audio Check",
    context: "Recorded outdoors with natural room/background acoustics.",
    description: "Uncompressed WAV sample containing natural ambient noise floor and varied frequency energy.",
  },
  {
    id: "audio-synthetic",
    label: "Synthetic TTS Voice (WAV)",
    tag: "AI Voice Signature",
    badgeVariant: "danger" as const,
    url: "/samples/sample_audio_synthetic.wav",
    filename: "sample_audio_synthetic.wav",
    title: "Suspected Voice Clone Check",
    context: "Claimed to be an unedited live phone call recording.",
    description: "Contains ElevenLabs metadata tag, sharp digital-zero silence gaps, and upper-band cutoff.",
  },
];

export function AudioInvestigationPage() {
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
      setError("Unsupported audio format. Please upload WAV, MP3, OGG, M4A, FLAC, or AAC.");
      return;
    }
    if (candidate.size > MAX_SIZE_BYTES) {
      setError("Audio file exceeds the 50 MB upload limit.");
      return;
    }
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(candidate);
    setPreviewUrl(URL.createObjectURL(candidate));
    if (customTitle) setTitle(customTitle);
    else if (!title) setTitle(`Audio Verification: ${candidate.name}`);
  };

  const loadSample = async (sample: (typeof SAMPLE_AUDIO)[number]) => {
    setLoadingSample(sample.id);
    setError(null);
    try {
      const res = await fetch(sample.url);
      if (!res.ok) throw new Error("Unable to load sample audio.");
      const blob = await res.blob();
      const loaded = new File([blob], sample.filename, { type: "audio/wav" });
      setActiveSampleId(sample.id);
      selectFile(loaded, sample.title);
      setContext(sample.context);
      toast({ type: "info", title: "Sample Audio Loaded", description: `${sample.label} ready.` });
    } catch (err: any) {
      setError(err.message || "Failed to load sample audio.");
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
      setError("Please upload or choose a sample audio file first.");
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

      const res = await api.analyzeAudio(formData);
      toast({ type: "success", title: "Audio Pipeline Started", description: "Analyzing waveform acoustics, silence gaps, and metadata." });
      navigate(`/investigations/${res.investigation_id}/progress`);
    } catch (err: any) {
      setError(err.message || "Failed to start audio verification.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <DashboardLayout
      title="Audio & Voice Deepfake Verification"
      subtitle="Analyze WAV, MP3, OGG, M4A, FLAC, or AAC recordings for synthetic voice patterns, digital silence, and editing splices"
    >
      <Card className="mb-6">
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center gap-2 text-base">
            <Sparkles className="h-4 w-4 text-pink-600" />
            Try Sample Audio Clips
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {SAMPLE_AUDIO.map((sample) => {
              const selected = activeSampleId === sample.id;
              return (
                <button
                  key={sample.id}
                  type="button"
                  onClick={() => loadSample(sample)}
                  className={`text-left rounded-2xl border p-4 transition-all bg-white ${
                    selected
                      ? "border-pink-400 ring-2 ring-pink-200 shadow-md"
                      : "border-violet-100 hover:border-pink-300"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2 mb-2">
                    <Badge variant={sample.badgeVariant}>{sample.tag}</Badge>
                    {selected && <CheckCircle2 className="h-4 w-4 text-pink-600" />}
                    {loadingSample === sample.id && <Loader2 className="h-4 w-4 animate-spin text-pink-600" />}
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
            <CardTitle>1. Upload Audio Recording</CardTitle>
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
                    ? "border-pink-500 bg-pink-50"
                    : "border-violet-200 bg-violet-50/40 hover:border-pink-400"
                }`}
              >
                <Mic className="h-12 w-12 text-pink-600 mx-auto mb-3" />
                <p className="text-sm font-bold text-[#1E1B4B]">
                  Drag and drop an audio file here, or click to browse
                </p>
                <p className="text-xs text-slate-500 mt-1">
                  Supported: WAV, MP3, OGG, M4A, FLAC, AAC • Max size: 50 MB
                </p>
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".wav,.mp3,.ogg,.m4a,.flac,.aac,audio/*"
                  className="hidden"
                  onChange={(e) => {
                    setActiveSampleId(null);
                    if (e.target.files?.[0]) selectFile(e.target.files[0]);
                  }}
                />
              </div>
            ) : (
              <div className="rounded-2xl border border-pink-200 bg-pink-50/40 p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-[#1E1B4B] truncate">{file.name}</p>
                    <p className="text-xs text-slate-500 font-mono">{formatBytes(file.size)}</p>
                  </div>
                  <Button type="button" variant="ghost" size="sm" onClick={clearFile}>
                    <X className="h-4 w-4" /> Remove
                  </Button>
                </div>
                {previewUrl && <audio src={previewUrl} controls className="w-full" />}
              </div>
            )}

            <div className="space-y-4 pt-2">
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-700">Case Title</label>
                <Input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="e.g., Voice Note Authenticity Check" />
              </div>
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-700">Source Link (Optional)</label>
                <Input type="url" value={sourceUrl} onChange={(e) => setSourceUrl(e.target.value)} placeholder="https://example.com/audio-post" />
              </div>
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-700">Who Is Claimed to Be Speaking / Context (Optional)</label>
                <Textarea
                  value={context}
                  onChange={(e) => setContext(e.target.value)}
                  placeholder="Describe who is speaking or what claim accompanies this recording..."
                />
              </div>
            </div>
          </CardContent>
        </Card>

        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>2. Audio Forensic Checks</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <ol className="space-y-2.5 text-xs text-slate-600">
                <li className="flex gap-2.5"><span className="font-mono font-bold text-pink-600">01</span><span>Waveform silence-floor &amp; room-noise analysis</span></li>
                <li className="flex gap-2.5"><span className="font-mono font-bold text-pink-600">02</span><span>High-frequency spectrum &amp; zero-crossing cadence check</span></li>
                <li className="flex gap-2.5"><span className="font-mono font-bold text-pink-600">03</span><span>Abrupt cut/splice discontinuity detection</span></li>
                <li className="flex gap-2.5"><span className="font-mono font-bold text-pink-600">04</span><span>AI voice synthesis tag &amp; Whisper speech check</span></li>
                <li className="flex gap-2.5"><span className="font-mono font-bold text-pink-600">05</span><span>Plain-English voice authenticity summary</span></li>
              </ol>

              <Button type="submit" size="lg" className="w-full" disabled={submitting || !file}>
                {submitting ? <><Loader2 className="h-4 w-4 animate-spin" /> Analyzing...</> : <><Upload className="h-4 w-4" /> Analyze Audio</>}
              </Button>
            </CardContent>
          </Card>

          <Card className="p-4 bg-violet-50/50 border-violet-200/70">
            <div className="flex items-start gap-2.5 text-xs text-violet-900">
              <ShieldCheck className="h-4 w-4 text-violet-600 shrink-0 mt-0.5" />
              <p>Tip: Uncompressed WAV files give the most accurate waveform and high-frequency forensics.</p>
            </div>
          </Card>
        </div>
      </form>
    </DashboardLayout>
  );
}

import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { FileText, Globe, Loader2, Sparkles } from "lucide-react";
import { DashboardLayout } from "@/components/layout/DashboardLayout";
import { Button, Card, CardContent, CardHeader, CardTitle, Input, Textarea } from "@/components/ui/primitives";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";
import { api } from "@/lib/api";

const SAMPLE_CLAIMS = [
  {
    label: "Sensational Health Claim",
    title: "Viral Social Post: Miracle Cure Claim",
    text: "BREAKING: Scientists secretly banned a 100% proven miracle cure discovered last week that eliminates all viral infections in 24 hours. Share before deleted!",
  },
  {
    label: "News Event Statement",
    title: "Urban Transit Infrastructure Statement",
    text: "City transit authorities announced a 14% expansion in electric bus fleet capacity across metro corridors in 2025, citing municipal budget records and regional air-quality benchmarks.",
  },
];

export function TextInvestigationPage() {
  const { user } = useAuth();
  const { toast } = useToast();
  const navigate = useNavigate();

  const [title, setTitle] = useState("");
  const [text, setText] = useState("");
  const [articleUrl, setArticleUrl] = useState("");
  const [context, setContext] = useState("");
  const [useDemoFallback, setUseDemoFallback] = useState(user?.preferred_demo_mode ?? true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!text.trim() && !articleUrl.trim()) {
      setError("Please paste text or provide an article URL to investigate.");
      return;
    }
    setError(null);
    setSubmitting(true);
    try {
      const res = await api.analyzeText({
        title: title.trim() || undefined,
        text: text.trim() || undefined,
        article_url: articleUrl.trim() || undefined,
        context: context.trim() || undefined,
        use_demo_fallback: useDemoFallback,
      });
      toast({
        type: "success",
        title: "Text Analysis Started",
        description: "Extracting claims, discovering sources, and evaluating AI patterns.",
      });
      navigate(`/investigations/${res.investigation_id}/progress`);
    } catch (err: any) {
      setError(err.message || "Failed to start text analysis.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <DashboardLayout
      title="Text & Claim Verification"
      subtitle="Analyze social media posts, news statements, or article URLs for factual claims, contradictions, and AI-text patterns"
    >
      <form onSubmit={handleSubmit} className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2">
          <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2">
            <CardTitle>Submit Text or Article URL</CardTitle>
            <div className="flex flex-wrap gap-2">
              {SAMPLE_CLAIMS.map((sample) => (
                <Button
                  key={sample.label}
                  type="button"
                  size="sm"
                  variant="secondary"
                  onClick={() => {
                    setTitle(sample.title);
                    setText(sample.text);
                  }}
                >
                  Load: {sample.label}
                </Button>
              ))}
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            {error && (
              <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-xs text-rose-300">
                {error}
              </div>
            )}

            <div className="space-y-1.5">
              <label className="text-xs font-medium text-slate-300">Investigation Title (Optional)</label>
              <Input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Claim Check: Municipal Budget Announcement"
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-medium text-slate-300">Article URL (Optional)</label>
              <div className="relative">
                <Globe className="h-4 w-4 text-slate-500 absolute left-3 top-3" />
                <Input
                  type="url"
                  value={articleUrl}
                  onChange={(e) => setArticleUrl(e.target.value)}
                  placeholder="https://example.org/news-article"
                  className="pl-9"
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-medium text-slate-300">
                Text / Social Media Claim / News Statement
              </label>
              <Textarea
                rows={7}
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder="Paste the claim, article excerpt, or social media post here..."
              />
              <p className="text-[11px] text-slate-400">
                {text.trim() ? `${text.trim().split(/\s+/).length} words` : "0 words"}
              </p>
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-medium text-slate-300">Additional Context (Optional)</label>
              <Input
                value={context}
                onChange={(e) => setContext(e.target.value)}
                placeholder="Where did you encounter this text or who shared it?"
              />
            </div>
          </CardContent>
        </Card>

        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Verification Modules</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <ul className="space-y-2.5 text-xs text-slate-300">
                <li className="flex items-start gap-2">
                  <Sparkles className="h-4 w-4 text-cyan-400 shrink-0 mt-0.5" />
                  <span>Probabilistic AI-Text Detection (never treated as definitive authorship proof)</span>
                </li>
                <li className="flex items-start gap-2">
                  <FileText className="h-4 w-4 text-blue-400 shrink-0 mt-0.5" />
                  <span>Atomic Verifiable Claim Extraction</span>
                </li>
                <li className="flex items-start gap-2">
                  <Globe className="h-4 w-4 text-teal-400 shrink-0 mt-0.5" />
                  <span>OSINT Web Source Discovery &amp; Contradiction Check</span>
                </li>
              </ul>

              <label className="flex items-start gap-2.5 rounded-xl border border-slate-800 bg-navy-900/70 p-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={useDemoFallback}
                  onChange={(e) => setUseDemoFallback(e.target.checked)}
                  className="mt-0.5 rounded border-slate-600 bg-navy-950 text-cyan-500"
                />
                <span className="text-xs text-slate-300">
                  <strong className="text-white block">Allow DEMO DATA fallback</strong>
                  Simulate external search/AI detectors with explicit DEMO DATA badges if API keys are missing.
                </span>
              </label>

              <Button type="submit" size="lg" className="w-full" disabled={submitting}>
                {submitting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" /> Submitting...
                  </>
                ) : (
                  "Run Text Investigation"
                )}
              </Button>
            </CardContent>
          </Card>
        </div>
      </form>
    </DashboardLayout>
  );
}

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
      setError("Please paste text or provide an article URL to check.");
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
        title: "Text Verification Started",
        description: "Extracting claims, checking sources, and analyzing writing style.",
      });
      navigate(`/investigations/${res.investigation_id}/progress`);
    } catch (err: any) {
      setError(err.message || "Failed to start text verification.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <DashboardLayout
      title="Text & Claim Verification"
      subtitle="Paste a social media post, news statement, or article link to extract claims, check sources, and evaluate AI writing patterns"
    >
      <form onSubmit={handleSubmit} className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2">
          <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2">
            <CardTitle>Submit Text or Article Link</CardTitle>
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
                  Try: {sample.label}
                </Button>
              ))}
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            {error && (
              <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700 font-medium">
                {error}
              </div>
            )}

            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-700">Case Title (Optional)</label>
              <Input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Fact Check: Municipal Budget Statement"
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-700">Article URL (Optional)</label>
              <div className="relative">
                <Globe className="h-4 w-4 text-violet-400 absolute left-3.5 top-3" />
                <Input
                  type="url"
                  value={articleUrl}
                  onChange={(e) => setArticleUrl(e.target.value)}
                  placeholder="https://example.org/news-article"
                  className="pl-10"
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-700">
                Text / Social Media Post / News Claim
              </label>
              <Textarea
                rows={7}
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder="Paste the claim, article excerpt, or message here..."
              />
              <p className="text-[11px] text-slate-500">
                {text.trim() ? `${text.trim().split(/\s+/).length} words` : "0 words"}
              </p>
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-700">Additional Context (Optional)</label>
              <Input
                value={context}
                onChange={(e) => setContext(e.target.value)}
                placeholder="Where did you see this post or who shared it?"
              />
            </div>
          </CardContent>
        </Card>

        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Verification Steps</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <ul className="space-y-2.5 text-xs text-slate-600">
                <li className="flex items-start gap-2">
                  <Sparkles className="h-4 w-4 text-violet-600 shrink-0 mt-0.5" />
                  <span>Quantitative writing-style &amp; AI-text pattern check</span>
                </li>
                <li className="flex items-start gap-2">
                  <FileText className="h-4 w-4 text-teal-600 shrink-0 mt-0.5" />
                  <span>Break text into specific factual claims</span>
                </li>
                <li className="flex items-start gap-2">
                  <Globe className="h-4 w-4 text-amber-600 shrink-0 mt-0.5" />
                  <span>Public OSINT &amp; web reference lookup</span>
                </li>
              </ul>

              <label className="flex items-start gap-2.5 rounded-xl border border-violet-100 bg-violet-50/50 p-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={useDemoFallback}
                  onChange={(e) => setUseDemoFallback(e.target.checked)}
                  className="mt-0.5 rounded border-violet-300 text-violet-600"
                />
                <span className="text-xs text-slate-600">
                  <strong className="text-[#1E1B4B] block">Allow fallback if search keys are off</strong>
                  Uses local stylometry and public Wikipedia OSINT checks when paid search keys are absent.
                </span>
              </label>

              <Button type="submit" size="lg" className="w-full" disabled={submitting}>
                {submitting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" /> Checking...
                  </>
                ) : (
                  "Analyze Text"
                )}
              </Button>
            </CardContent>
          </Card>
        </div>
      </form>
    </DashboardLayout>
  );
}

import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { CheckCircle2, Loader2, Lock, Mail, Sparkles } from "lucide-react";
import { BrandLogo } from "@/components/BrandLogo";
import { Button, Card, CardContent, CardHeader, CardTitle, Input } from "@/components/ui/primitives";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";
import { PROJECT_FULL_TITLE } from "@/lib/constants";

export function LoginPage() {
  const { login, register } = useAuth();
  const { toast } = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const fromPath = (location.state as any)?.from?.pathname || "/dashboard";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [demoLoading, setDemoLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(email.trim(), password);
      toast({ type: "success", title: "Signed In", description: "Welcome back to GeoTraceAI." });
      navigate(fromPath, { replace: true });
    } catch (err: any) {
      setError(err.message || "Unable to sign in.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleQuickDemo = async () => {
    setError(null);
    setDemoLoading(true);
    const demoEmail = "demo@geotraceai.org";
    const demoPass = "DemoPass2026!";
    try {
      try {
        await login(demoEmail, demoPass);
      } catch {
        await register({
          email: demoEmail,
          full_name: "Demo Investigator",
          password: demoPass,
          organization: "GeoTraceAI Verification Lab",
        });
      }
      toast({
        type: "success",
        title: "Demo Session Active",
        description: "Signed in as Demo Investigator.",
      });
      navigate("/dashboard", { replace: true });
    } catch (err: any) {
      setError(err.message || "Unable to start demo session.");
    } finally {
      setDemoLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center px-4 py-10">
      <div className="w-full max-w-5xl grid grid-cols-1 lg:grid-cols-12 gap-6 items-stretch">
        {/* Left Project Branding Panel */}
        <div className="lg:col-span-6 rounded-3xl bg-gradient-to-br from-violet-700 via-purple-700 to-teal-700 p-8 sm:p-10 text-white flex flex-col justify-between shadow-soft-lg">
          <div className="space-y-6">
            <div className="inline-flex items-center gap-2 rounded-full bg-white/15 backdrop-blur-sm px-3.5 py-1 text-xs font-semibold text-teal-100">
              OSINT &amp; Deepfake Verification Suite
            </div>
            <h1 className="text-2xl sm:text-3xl font-display font-extrabold leading-snug">
              {PROJECT_FULL_TITLE}
            </h1>
            <p className="text-sm text-violet-100 leading-relaxed">
              Sign in to analyze images, videos, audio clips, and news claims with clear,
              easy-to-understand reports and downloadable PDF dossiers.
            </p>
          </div>

          <div className="mt-8 space-y-3 text-xs text-violet-100">
            {[
              "Image Geolocation & EXIF/ELA Pixel Forensics",
              "Video Container & Audio Voice Deepfake Analysis",
              "Image-Text Consistency & Out-of-Context Detection",
              "Unified Evidence Synthesis with Confidence Scoring",
            ].map((item) => (
              <div key={item} className="flex items-center gap-2.5">
                <CheckCircle2 className="h-4 w-4 text-teal-300 shrink-0" />
                <span>{item}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Right Sign-In Card */}
        <Card className="lg:col-span-6 p-2 sm:p-4 flex flex-col justify-center">
          <CardHeader className="pb-4">
            <div className="mb-3">
              <BrandLogo size="md" to="/" />
            </div>
            <CardTitle className="text-2xl text-[#1E1B4B]">Sign In to Your Workspace</CardTitle>
            <p className="text-xs text-slate-500">
              Access your verification dashboard, multimodal tools, and saved PDF reports.
            </p>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-4">
              {error && (
                <div className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-700 font-medium">
                  {error}
                </div>
              )}

              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-700">Email Address</label>
                <div className="relative">
                  <Mail className="h-4 w-4 text-violet-400 absolute left-3.5 top-3" />
                  <Input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="investigator@example.org"
                    className="pl-10"
                  />
                </div>
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-700">Password</label>
                <div className="relative">
                  <Lock className="h-4 w-4 text-violet-400 absolute left-3.5 top-3" />
                  <Input
                    type="password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••"
                    className="pl-10"
                  />
                </div>
              </div>

              <Button type="submit" className="w-full" disabled={submitting || demoLoading}>
                {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : "Sign In"}
              </Button>
            </form>

            <div className="relative my-5">
              <div className="absolute inset-0 flex items-center">
                <span className="w-full border-t border-violet-100" />
              </div>
              <div className="relative flex justify-center text-[11px] uppercase">
                <span className="bg-white px-2.5 text-slate-400 font-semibold">Quick Access</span>
              </div>
            </div>

            <Button
              type="button"
              variant="secondary"
              className="w-full"
              onClick={handleQuickDemo}
              disabled={demoLoading || submitting}
            >
              {demoLoading ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <>
                  <Sparkles className="h-4 w-4 text-violet-600" />
                  1-Click Quick Demo Sign-In
                </>
              )}
            </Button>

            <p className="mt-5 text-center text-xs text-slate-500">
              New to GeoTraceAI?{" "}
              <Link to="/register" className="text-violet-700 hover:underline font-semibold">
                Create an account
              </Link>
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

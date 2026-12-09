import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Loader2, Lock, Mail, Sparkles } from "lucide-react";
import { BrandLogo } from "@/components/BrandLogo";
import { Button, Card, CardContent, CardHeader, CardTitle, Input } from "@/components/ui/primitives";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";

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
      toast({ type: "success", title: "Authenticated", description: "Welcome back to Digital Detective." });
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
    const demoEmail = "demo@digitaldetective.local";
    const demoPass = "DemoPass2026!";
    try {
      try {
        await login(demoEmail, demoPass);
      } catch {
        await register({
          email: demoEmail,
          full_name: "Demo Investigator",
          password: demoPass,
          organization: "Digital Detective Demo Lab",
        });
      }
      toast({
        type: "success",
        title: "Quick Demo Session Active",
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
    <div className="min-h-screen bg-navy-950 cyber-grid flex flex-col items-center justify-center px-4 py-12">
      <div className="mb-8">
        <BrandLogo size="lg" to="/" />
      </div>
      <Card className="w-full max-w-md border-cyan-500/20">
        <CardHeader className="pb-4">
          <CardTitle className="text-xl text-white">Investigator Sign In</CardTitle>
          <p className="text-xs text-slate-400">
            Access your private OSINT verification workspace and investigation history.
          </p>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            {error && (
              <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
                {error}
              </div>
            )}

            <div className="space-y-1.5">
              <label className="text-xs font-medium text-slate-300">Email Address</label>
              <div className="relative">
                <Mail className="h-4 w-4 text-slate-500 absolute left-3 top-3" />
                <Input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="investigator@example.org"
                  className="pl-9"
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-medium text-slate-300">Password</label>
              <div className="relative">
                <Lock className="h-4 w-4 text-slate-500 absolute left-3 top-3" />
                <Input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="pl-9"
                />
              </div>
            </div>

            <Button type="submit" className="w-full" disabled={submitting || demoLoading}>
              {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : "Sign In"}
            </Button>
          </form>

          <div className="relative my-5">
            <div className="absolute inset-0 flex items-center">
              <span className="w-full border-t border-slate-800" />
            </div>
            <div className="relative flex justify-center text-[11px] uppercase">
              <span className="bg-navy-900 px-2 text-slate-500 font-mono">Or instant presentation mode</span>
            </div>
          </div>

          <Button
            type="button"
            variant="outline"
            className="w-full"
            onClick={handleQuickDemo}
            disabled={demoLoading || submitting}
          >
            {demoLoading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <>
                <Sparkles className="h-4 w-4" />
                1-Click Quick Demo Sign-In
              </>
            )}
          </Button>

          <p className="mt-5 text-center text-xs text-slate-400">
            New to Digital Detective?{" "}
            <Link to="/register" className="text-cyan-400 hover:underline font-medium">
              Create an investigator account
            </Link>
          </p>
        </CardContent>
      </Card>
    </div>
  );
}

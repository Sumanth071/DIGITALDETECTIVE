import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Building2, CheckCircle2, Loader2, Lock, Mail, User as UserIcon } from "lucide-react";
import { BrandLogo } from "@/components/BrandLogo";
import { Button, Card, CardContent, CardHeader, CardTitle, Input } from "@/components/ui/primitives";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";
import { PROJECT_FULL_TITLE } from "@/lib/constants";

export function RegisterPage() {
  const { register } = useAuth();
  const { toast } = useToast();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const nextPath = searchParams.get("next") || "/dashboard";

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [organization, setOrganization] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    if (password.length < 8 || !/[a-zA-Z]/.test(password) || !/\d/.test(password)) {
      setError("Password must be at least 8 characters and include both a letter and a number.");
      return;
    }

    setSubmitting(true);
    try {
      await register({
        email: email.trim(),
        full_name: fullName.trim(),
        password,
        organization: organization.trim() || undefined,
      });
      toast({ type: "success", title: "Account Created", description: "Welcome to GeoTraceAI." });
      navigate(nextPath, { replace: true });
    } catch (err: any) {
      setError(err.message || "Registration failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center px-4 py-10">
      <div className="w-full max-w-5xl grid grid-cols-1 lg:grid-cols-12 gap-6 items-stretch">
        <div className="lg:col-span-5 rounded-3xl bg-gradient-to-br from-violet-700 via-purple-700 to-teal-700 p-8 text-white flex flex-col justify-between shadow-soft-lg">
          <div className="space-y-5">
            <div className="inline-flex items-center gap-2 rounded-full bg-white/15 px-3 py-1 text-xs font-semibold text-teal-100">
              Create Private Workspace
            </div>
            <h1 className="text-2xl font-display font-extrabold leading-snug">
              {PROJECT_FULL_TITLE}
            </h1>
            <p className="text-sm text-violet-100 leading-relaxed">
              Every uploaded file is stored privately under your account and analyzed across multiple OSINT &amp; forensic checks.
            </p>
          </div>
          <div className="mt-8 space-y-2.5 text-xs text-violet-100">
            {[
              "Image, Video, Audio & Text verification",
              "Plain-English results anyone can read",
              "Professional PDF report export",
            ].map((item) => (
              <div key={item} className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-teal-300 shrink-0" />
                <span>{item}</span>
              </div>
            ))}
          </div>
        </div>

        <Card className="lg:col-span-7 p-2 sm:p-4">
          <CardHeader className="pb-4">
            <div className="mb-3">
              <BrandLogo size="md" to="/" />
            </div>
            <CardTitle className="text-2xl text-[#1E1B4B]">Create Investigator Account</CardTitle>
            <p className="text-xs text-slate-500">
              Register to run multimodal verification pipelines and save PDF reports.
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
                <label className="text-xs font-semibold text-slate-700">Full Name</label>
                <div className="relative">
                  <UserIcon className="h-4 w-4 text-violet-400 absolute left-3.5 top-3" />
                  <Input
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Alex Mercer"
                    className="pl-10"
                  />
                </div>
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-700">Email Address</label>
                <div className="relative">
                  <Mail className="h-4 w-4 text-violet-400 absolute left-3.5 top-3" />
                  <Input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="alex@organization.org"
                    className="pl-10"
                  />
                </div>
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-700">Organization (Optional)</label>
                <div className="relative">
                  <Building2 className="h-4 w-4 text-violet-400 absolute left-3.5 top-3" />
                  <Input
                    value={organization}
                    onChange={(e) => setOrganization(e.target.value)}
                    placeholder="University / Research Lab / Newsroom"
                    className="pl-10"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div className="space-y-1.5">
                  <label className="text-xs font-semibold text-slate-700">Password</label>
                  <div className="relative">
                    <Lock className="h-4 w-4 text-violet-400 absolute left-3.5 top-3" />
                    <Input
                      type="password"
                      required
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="8+ chars, A-z & 0-9"
                      className="pl-10"
                    />
                  </div>
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs font-semibold text-slate-700">Confirm Password</label>
                  <div className="relative">
                    <Lock className="h-4 w-4 text-violet-400 absolute left-3.5 top-3" />
                    <Input
                      type="password"
                      required
                      value={confirmPassword}
                      onChange={(e) => setConfirmPassword(e.target.value)}
                      placeholder="Repeat password"
                      className="pl-10"
                    />
                  </div>
                </div>
              </div>

              <Button type="submit" className="w-full" disabled={submitting}>
                {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : "Register & Enter Dashboard"}
              </Button>
            </form>

            <p className="mt-5 text-center text-xs text-slate-500">
              Already have an account?{" "}
              <Link to="/login" className="text-violet-700 hover:underline font-semibold">
                Sign in
              </Link>
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

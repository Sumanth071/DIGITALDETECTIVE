import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import {
  ArrowRight,
  BrainCircuit,
  Camera,
  CheckCircle2,
  FileText,
  Globe2,
  Image as ImageIcon,
  Loader2,
  Lock,
  MapPin,
  Mic,
  SearchCheck,
  ShieldCheck,
  Sparkles,
  Video,
} from "lucide-react";
import { BrandLogo } from "@/components/BrandLogo";
import { Badge, Button, Card, CardContent } from "@/components/ui/primitives";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";
import { PROJECT_FULL_TITLE } from "@/lib/constants";

const MODALITY_TABS = [
  {
    id: "image",
    label: "Image Verification",
    icon: ImageIcon,
    color: "bg-violet-50 text-violet-700 border-violet-200",
    headline: "Check camera tags, spot AI artwork, and pinpoint real locations",
    points: [
      "Inspects hidden EXIF camera details, editing software tags, and compression anomalies (ELA).",
      "Cross-checks captions against dates, GPS coordinates, and webpage metadata to catch out-of-context photos.",
      "Maps verified GPS locations cleanly on OpenStreetMap without ever guessing coordinates.",
    ],
  },
  {
    id: "video",
    label: "Video Forensics",
    icon: Video,
    color: "bg-teal-50 text-teal-700 border-teal-200",
    headline: "Inspect video containers, timestamps, re-encoding, and AI video tags",
    points: [
      "Parses MP4, MOV, WebM, and AVI headers for resolution, codecs, and recording timestamps.",
      "Detects QuickTime GPS coordinates embedded by smartphones and AI video generator signatures.",
      "Flags track timestamp mismatches and re-encoding software used in manipulated clips.",
    ],
  },
  {
    id: "audio",
    label: "Audio & Voice Deepfake",
    icon: Mic,
    color: "bg-rose-50 text-rose-700 border-rose-200",
    headline: "Detect synthetic speech, unnatural digital silence, and spliced clips",
    points: [
      "Analyzes waveform energy, zero-crossing cadence, and high-frequency roll-off in WAV recordings.",
      "Spots pure digital-zero gaps (no natural room background) common in AI voice cloning.",
      "Reads ID3/RIFF encoder tags and transcribes speech via Whisper when OpenAI is configured.",
    ],
  },
  {
    id: "text",
    label: "Text & Claim Check",
    icon: FileText,
    color: "bg-amber-50 text-amber-800 border-amber-200",
    headline: "Break down claims, inspect writing style, and verify linked articles",
    points: [
      "Runs quantitative stylometry (sentence burstiness, vocabulary variety, AI cliché patterns).",
      "Extracts individual factual claims and checks them against public OSINT & web sources.",
      "Flags sensationalist clickbait and summarizes findings in plain English anyone can read.",
    ],
  },
];

const SAMPLE_SHOWCASE = [
  {
    title: "Historic Square Street Photo",
    subtitle: "Camera EXIF + GPS Mapping",
    image: "/samples/sample_landmark_street.jpg",
    badge: "Real GPS Found",
    badgeVariant: "success" as const,
    detail: "Extracts Canon EOS R6 camera details and plots Prague GPS coordinates (50.086° N, 14.418° E).",
  },
  {
    title: "Harbor Storm Photojournalism",
    subtitle: "Out-of-Context Check",
    image: "/samples/sample_harbor_storm.jpg",
    badge: "Context Mismatch",
    badgeVariant: "warning" as const,
    detail: "Shows how an older real photo shared with a breaking 2026 caption is flagged as misleading context.",
  },
  {
    title: "Neon Metropolis Canal",
    subtitle: "AI Image Detection",
    image: "/samples/sample_ai_city.png",
    badge: "AI Signature Found",
    badgeVariant: "danger" as const,
    detail: "Reads embedded Stable Diffusion XL creation tags and pixel uniformity patterns.",
  },
];

export function LandingPage() {
  const { user, login, register } = useAuth();
  const { toast } = useToast();
  const navigate = useNavigate();
  const [demoLoading, setDemoLoading] = useState(false);
  const [activeTab, setActiveTab] = useState("image");

  const currentModality = MODALITY_TABS.find((t) => t.id === activeTab) || MODALITY_TABS[0];

  const handleQuickDemo = async () => {
    if (user) {
      navigate("/dashboard");
      return;
    }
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
        title: "Welcome to GeoTraceAI",
        description: "Signed in to the interactive workspace.",
      });
      navigate("/dashboard");
    } catch (err: any) {
      toast({ type: "error", title: "Demo Launch Failed", description: err.message });
    } finally {
      setDemoLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col">
      {/* Top Navbar */}
      <header className="sticky top-0 z-40 border-b border-violet-100 bg-white/85 backdrop-blur-xl">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 sm:px-8 py-3.5">
          <BrandLogo to="/" />
          <nav className="hidden md:flex items-center gap-7 text-sm font-medium text-slate-600">
            <a href="#modalities" className="hover:text-violet-700 transition-colors">
              4 Input Modes
            </a>
            <a href="#samples" className="hover:text-violet-700 transition-colors">
              Sample Cases
            </a>
            <a href="#how-it-works" className="hover:text-violet-700 transition-colors">
              How It Works
            </a>
            <a href="#responsible-ai" className="hover:text-violet-700 transition-colors">
              Responsible AI
            </a>
          </nav>
          <div className="flex items-center gap-2.5">
            {user ? (
              <Link to="/dashboard">
                <Button>
                  Open Dashboard <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
            ) : (
              <>
                <Link to="/login">
                  <Button variant="ghost" size="sm">
                    Sign In
                  </Button>
                </Link>
                <Link to="/register">
                  <Button size="sm">Create Account</Button>
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="py-12 sm:py-16 px-4 sm:px-8">
        <div className="mx-auto max-w-7xl grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
          <motion.div
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.45 }}
            className="lg:col-span-7 space-y-5"
          >
            <div className="inline-flex items-center gap-2 rounded-full border border-violet-200 bg-violet-50 px-3.5 py-1.5 text-xs font-semibold text-violet-800">
              <ShieldCheck className="h-4 w-4 text-teal-600" />
              <span>Multimodal OSINT, Geolocation &amp; Deepfake Verification</span>
            </div>

            <h1 className="text-3xl sm:text-4xl lg:text-[42px] font-display font-extrabold tracking-tight text-[#1E1B4B] leading-[1.15]">
              {PROJECT_FULL_TITLE}
            </h1>

            <p className="max-w-2xl text-base text-slate-600 leading-relaxed">
              Verify images, videos, audio clips, and news claims in one clear workspace. GeoTraceAI combines
              file forensics, geolocation clues, caption-consistency checks, and AI deepfake detection—then
              explains every result in plain English anyone can understand.
            </p>

            <div className="flex flex-wrap items-center gap-3 pt-1">
              <Button size="lg" onClick={handleQuickDemo} disabled={demoLoading}>
                {demoLoading ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Sparkles className="h-4 w-4" />
                )}
                {user ? "Open Dashboard" : "Launch Interactive Workspace"}
              </Button>
              <Link to={user ? "/investigate/image" : "/login"}>
                <Button size="lg" variant="outline">
                  <ImageIcon className="h-4 w-4 text-violet-600" />
                  Verify Media Now
                </Button>
              </Link>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-4 border-t border-violet-100">
              {[
                { label: "4 Media Types", sub: "Image, Video, Audio, Text" },
                { label: "Plain English", sub: "Clear non-technical reports" },
                { label: "Zero Guessing", sub: "Real evidence & honesty" },
                { label: "PDF Dossier", sub: "1-click exportable report" },
              ].map((stat) => (
                <div key={stat.label} className="rounded-xl bg-white/80 border border-violet-100 p-3">
                  <p className="text-sm font-display font-bold text-violet-900">{stat.label}</p>
                  <p className="text-[11px] text-slate-500 mt-0.5">{stat.sub}</p>
                </div>
              ))}
            </div>
          </motion.div>

          {/* Right Inspection Preview Card */}
          <motion.div
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.1 }}
            className="lg:col-span-5"
          >
            <Card className="p-4 border-violet-200/80 shadow-soft-lg">
              <div className="flex items-center justify-between pb-3 text-xs font-medium text-slate-600">
                <span className="inline-flex items-center gap-2 text-violet-800 font-semibold">
                  <span className="h-2 w-2 rounded-full bg-teal-500" />
                  Sample Verification Snapshot
                </span>
                <Badge variant="teal">Plain-English Summary</Badge>
              </div>

              <div className="relative overflow-hidden rounded-xl border border-violet-100">
                <img
                  src="/samples/sample_landmark_street.jpg"
                  alt="Street scene sample analyzed by GeoTraceAI"
                  className="w-full h-60 object-cover"
                />
                <div className="absolute top-3 left-3 flex flex-wrap gap-1.5">
                  <span className="inline-flex items-center gap-1 rounded-full bg-white/95 border border-violet-200 px-2.5 py-1 text-[11px] font-semibold text-violet-900 shadow-sm">
                    <Camera className="h-3 w-3 text-violet-600" />
                    Canon EOS R6
                  </span>
                  <span className="inline-flex items-center gap-1 rounded-full bg-white/95 border border-teal-200 px-2.5 py-1 text-[11px] font-semibold text-teal-800 shadow-sm">
                    <MapPin className="h-3 w-3 text-teal-600" />
                    Prague (50.08°N, 14.41°E)
                  </span>
                </div>
              </div>

              <div className="mt-3.5 rounded-xl bg-emerald-50/80 border border-emerald-200 p-3.5 space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-emerald-900 flex items-center gap-1.5">
                    <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                    Conclusion: Likely Genuine Photograph
                  </span>
                  <span className="text-xs font-semibold text-emerald-800">86/100</span>
                </div>
                <p className="text-xs text-emerald-800 leading-relaxed">
                  Real camera metadata, natural pixel noise, and embedded Prague GPS coordinates all agree with the street scene.
                </p>
              </div>
            </Card>
          </motion.div>
        </div>
      </section>

      {/* Interactive 4-Modality Switcher */}
      <section id="modalities" className="py-12 px-4 sm:px-8">
        <div className="mx-auto max-w-7xl">
          <Card className="p-6 sm:p-8 border-violet-200/70">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-6 border-b border-violet-100">
              <div>
                <p className="text-xs font-bold uppercase tracking-wider text-teal-700">
                  Complete Multimodal Verification
                </p>
                <h2 className="text-2xl font-display font-bold text-[#1E1B4B] mt-1">
                  All Four Content Types Supported
                </h2>
              </div>
              <div className="flex flex-wrap gap-2">
                {MODALITY_TABS.map((tab) => {
                  const Icon = tab.icon;
                  const active = tab.id === activeTab;
                  return (
                    <button
                      key={tab.id}
                      onClick={() => setActiveTab(tab.id)}
                      className={`inline-flex items-center gap-2 rounded-xl px-3.5 py-2 text-xs font-semibold border transition-all ${
                        active
                          ? "bg-gradient-to-r from-violet-600 to-teal-600 text-white border-transparent shadow-sm"
                          : "bg-white text-slate-700 border-violet-200 hover:bg-violet-50"
                      }`}
                    >
                      <Icon className="h-3.5 w-3.5" />
                      {tab.label}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 pt-6 items-center">
              <div className="lg:col-span-7 space-y-4">
                <Badge className={currentModality.color}>{currentModality.label}</Badge>
                <h3 className="text-xl font-display font-bold text-[#1E1B4B]">
                  {currentModality.headline}
                </h3>
                <ul className="space-y-2.5 text-sm text-slate-600">
                  {currentModality.points.map((pt) => (
                    <li key={pt} className="flex items-start gap-2.5">
                      <CheckCircle2 className="h-4 w-4 text-teal-600 shrink-0 mt-0.5" />
                      <span>{pt}</span>
                    </li>
                  ))}
                </ul>
              </div>
              <div className="lg:col-span-5 rounded-2xl bg-gradient-to-br from-violet-50 via-purple-50/70 to-teal-50 border border-violet-100 p-6 space-y-4">
                <p className="text-xs font-bold uppercase tracking-wider text-violet-700">
                  What You Get Every Time
                </p>
                <div className="space-y-2.5 text-xs text-slate-700">
                  <div className="rounded-xl bg-white p-3 border border-violet-100 shadow-sm">
                    <strong className="text-[#1E1B4B] block">1. Clear Genuine vs. AI Answer</strong>
                    No confusing raw decimals without explanation.
                  </div>
                  <div className="rounded-xl bg-white p-3 border border-violet-100 shadow-sm">
                    <strong className="text-[#1E1B4B] block">2. Honest Location Identification</strong>
                    Plots a map pin only when GPS or real clues support it.
                  </div>
                  <div className="rounded-xl bg-white p-3 border border-violet-100 shadow-sm">
                    <strong className="text-[#1E1B4B] block">3. Evidence Synthesis &amp; PDF Report</strong>
                    Supporting evidence, conflicting clues, and confidence score in one report.
                  </div>
                </div>
              </div>
            </div>
          </Card>
        </div>
      </section>

      {/* Sample Cases Gallery */}
      <section id="samples" className="py-12 px-4 sm:px-8">
        <div className="mx-auto max-w-7xl">
          <div className="flex flex-wrap items-end justify-between gap-4 mb-6">
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-violet-700">
                Built-In Verification Samples
              </p>
              <h2 className="text-2xl font-display font-bold text-[#1E1B4B] mt-1">
                Try Realistic Sample Cases Immediately
              </h2>
            </div>
            <Link to={user ? "/investigate/image" : "/login"}>
              <Button variant="outline" size="sm">
                Open Verification Workspace <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {SAMPLE_SHOWCASE.map((item) => (
              <Card key={item.title} className="surface-card-hover overflow-hidden flex flex-col">
                <div className="relative h-48 w-full overflow-hidden bg-violet-50">
                  <img
                    src={item.image}
                    alt={item.title}
                    className="h-full w-full object-cover hover:scale-105 transition-transform duration-500"
                  />
                  <div className="absolute top-3 left-3">
                    <Badge variant={item.badgeVariant}>{item.badge}</Badge>
                  </div>
                </div>
                <CardContent className="p-5 flex-1 flex flex-col justify-between space-y-3">
                  <div>
                    <p className="text-[11px] font-bold uppercase tracking-wider text-teal-700">
                      {item.subtitle}
                    </p>
                    <h3 className="text-base font-display font-bold text-[#1E1B4B] mt-0.5">
                      {item.title}
                    </h3>
                    <p className="text-xs text-slate-600 mt-2 leading-relaxed">{item.detail}</p>
                  </div>
                  <Link
                    to={user ? "/investigate/image" : "/login"}
                    className="inline-flex items-center gap-1.5 text-xs font-semibold text-violet-700 hover:text-violet-900 pt-1"
                  >
                    Test inside GeoTraceAI <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="py-12 px-4 sm:px-8">
        <div className="mx-auto max-w-7xl">
          <div className="mb-8">
            <p className="text-xs font-bold uppercase tracking-wider text-teal-700">Workflow</p>
            <h2 className="text-2xl font-display font-bold text-[#1E1B4B] mt-1">
              How GeoTraceAI Verifies Media
            </h2>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            {[
              {
                step: "01",
                icon: SearchCheck,
                title: "Upload or Paste Content",
                desc: "Choose Image, Video, Audio, or Text and optionally include a caption or webpage link.",
              },
              {
                step: "02",
                icon: Globe2,
                title: "OSINT & Forensic Checks",
                desc: "Inspects metadata, pixel/signal forensics, geolocation tags, and online sources in parallel.",
              },
              {
                step: "03",
                icon: BrainCircuit,
                title: "Evidence Synthesis",
                desc: "Weighs supporting and conflicting evidence—separating out-of-context photos from AI fakes.",
              },
              {
                step: "04",
                icon: FileText,
                title: "Plain-English Report & PDF",
                desc: "Presents clear answers for everyday readers alongside an exportable PDF report.",
              },
            ].map((item) => {
              const Icon = item.icon;
              return (
                <Card key={item.step} className="p-5">
                  <div className="flex items-center justify-between mb-3">
                    <div className="rounded-xl bg-violet-50 border border-violet-100 p-2.5 text-violet-700">
                      <Icon className="h-5 w-5" />
                    </div>
                    <span className="font-mono text-sm font-bold text-violet-400">{item.step}</span>
                  </div>
                  <h3 className="font-display font-bold text-[#1E1B4B] text-base">{item.title}</h3>
                  <p className="mt-1.5 text-xs text-slate-600 leading-relaxed">{item.desc}</p>
                </Card>
              );
            })}
          </div>
        </div>
      </section>

      {/* Responsible AI */}
      <section id="responsible-ai" className="py-12 px-4 sm:px-8">
        <div className="mx-auto max-w-5xl">
          <Card className="p-6 sm:p-8 bg-gradient-to-br from-white via-violet-50/40 to-teal-50/40 border-violet-200">
            <div className="flex flex-col md:flex-row gap-6 items-start">
              <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-violet-100 text-violet-700">
                <Lock className="h-6 w-6" />
              </div>
              <div className="space-y-2">
                <h2 className="text-xl font-display font-bold text-[#1E1B4B]">
                  Transparent &amp; Responsible Verification
                </h2>
                <p className="text-sm text-slate-600 leading-relaxed">
                  GeoTraceAI never invents fake map coordinates or fake search matches. When a photo lacks GPS
                  data or an external search key is unavailable, the system tells you honestly what could and
                  could not be verified.
                </p>
              </div>
            </div>
          </Card>
        </div>
      </section>

      {/* Footer */}
      <footer className="mt-auto border-t border-violet-100 bg-white/90 py-10 px-4 sm:px-8">
        <div className="mx-auto max-w-7xl grid grid-cols-1 md:grid-cols-3 gap-8 text-sm">
          <div className="space-y-3">
            <BrandLogo size="sm" to="/" />
            <p className="text-xs text-slate-600 leading-relaxed">
              <strong className="text-[#1E1B4B] block mb-1">Project Title:</strong>
              {PROJECT_FULL_TITLE}
            </p>
          </div>

          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-violet-700 mb-3">
              Project Team
            </h4>
            <ul className="space-y-1.5 text-xs text-slate-600">
              <li>Swarna Haritha <span className="font-mono text-slate-400">(23481A05N2)</span></li>
              <li>V. Krishna Alekya <span className="font-mono text-slate-400">(23481A05P8)</span></li>
              <li>T. Reethi <span className="font-mono text-slate-400">(23481A05O4)</span></li>
            </ul>
          </div>

          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-violet-700 mb-3">
              Project Guide
            </h4>
            <p className="text-sm font-semibold text-[#1E1B4B]">Mr. P. S. Ganesh Kumar</p>
            <p className="text-xs text-slate-600 mt-0.5">Assistant Professor | M.Tech (Ph.D.)</p>
            <div className="mt-4 flex gap-4 text-xs font-medium text-violet-700">
              <Link to="/login" className="hover:underline">Sign In</Link>
              <Link to="/register" className="hover:underline">Register</Link>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}

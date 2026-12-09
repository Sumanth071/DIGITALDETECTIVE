import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import {
  ArrowRight,
  BrainCircuit,
  Camera,
  Cpu,
  Database,
  Eye,
  FileSearch,
  FileText,
  Globe2,
  Image as ImageIcon,
  Loader2,
  Lock,
  MapPin,
  SearchCheck,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { BrandLogo } from "@/components/BrandLogo";
import { Badge, Button, Card, CardContent } from "@/components/ui/primitives";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";

const SAMPLE_SHOWCASE = [
  {
    title: "Historic Square Street Photo",
    subtitle: "Real EXIF + GPS Telemetry",
    image: "/samples/sample_landmark_street.jpg",
    badge: "Camera EXIF + Map Pin",
    badgeVariant: "success" as const,
    detail: "Demonstrates real Canon EOS R6 EXIF extraction, GPS coordinates (50.086° N, 14.418° E), and visual signage cues.",
  },
  {
    title: "Harbor Storm Photojournalism",
    subtitle: "Context Mismatch Detection",
    image: "/samples/sample_harbor_storm.jpg",
    badge: "Contextually Misleading",
    badgeVariant: "warning" as const,
    detail: "Shows how an authentic archival image reposted with a false breaking caption is flagged as out-of-context—not AI-generated.",
  },
  {
    title: "Synthetic Metropolis Canal",
    subtitle: "AI Generation Forensics",
    image: "/samples/sample_ai_city.png",
    badge: "AI Signature Detected",
    badgeVariant: "danger" as const,
    detail: "Inspects texture symmetry, lighting coherence, and embedded Stable Diffusion XL PNG metadata chunks.",
  },
];

export function LandingPage() {
  const { user, login, register } = useAuth();
  const { toast } = useToast();
  const navigate = useNavigate();
  const [demoLoading, setDemoLoading] = useState(false);

  const handleQuickDemo = async () => {
    if (user) {
      navigate("/dashboard");
      return;
    }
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
      navigate("/dashboard");
    } catch (err: any) {
      toast({ type: "error", title: "Demo Launch Failed", description: err.message });
    } finally {
      setDemoLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-navy-950 cyber-grid text-slate-100 flex flex-col">
      {/* Top Navbar */}
      <header className="sticky top-0 z-40 border-b border-slate-800/80 bg-navy-950/85 backdrop-blur-xl">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 sm:px-8 py-4">
          <BrandLogo to="/" />
          <nav className="hidden md:flex items-center gap-7 text-sm text-slate-300">
            <a href="#how-it-works" className="hover:text-cyan-300 transition-colors">
              How It Works
            </a>
            <a href="#samples" className="hover:text-cyan-300 transition-colors">
              Sample Cases
            </a>
            <a href="#features" className="hover:text-cyan-300 transition-colors">
              Features
            </a>
            <a href="#technology" className="hover:text-cyan-300 transition-colors">
              Technology
            </a>
            <a href="#responsible-ai" className="hover:text-cyan-300 transition-colors">
              Responsible AI
            </a>
          </nav>
          <div className="flex items-center gap-3">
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
                  <Button size="sm">Get Started</Button>
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Split Hero with Realistic Forensic Inspection Showcase */}
      <section className="relative overflow-hidden py-14 sm:py-20 px-4 sm:px-8">
        <div className="pointer-events-none absolute -top-24 left-1/3 h-96 w-[760px] -translate-x-1/2 rounded-full bg-cyan-500/10 blur-[130px]" />
        <div className="mx-auto max-w-7xl relative z-10 grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
            className="lg:col-span-7 text-center lg:text-left"
          >
            <span className="inline-flex items-center gap-2 rounded-full border border-cyan-500/35 bg-cyan-500/10 px-4 py-1.5 text-xs font-mono uppercase tracking-widest text-cyan-300 mb-6">
              <ShieldCheck className="h-4 w-4" />
              Multimodal OSINT &amp; Forensic Intelligence Platform
            </span>
            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-white leading-[1.08]">
              Uncover the Truth Behind{" "}
              <span className="bg-gradient-to-r from-blue-400 via-cyan-300 to-teal-300 bg-clip-text text-transparent">
                Every Digital Story.
              </span>
            </h1>
            <p className="mt-6 max-w-2xl mx-auto lg:mx-0 text-base sm:text-lg text-slate-300 leading-relaxed">
              Digital Detective orchestrates EXIF forensics, reverse image search, visual geolocation,
              AI-generated media detection, claim extraction, and LLM evidence synthesis into one
              transparent verification console for journalists, researchers, and citizens.
            </p>

            <div className="mt-8 flex flex-wrap items-center justify-center lg:justify-start gap-3.5">
              <Link to={user ? "/investigate/image" : "/register?next=/investigate/image"}>
                <Button size="lg" className="px-7">
                  <ImageIcon className="h-5 w-5" />
                  Upload Image
                </Button>
              </Link>
              <Link to={user ? "/investigate/text" : "/register?next=/investigate/text"}>
                <Button size="lg" variant="outline" className="px-7">
                  <FileText className="h-5 w-5" />
                  Analyze Text
                </Button>
              </Link>
              <Button
                size="lg"
                variant="secondary"
                className="px-6 border-cyan-500/35"
                onClick={handleQuickDemo}
                disabled={demoLoading}
              >
                {demoLoading ? (
                  <Loader2 className="h-5 w-5 animate-spin" />
                ) : (
                  <Sparkles className="h-5 w-5 text-cyan-400" />
                )}
                {user ? "Go to Dashboard" : "Quick Demo"}
              </Button>
            </div>

            <div className="mt-8 grid grid-cols-3 gap-4 max-w-lg mx-auto lg:mx-0 pt-4 border-t border-slate-800/80 text-left">
              <div>
                <p className="text-lg font-bold font-mono text-white">4 Modules</p>
                <p className="text-xs text-slate-400">OSINT &amp; AI Forensics</p>
              </div>
              <div>
                <p className="text-lg font-bold font-mono text-cyan-300">Zero Guessing</p>
                <p className="text-xs text-slate-400">No Fabricated Evidence</p>
              </div>
              <div>
                <p className="text-lg font-bold font-mono text-teal-300">PDF Dossier</p>
                <p className="text-xs text-slate-400">Audit-Ready Reports</p>
              </div>
            </div>
          </motion.div>

          {/* Right: Realistic Photo Under Live Forensic HUD Overlay */}
          <motion.div
            initial={{ opacity: 0, scale: 0.97 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.6, delay: 0.15 }}
            className="lg:col-span-5"
          >
            <div className="relative rounded-2xl border border-cyan-500/35 bg-navy-900/80 p-3 shadow-2xl shadow-cyan-500/10 backdrop-blur-xl">
              <div className="flex items-center justify-between px-2 pb-2.5 text-[11px] font-mono text-slate-400">
                <span className="inline-flex items-center gap-1.5 text-cyan-300">
                  <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
                  FORENSIC VIEWPORT • CASE #DD-2026
                </span>
                <span>EXIF + GEO + AI</span>
              </div>

              <div className="relative overflow-hidden rounded-xl border border-slate-700/80">
                <img
                  src="/samples/sample_landmark_street.jpg"
                  alt="Realistic street photograph under forensic analysis"
                  className="w-full h-64 sm:h-72 object-cover"
                />
                {/* Subtle Forensic HUD Reticle Overlay */}
                <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-navy-950/90 via-transparent to-navy-950/30" />
                <div className="pointer-events-none absolute top-3 left-3 flex flex-wrap gap-2">
                  <span className="inline-flex items-center gap-1 rounded-md bg-navy-950/85 border border-cyan-500/40 px-2.5 py-1 text-[11px] font-mono text-cyan-200 backdrop-blur-md">
                    <Camera className="h-3 w-3 text-cyan-400" />
                    Canon EOS R6 Mark II
                  </span>
                  <span className="inline-flex items-center gap-1 rounded-md bg-navy-950/85 border border-emerald-500/40 px-2.5 py-1 text-[11px] font-mono text-emerald-200 backdrop-blur-md">
                    <MapPin className="h-3 w-3 text-emerald-400" />
                    50.086°N, 14.418°E
                  </span>
                </div>

                {/* Target Bounding Clue Box */}
                <div className="pointer-events-none absolute bottom-14 right-4 rounded-lg border border-cyan-400/70 bg-navy-950/80 px-2.5 py-1.5 text-[10px] font-mono text-cyan-200 backdrop-blur-md">
                  Signage Clue: "KARLOVA" + Tram Rail
                </div>

                <div className="absolute bottom-3 left-3 right-3 flex items-center justify-between gap-2 rounded-lg border border-slate-700/80 bg-navy-950/90 px-3 py-2 backdrop-blur-md">
                  <div className="text-xs">
                    <span className="text-slate-400">Synthesis:</span>{" "}
                    <span className="font-semibold text-emerald-300">EXIF &amp; Signage Corroborated</span>
                  </div>
                  <Badge variant="success">Verified Sample</Badge>
                </div>
              </div>

              <div className="mt-3 grid grid-cols-3 gap-2 text-[11px] font-mono">
                <div className="rounded-lg bg-navy-950/80 border border-slate-800 p-2">
                  <span className="text-slate-500 block">Metadata</span>
                  <span className="text-slate-100">EXIF Intact</span>
                </div>
                <div className="rounded-lg bg-navy-950/80 border border-slate-800 p-2">
                  <span className="text-slate-500 block">ELA Score</span>
                  <span className="text-cyan-300">Low Residual</span>
                </div>
                <div className="rounded-lg bg-navy-950/80 border border-slate-800 p-2">
                  <span className="text-slate-500 block">Context</span>
                  <span className="text-emerald-300">Consistent</span>
                </div>
              </div>
            </div>
          </motion.div>
        </div>
      </section>

      {/* Core Module Strip */}
      <section className="px-4 sm:px-8 pb-16">
        <div className="mx-auto max-w-7xl grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            {
              title: "Metadata & ELA",
              desc: "Inspects EXIF headers, GPS coordinates, software tags, and compression residuals.",
              icon: FileSearch,
              accent: "text-blue-400",
            },
            {
              title: "Reverse Image OSINT",
              desc: "Surfaces prior web appearances and flags out-of-context caption mismatches.",
              icon: SearchCheck,
              accent: "text-cyan-400",
            },
            {
              title: "Visual Geolocation",
              desc: "Evaluates signage, scripts, architecture, and terrain without guessing coordinates.",
              icon: Globe2,
              accent: "text-teal-400",
            },
            {
              title: "Evidence Synthesis",
              desc: "Separates detector scores from evidence confidence in a transparent verdict.",
              icon: BrainCircuit,
              accent: "text-indigo-400",
            },
          ].map((item) => {
            const Icon = item.icon;
            return (
              <Card key={item.title} className="glass-panel-hover p-5">
                <Icon className={`h-6 w-6 ${item.accent} mb-3`} />
                <h3 className="font-semibold text-white text-sm">{item.title}</h3>
                <p className="mt-1.5 text-xs text-slate-400 leading-relaxed">{item.desc}</p>
              </Card>
            );
          })}
        </div>
      </section>

      {/* Realistic Sample Evidence Gallery */}
      <section id="samples" className="py-16 px-4 sm:px-8 border-t border-slate-800/70 bg-navy-900/35">
        <div className="mx-auto max-w-7xl">
          <div className="flex flex-wrap items-end justify-between gap-4 mb-10">
            <div>
              <p className="text-xs font-mono uppercase tracking-widest text-cyan-400">
                Built-In Demonstration Media
              </p>
              <h2 className="mt-2 text-2xl sm:text-3xl font-bold text-white">
                Test With Realistic Forensic Samples
              </h2>
            </div>
            <Link to={user ? "/investigate/image" : "/register?next=/investigate/image"}>
              <Button variant="outline" size="sm">
                Launch Image Workspace <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {SAMPLE_SHOWCASE.map((item) => (
              <Card key={item.title} className="glass-panel-hover overflow-hidden flex flex-col">
                <div className="relative h-52 w-full overflow-hidden bg-navy-950">
                  <img
                    src={item.image}
                    alt={item.title}
                    className="h-full w-full object-cover hover:scale-105 transition-transform duration-500"
                  />
                  <div className="absolute inset-0 bg-gradient-to-t from-navy-950 via-transparent to-transparent" />
                  <div className="absolute top-3 left-3">
                    <Badge variant={item.badgeVariant}>{item.badge}</Badge>
                  </div>
                </div>
                <CardContent className="p-5 flex-1 flex flex-col justify-between space-y-3">
                  <div>
                    <p className="text-[11px] font-mono uppercase tracking-wider text-cyan-400">
                      {item.subtitle}
                    </p>
                    <h3 className="text-base font-semibold text-white mt-0.5">{item.title}</h3>
                    <p className="text-xs text-slate-400 mt-2 leading-relaxed">{item.detail}</p>
                  </div>
                  <Link
                    to={user ? "/investigate/image" : "/register?next=/investigate/image"}
                    className="inline-flex items-center gap-1.5 text-xs font-medium text-cyan-300 hover:text-cyan-200 pt-1"
                  >
                    Inspect inside Image Pipeline <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="py-16 px-4 sm:px-8 border-t border-slate-800/70">
        <div className="mx-auto max-w-6xl">
          <div className="text-center mb-12">
            <p className="text-xs font-mono uppercase tracking-widest text-cyan-400">Pipeline Architecture</p>
            <h2 className="mt-2 text-2xl sm:text-3xl font-bold text-white">How It Works</h2>
            <p className="mt-2 text-sm text-slate-400 max-w-2xl mx-auto">
              Every submission moves through a verifiable, non-destructive multi-stage orchestration pipeline.
            </p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-5">
            {[
              {
                step: "01",
                title: "Submit Media or Claims",
                desc: "Upload JPG, PNG, or WEBP files with optional context URL, or paste news text and article links.",
              },
              {
                step: "02",
                title: "Parallel OSINT & Forensics",
                desc: "Independent services inspect EXIF/ELA metadata, run reverse search, extract claims, and evaluate AI patterns.",
              },
              {
                step: "03",
                title: "Context & Conflict Check",
                desc: "Genuine archival photos paired with false captions are flagged as Contextually Misleading—not AI-generated.",
              },
              {
                step: "04",
                title: "Unified Dossier & PDF",
                desc: "Receive an evidence-backed report with supporting, conflicting, and missing evidence plus PDF export.",
              },
            ].map((s) => (
              <Card key={s.step} className="p-5 relative overflow-hidden">
                <span className="font-mono text-2xl font-bold text-cyan-500/30">{s.step}</span>
                <h3 className="mt-2 font-semibold text-white text-base">{s.title}</h3>
                <p className="mt-2 text-xs text-slate-400 leading-relaxed">{s.desc}</p>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="py-16 px-4 sm:px-8 border-t border-slate-800/70 bg-navy-900/30">
        <div className="mx-auto max-w-6xl">
          <div className="text-center mb-12">
            <p className="text-xs font-mono uppercase tracking-widest text-cyan-400">Core Capabilities</p>
            <h2 className="mt-2 text-2xl sm:text-3xl font-bold text-white">
              Four Integrated Verification Modules
            </h2>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {[
              {
                icon: SearchCheck,
                title: "1. Reverse Image Search",
                points: [
                  "Distinguishes exact web matches from visually similar results.",
                  "Displays source URLs, page titles, and publication dates.",
                  "Highlights potential temporal or caption context mismatches.",
                ],
              },
              {
                icon: Globe2,
                title: "2. Image Geolocation Estimation",
                points: [
                  "Analyzes signage, scripts, architecture, terrain, and landmarks.",
                  "Provides alternative region hypotheses and visual clue lists.",
                  "Renders interactive map pins only when coordinates are genuinely supported.",
                ],
              },
              {
                icon: Sparkles,
                title: "3. AI-Generated Content Detection",
                points: [
                  "Evaluates synthetic image textures, lighting, and anatomical signals.",
                  "Runs probabilistic AI-text detection with explicit authorship caveats.",
                  "Reports exact model names, detector scores, and limitations.",
                ],
              },
              {
                icon: BrainCircuit,
                title: "4. AI Evidence Synthesis",
                points: [
                  "Combines multimodal outputs without arbitrary score averaging.",
                  "Clearly separates supporting, conflicting, and missing evidence.",
                  "Outputs standardized verdicts and actionable next verification steps.",
                ],
              },
            ].map((f) => {
              const Icon = f.icon;
              return (
                <Card key={f.title} className="glass-panel-hover p-6">
                  <div className="flex items-center gap-3 mb-4">
                    <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-cyan-500/15 border border-cyan-500/30 text-cyan-300">
                      <Icon className="h-5 w-5" />
                    </div>
                    <h3 className="text-lg font-semibold text-white">{f.title}</h3>
                  </div>
                  <ul className="space-y-2 text-sm text-slate-300">
                    {f.points.map((pt) => (
                      <li key={pt} className="flex items-start gap-2">
                        <span className="mt-1.5 h-1.5 w-1.5 rounded-full bg-cyan-400 shrink-0" />
                        <span>{pt}</span>
                      </li>
                    ))}
                  </ul>
                </Card>
              );
            })}
          </div>
        </div>
      </section>

      {/* Technology */}
      <section id="technology" className="py-16 px-4 sm:px-8 border-t border-slate-800/70">
        <div className="mx-auto max-w-6xl">
          <div className="text-center mb-10">
            <p className="text-xs font-mono uppercase tracking-widest text-cyan-400">System Stack</p>
            <h2 className="mt-2 text-2xl sm:text-3xl font-bold text-white">Technology Architecture</h2>
          </div>
          <div className="mb-8 overflow-hidden rounded-2xl border border-cyan-500/25 bg-navy-950 relative">
            <img
              src="/images/hero-osint.jpg"
              alt="Digital Detective OSINT & Forensic Telemetry Command Center"
              className="w-full h-56 sm:h-72 object-cover opacity-85"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-navy-950 via-navy-950/35 to-transparent" />
            <div className="absolute bottom-4 left-5 right-5 flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="text-xs font-mono uppercase tracking-wider text-cyan-300">
                  Unified Multimodal Telemetry
                </p>
                <p className="text-sm sm:text-base font-semibold text-white">
                  Parallel OSINT Search, Geolocation Mapping, EXIF Forensics &amp; LLM Synthesis
                </p>
              </div>
              <Badge variant="cyan">SOC-Grade Architecture</Badge>
            </div>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            <Card>
              <CardContent className="p-6">
                <Eye className="h-6 w-6 text-cyan-400 mb-3" />
                <h3 className="font-semibold text-white mb-2">Frontend Intelligence UI</h3>
                <p className="text-xs text-slate-400 leading-relaxed">
                  React, TypeScript, Vite, Tailwind CSS, Recharts, Framer Motion, and Lucide Icons
                  engineered into a responsive dark-navy SOC investigation console.
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-6">
                <Cpu className="h-6 w-6 text-blue-400 mb-3" />
                <h3 className="font-semibold text-white mb-2">FastAPI Orchestration</h3>
                <p className="text-xs text-slate-400 leading-relaxed">
                  Python FastAPI REST APIs, Pydantic validation, asynchronous parallel module execution,
                  JWT authentication, rate limiting, and ReportLab PDF export.
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-6">
                <Database className="h-6 w-6 text-teal-400 mb-3" />
                <h3 className="font-semibold text-white mb-2">Relational Evidence Store</h3>
                <p className="text-xs text-slate-400 leading-relaxed">
                  PostgreSQL &amp; SQLAlchemy ORM with Alembic migrations across 11 normalized tables
                  tracking media hashes, metadata, claims, sources, and final reports.
                </p>
              </CardContent>
            </Card>
          </div>
        </div>
      </section>

      {/* Privacy & Responsible AI */}
      <section id="responsible-ai" className="py-16 px-4 sm:px-8 border-t border-slate-800/70 bg-navy-900/25">
        <div className="mx-auto max-w-5xl">
          <Card className="border-cyan-500/25 bg-gradient-to-br from-navy-900/90 to-navy-950 p-6 sm:p-8">
            <div className="flex flex-col md:flex-row gap-6 items-start">
              <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-cyan-500/15 border border-cyan-500/35 text-cyan-300">
                <Lock className="h-6 w-6" />
              </div>
              <div className="space-y-3">
                <h2 className="text-xl sm:text-2xl font-bold text-white">
                  Privacy &amp; Responsible AI Commitment
                </h2>
                <p className="text-sm text-slate-300 leading-relaxed">
                  Digital Detective never fabricates reverse-image matches, geographic coordinates,
                  or verification sources. When an external API key is absent, the system either reports
                  that the module is unavailable or explicitly marks simulated outputs as{" "}
                  <span className="font-mono text-amber-300">DEMO DATA</span>.
                </p>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2 text-xs text-slate-300">
                  <div className="rounded-lg border border-slate-800 bg-navy-950/70 p-3">
                    <strong className="text-cyan-300 block mb-1">Private Media Handling</strong>
                    Uploaded files are validated via binary headers, never executed, never published
                    publicly, and served only to the authenticated owner.
                  </div>
                  <div className="rounded-lg border border-slate-800 bg-navy-950/70 p-3">
                    <strong className="text-cyan-300 block mb-1">Epistemic Humility</strong>
                    AI-text and AI-image detectors are probabilistic aids—never standalone proof of
                    authorship or deception.
                  </div>
                </div>
              </div>
            </div>
          </Card>
        </div>
      </section>

      {/* Footer with Required Academic Project Attribution */}
      <footer className="mt-auto border-t border-slate-800/90 bg-navy-950 py-10 px-4 sm:px-8">
        <div className="mx-auto max-w-6xl grid grid-cols-1 md:grid-cols-3 gap-8 text-sm">
          <div className="space-y-3">
            <BrandLogo size="sm" to="/" />
            <p className="text-xs text-slate-400 leading-relaxed">
              <strong className="text-slate-200 block mb-1">Project Title:</strong>
              Digital Detective: An AI-Orchestrated Framework for Multimodal OSINT-Based Media Authenticity Verification.
            </p>
          </div>

          <div>
            <h4 className="text-xs font-mono uppercase tracking-wider text-cyan-400 mb-3">
              Project Team (Students)
            </h4>
            <ul className="space-y-1.5 text-xs text-slate-300">
              <li>Swarna Haritha <span className="font-mono text-slate-400">(23481A05N2)</span></li>
              <li>V. Krishna Alekya <span className="font-mono text-slate-400">(23481A05P8)</span></li>
              <li>T. Reethi <span className="font-mono text-slate-400">(23481A05O4)</span></li>
            </ul>
          </div>

          <div>
            <h4 className="text-xs font-mono uppercase tracking-wider text-cyan-400 mb-3">
              Project Guide
            </h4>
            <p className="text-sm font-semibold text-slate-100">Mr. P. S. Ganesh Kumar</p>
            <p className="text-xs text-slate-400 mt-0.5">Assistant Professor | M.Tech (Ph.D.)</p>
            <div className="mt-4 flex gap-4 text-xs text-slate-400">
              <Link to="/login" className="hover:text-cyan-300">Sign In</Link>
              <Link to="/register" className="hover:text-cyan-300">Register</Link>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}

import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { motion } from "framer-motion";
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Compass,
  ExternalLink,
  FileDown,
  FileText,
  Globe2,
  HelpCircle,
  Lightbulb,
  MapPin,
  Mic,
  SearchCheck,
  ShieldCheck,
  Sparkles,
  Video,
} from "lucide-react";
import { DashboardLayout } from "@/components/layout/DashboardLayout";
import { ConfidenceMeter } from "@/components/ConfidenceMeter";
import { DemoBanner } from "@/components/DemoBanner";
import { GeoMapPreview } from "@/components/GeoMapPreview";
import { ProtectedImage } from "@/components/ProtectedImage";
import { VerdictBadge } from "@/components/VerdictBadge";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Skeleton } from "@/components/ui/primitives";
import { useToast } from "@/context/ToastContext";
import { api } from "@/lib/api";
import { PROJECT_FULL_TITLE } from "@/lib/constants";
import { formatBytes, formatDate, getVerdictStyle } from "@/lib/utils";
import type { InvestigationDetail } from "@/types";

function TechnicalToggle({ label = "Show technical details", children }: { label?: string; children: React.ReactNode }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="pt-2 border-t border-violet-100">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        className="inline-flex items-center gap-1.5 text-xs font-semibold text-violet-700 hover:text-violet-900"
      >
        {open ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
        {open ? "Hide technical details" : label}
      </button>
      {open && <div className="mt-3 space-y-2">{children}</div>}
    </div>
  );
}

function deriveFallbackPlainSummary(data: InvestigationDetail) {
  const report = data.final_report;
  const geo = data.geolocation_result;
  const ai = data.ai_detection_results?.[0];
  const verdict = report?.verdict_category || "Inconclusive";

  let authAnswer = "We could not confirm whether this is real or AI-generated from the available clues.";
  if (verdict === "Likely AI-Generated") {
    authAnswer = "This content shows strong signs of being created or altered by AI software rather than captured naturally.";
  } else if (verdict === "Contextually Misleading") {
    authAnswer = "The media itself may be real, but it is paired with a misleading or mismatched date, place, or caption.";
  } else if (verdict === "Potentially Manipulated") {
    authAnswer = "We detected editing software tags or uneven file patterns that suggest this content was modified.";
  } else if (verdict === "Likely Authentic") {
    authAnswer = "The file details and checks look consistent with genuine, unmanipulated content.";
  } else if (ai?.explanation) {
    authAnswer = ai.explanation;
  }

  let locAnswer = "No location data was found in this submission.";
  if (geo?.coordinates_supported) {
    const place = [geo.possible_city, geo.possible_region, geo.possible_country].filter(Boolean).join(", ");
    locAnswer = place
      ? `Yes — location evidence points to ${place}.`
      : `Yes — GPS coordinates (${geo.latitude}, ${geo.longitude}) were found inside the file.`;
  } else if (data.content_type === "image" || data.content_type === "video") {
    locAnswer = "No — this file does not contain GPS tags or clear landmarks, so the location cannot be identified without guessing.";
  }

  return {
    headline: `${verdict}: ${report?.overall_assessment || ""}`,
    authenticity_answer: authAnswer,
    location_answer: locAnswer,
    evidence_found_summary: [
      ...(report?.supporting_evidence || []),
      ...(report?.conflicting_evidence || []),
    ].slice(0, 6),
    reasoning_explanation: report?.overall_assessment || "",
    confidence_explanation: `${report?.confidence_level || "Low"} confidence based on available file and OSINT checks.`,
    user_takeaway:
      report?.recommended_next_steps?.[0] ||
      "Review the supporting and conflicting clues below before relying on or sharing this content.",
  };
}

export function InvestigationResultsPage() {
  const { id } = useParams<{ id: string }>();
  const { toast } = useToast();
  const [data, setData] = useState<InvestigationDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    api
      .getInvestigation(id)
      .then(setData)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [id]);

  const handleDownloadPdf = async () => {
    if (!data) return;
    try {
      await api.downloadReportPdf(data.id);
      toast({ type: "success", title: "PDF Downloaded", description: "Your GeoTraceAI report is ready." });
    } catch (err: any) {
      toast({ type: "error", title: "PDF Export Failed", description: err.message });
    }
  };

  const report = data?.final_report;
  const plain = report?.plain_english_summary?.authenticity_answer
    ? report.plain_english_summary
    : data
      ? deriveFallbackPlainSummary(data)
      : null;
  const verdictStyle = getVerdictStyle(report?.verdict_category);

  return (
    <DashboardLayout
      title="Verification Results"
      subtitle={data ? `${data.title} — ${PROJECT_FULL_TITLE}` : "Loading easy-to-read analysis summary"}
      actions={
        report &&
        data && (
          <>
            <Link to={`/reports/${data.id}`}>
              <Button size="sm" variant="outline">
                Full Print View
              </Button>
            </Link>
            <Button size="sm" onClick={handleDownloadPdf}>
              <FileDown className="h-4 w-4" /> Download PDF Report
            </Button>
          </>
        )
      }
    >
      {error ? (
        <Card className="p-6 border-rose-200 bg-rose-50 text-rose-700 text-sm">{error}</Card>
      ) : loading || !data ? (
        <div className="space-y-4">
          <Skeleton className="h-44 w-full" />
          <Skeleton className="h-72 w-full" />
        </div>
      ) : (
        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35 }}
          className="space-y-6"
        >
          {data.is_demo_data && <DemoBanner />}

          {/* HERO PLAIN-ENGLISH CONCLUSION */}
          {report && plain && (
            <Card className="overflow-hidden border-violet-200 shadow-soft-lg">
              <div className={`px-6 py-5 border-b ${verdictStyle.bg} ${verdictStyle.border}`}>
                <div className="flex flex-wrap items-center justify-between gap-4">
                  <div className="space-y-1">
                    <p className="text-xs font-semibold uppercase tracking-wider text-slate-600">
                      Final Verification Conclusion • {data.content_type.toUpperCase()} • {formatDate(data.created_at)}
                    </p>
                    <h2 className="text-xl sm:text-2xl font-display font-extrabold text-[#1E1B4B]">
                      {plain.headline || report.verdict_category}
                    </h2>
                  </div>
                  <VerdictBadge verdict={report.verdict_category} size="lg" plain />
                </div>
              </div>

              <CardContent className="p-6 space-y-6">
                {/* 6 Simple Questions Answered Clearly */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="rounded-2xl border border-violet-100 bg-violet-50/50 p-4 space-y-1.5">
                    <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-violet-800">
                      <Sparkles className="h-4 w-4 text-violet-600" />
                      1. Is this genuine or AI-generated?
                    </div>
                    <p className="text-sm text-[#1E1B4B] leading-relaxed font-medium">
                      {plain.authenticity_answer}
                    </p>
                  </div>

                  <div className="rounded-2xl border border-teal-100 bg-teal-50/50 p-4 space-y-1.5">
                    <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-teal-800">
                      <MapPin className="h-4 w-4 text-teal-600" />
                      2. Can the location be identified?
                    </div>
                    <p className="text-sm text-[#1E1B4B] leading-relaxed font-medium">
                      {plain.location_answer}
                    </p>
                  </div>

                  <div className="rounded-2xl border border-violet-100 bg-white p-4 space-y-1.5">
                    <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-violet-700">
                      <HelpCircle className="h-4 w-4 text-violet-600" />
                      3. Why did GeoTraceAI reach this conclusion?
                    </div>
                    <p className="text-sm text-slate-700 leading-relaxed">
                      {plain.reasoning_explanation || report.overall_assessment}
                    </p>
                  </div>

                  <div className="rounded-2xl border border-amber-200/80 bg-amber-50/50 p-4 space-y-1.5">
                    <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-amber-900">
                      <Lightbulb className="h-4 w-4 text-amber-600" />
                      4. What should you take away from this?
                    </div>
                    <p className="text-sm text-amber-950 leading-relaxed font-medium">
                      {plain.user_takeaway}
                    </p>
                  </div>
                </div>

                {/* Confidence Meter + Plain Confidence Explanation */}
                <div className="space-y-2">
                  <ConfidenceMeter
                    confidenceLevel={report.confidence_level}
                    evidenceScore={report.evidence_confidence_score}
                  />
                  {plain.confidence_explanation && (
                    <p className="text-xs text-slate-600 px-1">
                      <strong>Confidence meaning:</strong> {plain.confidence_explanation}
                    </p>
                  )}
                </div>

                {/* What Evidence Was Found: Supporting vs Conflicting vs Missing */}
                <div>
                  <h3 className="text-sm font-display font-bold text-[#1E1B4B] mb-3">
                    5. What Evidence Was Found
                  </h3>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
                    <div className="rounded-2xl border border-emerald-200 bg-emerald-50/60 p-4">
                      <p className="font-bold text-emerald-900 mb-2 flex items-center gap-1.5">
                        <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                        Supporting Clues
                      </p>
                      {report.supporting_evidence.length ? (
                        <ul className="space-y-1.5 text-emerald-950 leading-relaxed">
                          {report.supporting_evidence.map((s, i) => (
                            <li key={i}>• {s}</li>
                          ))}
                        </ul>
                      ) : (
                        <p className="text-slate-500">No strong supporting clues recorded.</p>
                      )}
                    </div>

                    <div className="rounded-2xl border border-orange-200 bg-orange-50/60 p-4">
                      <p className="font-bold text-orange-900 mb-2 flex items-center gap-1.5">
                        <AlertTriangle className="h-4 w-4 text-orange-600" />
                        Warnings &amp; Conflicts
                      </p>
                      {report.conflicting_evidence.length ? (
                        <ul className="space-y-1.5 text-orange-950 leading-relaxed">
                          {report.conflicting_evidence.map((s, i) => (
                            <li key={i}>• {s}</li>
                          ))}
                        </ul>
                      ) : (
                        <p className="text-slate-500">No conflicting clues or red flags detected.</p>
                      )}
                    </div>

                    <div className="rounded-2xl border border-violet-200 bg-violet-50/40 p-4">
                      <p className="font-bold text-violet-900 mb-2 flex items-center gap-1.5">
                        <Compass className="h-4 w-4 text-violet-600" />
                        What Could Not Be Checked
                      </p>
                      {report.missing_evidence.length ? (
                        <ul className="space-y-1.5 text-slate-700 leading-relaxed">
                          {report.missing_evidence.map((s, i) => (
                            <li key={i}>• {s}</li>
                          ))}
                        </ul>
                      ) : (
                        <p className="text-slate-500">All planned checks completed.</p>
                      )}
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          )}

          {/* CAPTION / CONTEXT CONSISTENCY CARD (Image, Video, Audio) */}
          {data.context_consistency && data.context_consistency.overall_status !== "not_applicable" && (
            <Card className="border-violet-200">
              <CardHeader>
                <CardTitle className="flex items-center justify-between flex-wrap gap-2">
                  <span className="flex items-center gap-2">
                    <ShieldCheck className="h-5 w-5 text-teal-600" />
                    Caption &amp; Out-of-Context Consistency Check
                  </span>
                  <Badge
                    variant={
                      data.context_consistency.overall_status === "mismatch_detected"
                        ? "danger"
                        : data.context_consistency.overall_status === "consistent"
                          ? "success"
                          : "purple"
                    }
                  >
                    {data.context_consistency.overall_status === "mismatch_detected"
                      ? "Out-of-Context Warning"
                      : data.context_consistency.overall_status === "consistent"
                        ? "Matches Caption"
                        : "Needs Manual Check"}
                  </Badge>
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                {data.submitted_context && (
                  <div className="rounded-xl bg-violet-50/70 border border-violet-100 p-3 text-xs text-slate-700">
                    <strong className="text-[#1E1B4B]">Caption / Story Checked:</strong> {data.submitted_context}
                  </div>
                )}
                <p className="text-slate-700 leading-relaxed">
                  {data.context_consistency.plain_english_explanation}
                </p>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5 text-xs">
                  <div className="rounded-xl border border-violet-100 bg-white p-3">
                    <span className="text-slate-500 block">Date Alignment</span>
                    <span className="font-bold text-[#1E1B4B] capitalize">{data.context_consistency.temporal_match}</span>
                  </div>
                  <div className="rounded-xl border border-violet-100 bg-white p-3">
                    <span className="text-slate-500 block">Location Alignment</span>
                    <span className="font-bold text-[#1E1B4B] capitalize">{data.context_consistency.geographic_match}</span>
                  </div>
                  <div className="rounded-xl border border-violet-100 bg-white p-3">
                    <span className="text-slate-500 block">Scene / Format Match</span>
                    <span className="font-bold text-[#1E1B4B] capitalize">{data.context_consistency.scene_match}</span>
                  </div>
                </div>
                {data.context_consistency.mismatch_reasons.length > 0 && (
                  <ul className="space-y-1 text-xs text-rose-800 bg-rose-50 border border-rose-200 rounded-xl p-3">
                    {data.context_consistency.mismatch_reasons.map((r, i) => (
                      <li key={i}>• {r}</li>
                    ))}
                  </ul>
                )}
              </CardContent>
            </Card>
          )}

          {/* IMAGE MODULES */}
          {data.content_type === "image" && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* File & Metadata */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <ShieldCheck className="h-4 w-4 text-violet-600" />
                    Image File &amp; Camera Details
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4 text-xs">
                  {data.uploaded_media && (
                    <ProtectedImage
                      mediaId={data.uploaded_media.id}
                      alt={data.uploaded_media.original_filename}
                      className="max-h-60 w-full"
                    />
                  )}
                  {data.image_metadata && (
                    <>
                      <p className="text-sm text-slate-700 leading-relaxed">
                        {data.image_metadata.exif_present
                          ? `This photo still carries original camera info (${[data.image_metadata.camera_make, data.image_metadata.camera_model].filter(Boolean).join(" ") || "device tags present"}).`
                          : "Original camera details are missing—common when images are saved from social media, messaging apps, or AI tools."}
                      </p>
                      {data.image_metadata.inconsistencies.length > 0 && (
                        <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-amber-900">
                          <p className="font-bold mb-1">Important File Flags:</p>
                          <ul className="space-y-1">
                            {data.image_metadata.inconsistencies.map((inc, i) => (
                              <li key={i}>• {inc}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                      <TechnicalToggle>
                        <div className="grid grid-cols-2 gap-2 font-mono">
                          <div className="rounded-lg bg-violet-50/60 p-2.5 border border-violet-100">
                            <span className="text-slate-500 block">Dimensions</span>
                            <span className="text-[#1E1B4B] font-semibold">
                              {data.uploaded_media?.width || "?"} × {data.uploaded_media?.height || "?"}
                            </span>
                          </div>
                          <div className="rounded-lg bg-violet-50/60 p-2.5 border border-violet-100">
                            <span className="text-slate-500 block">ELA Residual</span>
                            <span className="text-[#1E1B4B] font-semibold">
                              {data.image_metadata.ela_score ?? "N/A"} / 100
                            </span>
                          </div>
                          <div className="rounded-lg bg-violet-50/60 p-2.5 border border-violet-100">
                            <span className="text-slate-500 block">Software Tag</span>
                            <span className="text-[#1E1B4B]">{data.image_metadata.software_used || "None"}</span>
                          </div>
                          <div className="rounded-lg bg-violet-50/60 p-2.5 border border-violet-100">
                            <span className="text-slate-500 block">File Size</span>
                            <span className="text-[#1E1B4B]">
                              {data.uploaded_media ? formatBytes(data.uploaded_media.file_size_bytes) : "—"}
                            </span>
                          </div>
                          {data.uploaded_media && (
                            <div className="col-span-2 rounded-lg bg-violet-50/60 p-2.5 border border-violet-100 truncate">
                              <span className="text-slate-500 block">SHA-256 Fingerprint</span>
                              <span className="text-violet-800">{data.uploaded_media.sha256_hash}</span>
                            </div>
                          )}
                        </div>
                      </TechnicalToggle>
                    </>
                  )}
                </CardContent>
              </Card>

              {/* AI Detection */}
              {data.ai_detection_results.map((ai) => (
                <Card key={ai.id}>
                  <CardHeader>
                    <CardTitle className="flex items-center justify-between">
                      <span className="flex items-center gap-2">
                        <Sparkles className="h-4 w-4 text-rose-600" />
                        AI &amp; Manipulation Check
                      </span>
                      <Badge variant={ai.detection_label === "likely_ai" ? "danger" : ai.detection_label === "likely_human" ? "success" : "purple"}>
                        {ai.detection_label.replace("_", " ")}
                      </Badge>
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3 text-xs">
                    <p className="text-sm text-slate-700 leading-relaxed">{ai.explanation}</p>
                    {ai.signals.length > 0 && (
                      <div className="rounded-xl bg-violet-50/50 border border-violet-100 p-3 space-y-1 text-slate-700">
                        <p className="font-bold text-[#1E1B4B] mb-1">Clues Inspected:</p>
                        {ai.signals.slice(0, 5).map((s, i) => (
                          <p key={i}>• {s}</p>
                        ))}
                      </div>
                    )}
                    <TechnicalToggle label="Show model & score details">
                      <div className="grid grid-cols-2 gap-2">
                        <div className="rounded-lg bg-violet-50/60 p-2.5 border border-violet-100">
                          <span className="text-slate-500 block">Engine</span>
                          <span className="font-semibold text-[#1E1B4B]">{ai.provider}</span>
                        </div>
                        <div className="rounded-lg bg-violet-50/60 p-2.5 border border-violet-100">
                          <span className="text-slate-500 block">Signal Score</span>
                          <span className="font-mono font-semibold text-[#1E1B4B]">
                            {ai.probability_score !== null && ai.probability_score !== undefined
                              ? `${Math.round(ai.probability_score * 100)}%`
                              : "N/A"}
                          </span>
                        </div>
                      </div>
                      {ai.limitations && <p className="text-slate-500 italic">{ai.limitations}</p>}
                    </TechnicalToggle>
                  </CardContent>
                </Card>
              ))}

              {/* Geolocation */}
              {data.geolocation_result && (
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <Globe2 className="h-4 w-4 text-teal-600" />
                      Location Check (Geolocation)
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3 text-xs">
                    <p className="text-sm text-slate-700 leading-relaxed">
                      {data.geolocation_result.reasoning || "Checked file GPS tags and scene clues."}
                    </p>
                    <GeoMapPreview geo={data.geolocation_result} />
                    {data.geolocation_result.visual_clues.length > 0 && (
                      <ul className="space-y-1 text-slate-600">
                        {data.geolocation_result.visual_clues.map((c, i) => (
                          <li key={i}>• {c}</li>
                        ))}
                      </ul>
                    )}
                  </CardContent>
                </Card>
              )}

              {/* Reverse Image Search */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <SearchCheck className="h-4 w-4 text-violet-600" />
                    Online Appearance &amp; Source Check
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-3 text-xs">
                  {data.reverse_search_results.map((r) => (
                    <div
                      key={r.id}
                      className={`rounded-xl border p-3.5 space-y-1.5 ${
                        r.context_mismatch
                          ? "border-orange-200 bg-orange-50/70"
                          : "border-violet-100 bg-violet-50/30"
                      }`}
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-bold text-[#1E1B4B]">{r.provider}</span>
                        <div className="flex gap-1.5">
                          <Badge variant={r.match_type === "exact" ? "teal" : "default"}>
                            {r.match_type.replace("_", " ")}
                          </Badge>
                          {r.context_mismatch && <Badge variant="warning">Caption Mismatch</Badge>}
                        </div>
                      </div>
                      {r.page_title && <p className="font-semibold text-slate-800">{r.page_title}</p>}
                      {r.context_notes && <p className="text-slate-600 leading-relaxed">{r.context_notes}</p>}
                      {r.source_url && (
                        <a
                          href={r.source_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 text-violet-700 font-semibold hover:underline break-all"
                        >
                          {r.source_url} <ExternalLink className="h-3 w-3 shrink-0" />
                        </a>
                      )}
                    </div>
                  ))}
                </CardContent>
              </Card>
            </div>
          )}

          {/* VIDEO & AUDIO MODULES */}
          {(data.content_type === "video" || data.content_type === "audio") && data.media_forensics && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    {data.content_type === "video" ? (
                      <Video className="h-4 w-4 text-teal-600" />
                    ) : (
                      <Mic className="h-4 w-4 text-pink-600" />
                    )}
                    {data.content_type === "video" ? "Video Container & File Details" : "Audio Waveform & File Details"}
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4 text-xs">
                  <p className="text-sm text-slate-700 leading-relaxed">
                    {data.media_forensics.forensic_summary}
                  </p>
                  {data.media_forensics.anomalies.length > 0 && (
                    <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-amber-900 space-y-1">
                      <p className="font-bold">Signals &amp; Warnings Found:</p>
                      {data.media_forensics.anomalies.map((a, i) => (
                        <p key={i}>• {a}</p>
                      ))}
                    </div>
                  )}
                  {data.media_forensics.transcript && (
                    <div className="rounded-xl border border-violet-100 bg-violet-50/50 p-3">
                      <p className="font-bold text-[#1E1B4B] mb-1">Detected Speech Transcript:</p>
                      <p className="text-slate-700 leading-relaxed">{data.media_forensics.transcript}</p>
                    </div>
                  )}
                  <TechnicalToggle>
                    <div className="grid grid-cols-2 gap-2 font-mono">
                      <div className="rounded-lg bg-violet-50/60 p-2.5 border border-violet-100">
                        <span className="text-slate-500 block">Format / Codec</span>
                        <span className="text-[#1E1B4B] font-semibold">
                          {data.media_forensics.container_format} ({data.media_forensics.codec || "—"})
                        </span>
                      </div>
                      <div className="rounded-lg bg-violet-50/60 p-2.5 border border-violet-100">
                        <span className="text-slate-500 block">Duration</span>
                        <span className="text-[#1E1B4B] font-semibold">
                          {data.media_forensics.duration_seconds ?? "—"} sec
                        </span>
                      </div>
                      <div className="rounded-lg bg-violet-50/60 p-2.5 border border-violet-100">
                        <span className="text-slate-500 block">Software / Encoder</span>
                        <span className="text-[#1E1B4B]">{data.media_forensics.encoder_software || "None"}</span>
                      </div>
                      <div className="rounded-lg bg-violet-50/60 p-2.5 border border-violet-100">
                        <span className="text-slate-500 block">Recorded Date</span>
                        <span className="text-[#1E1B4B]">{data.media_forensics.creation_time || "Not present"}</span>
                      </div>
                    </div>
                  </TechnicalToggle>
                </CardContent>
              </Card>

              {data.ai_detection_results.map((ai) => (
                <Card key={ai.id}>
                  <CardHeader>
                    <CardTitle className="flex items-center justify-between">
                      <span className="flex items-center gap-2">
                        <Sparkles className="h-4 w-4 text-violet-600" />
                        Deepfake &amp; Synthetic Media Assessment
                      </span>
                      <Badge variant={ai.detection_label === "likely_ai" ? "danger" : ai.detection_label === "likely_human" ? "success" : "purple"}>
                        {ai.detection_label.replace("_", " ")}
                      </Badge>
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3 text-xs">
                    <p className="text-sm text-slate-700 leading-relaxed">{ai.explanation}</p>
                    {ai.signals.length > 0 && (
                      <ul className="space-y-1 text-slate-600 bg-violet-50/50 border border-violet-100 rounded-xl p-3">
                        {ai.signals.map((s, i) => (
                          <li key={i}>• {s}</li>
                        ))}
                      </ul>
                    )}
                  </CardContent>
                </Card>
              ))}

              {data.geolocation_result && (
                <Card className="lg:col-span-2">
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <Globe2 className="h-4 w-4 text-teal-600" />
                      Video Geolocation Check
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3 text-xs">
                    <p className="text-sm text-slate-700">{data.geolocation_result.reasoning}</p>
                    <GeoMapPreview geo={data.geolocation_result} />
                  </CardContent>
                </Card>
              )}
            </div>
          )}

          {/* TEXT MODULES */}
          {data.content_type === "text" && (
            <div className="space-y-6">
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {data.text_analysis_result && (
                  <Card>
                    <CardHeader>
                      <CardTitle className="flex items-center gap-2">
                        <FileText className="h-4 w-4 text-violet-600" />
                        Checked Text &amp; Context
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-3 text-xs">
                      {data.text_analysis_result.article_url && (
                        <p className="text-violet-700 font-medium break-all">
                          Source Link: {data.text_analysis_result.article_url}
                        </p>
                      )}
                      <div className="rounded-xl border border-violet-100 bg-violet-50/40 p-3.5 text-slate-800 max-h-52 overflow-y-auto whitespace-pre-wrap leading-relaxed">
                        {data.text_analysis_result.submitted_text}
                      </div>
                      {data.text_analysis_result.contextual_analysis && (
                        <p className="text-sm text-slate-700 leading-relaxed">
                          {data.text_analysis_result.contextual_analysis}
                        </p>
                      )}
                    </CardContent>
                  </Card>
                )}

                {data.ai_detection_results.map((ai) => (
                  <Card key={ai.id}>
                    <CardHeader>
                      <CardTitle className="flex items-center justify-between">
                        <span className="flex items-center gap-2">
                          <Sparkles className="h-4 w-4 text-violet-600" />
                          Writing Style Check
                        </span>
                        <Badge variant={ai.detection_label === "likely_ai" ? "danger" : ai.detection_label === "likely_human" ? "success" : "purple"}>
                          {ai.detection_label.replace("_", " ")}
                        </Badge>
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-3 text-xs">
                      <p className="text-sm text-slate-700 leading-relaxed">{ai.explanation}</p>
                      {ai.signals.length > 0 && (
                        <ul className="space-y-1 text-slate-600 bg-violet-50/40 border border-violet-100 rounded-xl p-3">
                          {ai.signals.map((s, i) => (
                            <li key={i}>• {s}</li>
                          ))}
                        </ul>
                      )}
                    </CardContent>
                  </Card>
                ))}
              </div>

              <Card>
                <CardHeader>
                  <CardTitle>Individual Claims &amp; Reference Sources</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4 text-xs">
                  {data.extracted_claims.map((claim) => (
                    <div key={claim.id} className="rounded-2xl border border-violet-100 bg-violet-50/30 p-4 space-y-2">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <Badge variant="purple">{claim.claim_type}</Badge>
                        <Badge
                          variant={
                            claim.verification_status === "supported"
                              ? "success"
                              : claim.verification_status === "contradicted"
                                ? "danger"
                                : "default"
                          }
                        >
                          {claim.verification_status}
                        </Badge>
                      </div>
                      <p className="text-sm text-[#1E1B4B] font-semibold">{claim.claim_text}</p>
                      {claim.supporting_notes && <p className="text-slate-600">{claim.supporting_notes}</p>}
                      {claim.contradicting_notes && <p className="text-rose-700 font-medium">{claim.contradicting_notes}</p>}
                    </div>
                  ))}

                  {data.evidence_sources.length > 0 && (
                    <div className="pt-2 space-y-2">
                      <h4 className="text-sm font-bold text-[#1E1B4B]">Reference Links Found</h4>
                      {data.evidence_sources.map((src) => (
                        <div key={src.id} className="rounded-xl border border-violet-100 bg-white p-3.5 flex flex-col gap-1">
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-semibold text-[#1E1B4B]">{src.title}</span>
                            <Badge variant={src.stance === "supporting" ? "success" : src.stance === "contradicting" ? "danger" : "purple"}>
                              {src.stance}
                            </Badge>
                          </div>
                          {src.snippet && <p className="text-slate-600">{src.snippet}</p>}
                          <a
                            href={src.url}
                            target="_blank"
                            rel="noreferrer"
                            className="text-violet-700 font-medium hover:underline inline-flex items-center gap-1 break-all"
                          >
                            {src.url} <ExternalLink className="h-3 w-3 shrink-0" />
                          </a>
                        </div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>
          )}
        </motion.div>
      )}
    </DashboardLayout>
  );
}

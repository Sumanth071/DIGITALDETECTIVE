import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  AlertTriangle,
  ExternalLink,
  FileDown,
  FileText,
  Globe2,
  SearchCheck,
  ShieldCheck,
  Sparkles,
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
import { formatBytes, formatDate } from "@/lib/utils";
import type { InvestigationDetail } from "@/types";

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
      toast({ type: "success", title: "PDF Downloaded", description: "Investigation dossier exported." });
    } catch (err: any) {
      toast({ type: "error", title: "PDF Export Failed", description: err.message });
    }
  };

  return (
    <DashboardLayout
      title="Investigation Results"
      subtitle={data ? data.title : "Detailed module-by-module forensic findings"}
      actions={
        data?.final_report && (
          <>
            <Link to={`/reports/${data.id}`}>
              <Button size="sm" variant="outline">
                Unified Report View
              </Button>
            </Link>
            <Button size="sm" onClick={handleDownloadPdf}>
              <FileDown className="h-4 w-4" /> Export PDF
            </Button>
          </>
        )
      }
    >
      {error ? (
        <Card className="p-6 border-rose-500/40 text-rose-300 text-sm">{error}</Card>
      ) : loading || !data ? (
        <div className="space-y-4">
          <Skeleton className="h-36 w-full" />
          <Skeleton className="h-72 w-full" />
        </div>
      ) : (
        <div className="space-y-6">
          {data.is_demo_data && <DemoBanner />}

          {/* Final Synthesis Overview */}
          {data.final_report && (
            <Card className="border-cyan-500/25">
              <CardHeader>
                <div className="flex flex-wrap items-center justify-between gap-4">
                  <div>
                    <p className="text-xs font-mono text-slate-400">
                      ID: {data.id} • {formatDate(data.created_at)}
                    </p>
                    <CardTitle className="text-lg mt-1">Evidence Synthesis Verdict</CardTitle>
                  </div>
                  <div className="flex flex-wrap items-center gap-3">
                    <VerdictBadge verdict={data.final_report.verdict_category} size="lg" />
                    <Badge variant="cyan">
                      Evidence Confidence: {data.final_report.confidence_level}
                      {data.final_report.evidence_confidence_score !== null &&
                      data.final_report.evidence_confidence_score !== undefined
                        ? ` (${data.final_report.evidence_confidence_score}/100)`
                        : ""}
                    </Badge>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                <p className="text-sm text-slate-200 leading-relaxed">
                  {data.final_report.overall_assessment}
                </p>
                <ConfidenceMeter
                  confidenceLevel={data.final_report.confidence_level}
                  evidenceScore={data.final_report.evidence_confidence_score}
                  detectorScore={data.ai_detection_results[0]?.probability_score}
                  detectorLabel={data.ai_detection_results[0]?.detection_label}
                />
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
                  <div className="rounded-xl border border-emerald-500/25 bg-emerald-950/15 p-3.5">
                    <p className="font-semibold text-emerald-300 mb-2">Supporting Evidence</p>
                    {data.final_report.supporting_evidence.length ? (
                      <ul className="space-y-1.5 text-slate-300">
                        {data.final_report.supporting_evidence.map((s, i) => (
                          <li key={i}>• {s}</li>
                        ))}
                      </ul>
                    ) : (
                      <p className="text-slate-500">None recorded.</p>
                    )}
                  </div>
                  <div className="rounded-xl border border-amber-500/25 bg-amber-950/15 p-3.5">
                    <p className="font-semibold text-amber-300 mb-2">Conflicting Evidence</p>
                    {data.final_report.conflicting_evidence.length ? (
                      <ul className="space-y-1.5 text-slate-300">
                        {data.final_report.conflicting_evidence.map((s, i) => (
                          <li key={i}>• {s}</li>
                        ))}
                      </ul>
                    ) : (
                      <p className="text-slate-500">No conflicts detected.</p>
                    )}
                  </div>
                  <div className="rounded-xl border border-slate-700 bg-navy-900/60 p-3.5">
                    <p className="font-semibold text-slate-200 mb-2">Missing Evidence</p>
                    {data.final_report.missing_evidence.length ? (
                      <ul className="space-y-1.5 text-slate-400">
                        {data.final_report.missing_evidence.map((s, i) => (
                          <li key={i}>• {s}</li>
                        ))}
                      </ul>
                    ) : (
                      <p className="text-slate-500">None noted.</p>
                    )}
                  </div>
                </div>
              </CardContent>
            </Card>
          )}

          {/* IMAGE INVESTIGATION MODULES */}
          {data.content_type === "image" && (
            <>
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Media Preview + Metadata */}
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <ShieldCheck className="h-4 w-4 text-cyan-400" />
                      Step 1: Image Metadata &amp; Local Forensics
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    {data.uploaded_media && (
                      <>
                        <ProtectedImage
                          mediaId={data.uploaded_media.id}
                          alt={data.uploaded_media.original_filename}
                          className="max-h-64 w-full"
                        />
                        <div className="grid grid-cols-2 gap-2 text-xs font-mono bg-navy-950/70 rounded-xl p-3 border border-slate-800">
                          <div>
                            <span className="text-slate-500 block">Dimensions</span>
                            <span className="text-slate-200">
                              {data.uploaded_media.width || "?"} × {data.uploaded_media.height || "?"}
                            </span>
                          </div>
                          <div>
                            <span className="text-slate-500 block">File Size</span>
                            <span className="text-slate-200">
                              {formatBytes(data.uploaded_media.file_size_bytes)}
                            </span>
                          </div>
                          <div className="col-span-2 truncate">
                            <span className="text-slate-500 block">SHA-256</span>
                            <span className="text-cyan-300">{data.uploaded_media.sha256_hash}</span>
                          </div>
                        </div>
                      </>
                    )}

                    {data.image_metadata && (
                      <div className="space-y-3 text-xs">
                        <div className="grid grid-cols-2 gap-2">
                          <div className="rounded-lg bg-navy-900/70 p-2.5 border border-slate-800">
                            <span className="text-slate-500 block">EXIF Present</span>
                            <span className="text-slate-100 font-semibold">
                              {data.image_metadata.exif_present ? "Yes" : "No (Stripped/Absent)"}
                            </span>
                          </div>
                          <div className="rounded-lg bg-navy-900/70 p-2.5 border border-slate-800">
                            <span className="text-slate-500 block">ELA Residual Score</span>
                            <span className="text-slate-100 font-semibold">
                              {data.image_metadata.ela_score ?? "N/A"} / 100
                            </span>
                          </div>
                          <div className="rounded-lg bg-navy-900/70 p-2.5 border border-slate-800">
                            <span className="text-slate-500 block">Camera</span>
                            <span className="text-slate-100">
                              {[data.image_metadata.camera_make, data.image_metadata.camera_model]
                                .filter(Boolean)
                                .join(" ") || "Not recorded"}
                            </span>
                          </div>
                          <div className="rounded-lg bg-navy-900/70 p-2.5 border border-slate-800">
                            <span className="text-slate-500 block">Software Tag</span>
                            <span className="text-slate-100">
                              {data.image_metadata.software_used || "None"}
                            </span>
                          </div>
                        </div>
                        {data.image_metadata.inconsistencies.length > 0 && (
                          <div className="rounded-xl border border-amber-500/35 bg-amber-500/10 p-3 text-amber-200">
                            <p className="font-semibold mb-1">Metadata Inconsistencies / Flags:</p>
                            <ul className="space-y-1">
                              {data.image_metadata.inconsistencies.map((inc, i) => (
                                <li key={i}>• {inc}</li>
                              ))}
                            </ul>
                          </div>
                        )}
                        <p className="text-slate-400 leading-relaxed">{data.image_metadata.forensic_notes}</p>
                      </div>
                    )}
                  </CardContent>
                </Card>

                {/* Reverse Image Search */}
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center justify-between">
                      <span className="flex items-center gap-2">
                        <SearchCheck className="h-4 w-4 text-cyan-400" />
                        Step 2: Reverse Image Search
                      </span>
                      {data.reverse_search_results.some((r) => r.is_demo) && (
                        <Badge variant="demo">DEMO DATA</Badge>
                      )}
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    {data.reverse_search_results.map((r) => (
                      <div
                        key={r.id}
                        className={`rounded-xl border p-3.5 text-xs space-y-1.5 ${
                          r.context_mismatch
                            ? "border-orange-500/50 bg-orange-950/20"
                            : "border-slate-800 bg-navy-900/60"
                        }`}
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="font-semibold text-white">{r.provider}</span>
                          <div className="flex items-center gap-2">
                            <Badge variant={r.match_type === "exact" ? "cyan" : "default"}>
                              {r.match_type.replace("_", " ")}
                            </Badge>
                            {r.context_mismatch && (
                              <Badge variant="warning">
                                <AlertTriangle className="h-3 w-3" /> Context Mismatch
                              </Badge>
                            )}
                          </div>
                        </div>
                        {r.page_title && <p className="text-slate-200 font-medium">{r.page_title}</p>}
                        <div className="flex flex-wrap gap-3 text-slate-400">
                          {r.domain && <span>Domain: {r.domain}</span>}
                          {r.publication_date && <span>Date: {r.publication_date}</span>}
                          {r.similarity_score !== null && r.similarity_score !== undefined && (
                            <span>Similarity: {Math.round(r.similarity_score * 100)}%</span>
                          )}
                        </div>
                        {r.context_notes && <p className="text-slate-300">{r.context_notes}</p>}
                        {r.source_url && (
                          <a
                            href={r.source_url}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1 text-cyan-400 hover:underline break-all"
                          >
                            {r.source_url} <ExternalLink className="h-3 w-3 shrink-0" />
                          </a>
                        )}
                      </div>
                    ))}
                  </CardContent>
                </Card>
              </div>

              {/* Geolocation + AI Image Detection */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {data.geolocation_result && (
                  <Card>
                    <CardHeader>
                      <CardTitle className="flex items-center justify-between">
                        <span className="flex items-center gap-2">
                          <Globe2 className="h-4 w-4 text-teal-400" />
                          Step 3: Geolocation Estimation
                        </span>
                        {data.geolocation_result.is_demo && <Badge variant="demo">DEMO DATA</Badge>}
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-4 text-xs">
                      <div className="grid grid-cols-3 gap-2">
                        <div className="rounded-lg bg-navy-900/70 p-2.5 border border-slate-800">
                          <span className="text-slate-500 block">Country</span>
                          <span className="text-slate-100 font-medium">
                            {data.geolocation_result.possible_country || "Undetermined"}
                          </span>
                        </div>
                        <div className="rounded-lg bg-navy-900/70 p-2.5 border border-slate-800">
                          <span className="text-slate-500 block">Region / City</span>
                          <span className="text-slate-100 font-medium">
                            {[data.geolocation_result.possible_city, data.geolocation_result.possible_region]
                              .filter(Boolean)
                              .join(", ") || "Insufficient clues"}
                          </span>
                        </div>
                        <div className="rounded-lg bg-navy-900/70 p-2.5 border border-slate-800">
                          <span className="text-slate-500 block">Confidence</span>
                          <span className="text-cyan-300 font-semibold capitalize">
                            {data.geolocation_result.confidence_level}
                          </span>
                        </div>
                      </div>

                      <GeoMapPreview geo={data.geolocation_result} />

                      {data.geolocation_result.visual_clues.length > 0 && (
                        <div>
                          <p className="font-semibold text-slate-200 mb-1">Visual Clues Observed:</p>
                          <ul className="space-y-1 text-slate-300">
                            {data.geolocation_result.visual_clues.map((clue, i) => (
                              <li key={i}>• {clue}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                      {data.geolocation_result.reasoning && (
                        <p className="text-slate-300">{data.geolocation_result.reasoning}</p>
                      )}
                      {data.geolocation_result.limitations && (
                        <p className="text-slate-400 italic">{data.geolocation_result.limitations}</p>
                      )}
                    </CardContent>
                  </Card>
                )}

                {data.ai_detection_results.map((ai) => (
                  <Card key={ai.id}>
                    <CardHeader>
                      <CardTitle className="flex items-center justify-between">
                        <span className="flex items-center gap-2">
                          <Sparkles className="h-4 w-4 text-rose-400" />
                          Step 4: AI Image Detection
                        </span>
                        {ai.is_demo && <Badge variant="demo">DEMO DATA</Badge>}
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-4 text-xs">
                      <div className="grid grid-cols-3 gap-2">
                        <div className="rounded-lg bg-navy-900/70 p-2.5 border border-slate-800">
                          <span className="text-slate-500 block">Model</span>
                          <span className="text-slate-100 font-medium">{ai.model_name}</span>
                        </div>
                        <div className="rounded-lg bg-navy-900/70 p-2.5 border border-slate-800">
                          <span className="text-slate-500 block">Result</span>
                          <span className="text-cyan-300 font-semibold uppercase">
                            {ai.detection_label.replace("_", " ")}
                          </span>
                        </div>
                        <div className="rounded-lg bg-navy-900/70 p-2.5 border border-slate-800">
                          <span className="text-slate-500 block">Detector Score</span>
                          <span className="text-slate-100 font-mono font-semibold">
                            {ai.probability_score !== null && ai.probability_score !== undefined
                              ? `${Math.round(ai.probability_score * 100)}%`
                              : "N/A"}
                          </span>
                        </div>
                      </div>
                      {ai.explanation && <p className="text-slate-200 leading-relaxed">{ai.explanation}</p>}
                      {ai.signals.length > 0 && (
                        <div>
                          <p className="font-semibold text-slate-200 mb-1">Forensic Signals:</p>
                          <ul className="space-y-1 text-slate-300">
                            {ai.signals.map((s, i) => (
                              <li key={i}>• {s}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                      {ai.limitations && (
                        <div className="rounded-lg border border-slate-800 bg-navy-950/70 p-3 text-slate-400">
                          <strong className="text-slate-300">Limitations:</strong> {ai.limitations}
                        </div>
                      )}
                    </CardContent>
                  </Card>
                ))}
              </div>
            </>
          )}

          {/* TEXT INVESTIGATION MODULES */}
          {data.content_type === "text" && (
            <div className="space-y-6">
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {data.text_analysis_result && (
                  <Card>
                    <CardHeader>
                      <CardTitle className="flex items-center gap-2">
                        <FileText className="h-4 w-4 text-cyan-400" />
                        Submitted Text &amp; Context
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-3 text-xs">
                      {data.text_analysis_result.article_url && (
                        <p className="text-cyan-400 break-all">
                          Source URL: {data.text_analysis_result.article_url}
                        </p>
                      )}
                      <div className="rounded-xl border border-slate-800 bg-navy-950/80 p-3.5 text-slate-200 max-h-56 overflow-y-auto whitespace-pre-wrap leading-relaxed">
                        {data.text_analysis_result.submitted_text}
                      </div>
                      {data.text_analysis_result.contextual_analysis && (
                        <p className="text-slate-300 leading-relaxed">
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
                          <Sparkles className="h-4 w-4 text-cyan-400" />
                          AI-Generated Text Assessment
                        </span>
                        {ai.is_demo && <Badge variant="demo">DEMO DATA</Badge>}
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-3 text-xs">
                      <div className="grid grid-cols-3 gap-2">
                        <div className="rounded-lg bg-navy-900/70 p-2.5 border border-slate-800">
                          <span className="text-slate-500 block">Provider</span>
                          <span className="text-slate-100">{ai.provider}</span>
                        </div>
                        <div className="rounded-lg bg-navy-900/70 p-2.5 border border-slate-800">
                          <span className="text-slate-500 block">Label</span>
                          <span className="text-cyan-300 font-semibold uppercase">
                            {ai.detection_label.replace("_", " ")}
                          </span>
                        </div>
                        <div className="rounded-lg bg-navy-900/70 p-2.5 border border-slate-800">
                          <span className="text-slate-500 block">Score</span>
                          <span className="text-slate-100 font-mono">
                            {ai.probability_score !== null && ai.probability_score !== undefined
                              ? `${Math.round(ai.probability_score * 100)}%`
                              : "N/A"}
                          </span>
                        </div>
                      </div>
                      {ai.explanation && <p className="text-slate-200">{ai.explanation}</p>}
                      {ai.limitations && (
                        <p className="text-amber-300/90 bg-amber-500/10 border border-amber-500/30 rounded-lg p-2.5">
                          {ai.limitations}
                        </p>
                      )}
                    </CardContent>
                  </Card>
                ))}
              </div>

              <Card>
                <CardHeader>
                  <CardTitle>Extracted Claims &amp; Reference Sources</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4 text-xs">
                  {data.extracted_claims.map((claim) => (
                    <div
                      key={claim.id}
                      className="rounded-xl border border-slate-800 bg-navy-900/60 p-4 space-y-2"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <Badge variant="cyan">{claim.claim_type}</Badge>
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
                      <p className="text-sm text-white font-medium">{claim.claim_text}</p>
                      {claim.supporting_notes && (
                        <p className="text-slate-300">{claim.supporting_notes}</p>
                      )}
                      {claim.contradicting_notes && (
                        <p className="text-rose-300">{claim.contradicting_notes}</p>
                      )}
                    </div>
                  ))}

                  {data.evidence_sources.length > 0 && (
                    <div className="pt-2 space-y-2">
                      <h4 className="text-sm font-semibold text-white">Discovered Sources</h4>
                      {data.evidence_sources.map((src) => (
                        <div
                          key={src.id}
                          className="rounded-xl border border-slate-800 bg-navy-950/60 p-3 flex flex-col gap-1"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-medium text-slate-100">{src.title}</span>
                            <Badge
                              variant={
                                src.stance === "supporting"
                                  ? "success"
                                  : src.stance === "contradicting"
                                    ? "danger"
                                    : "default"
                              }
                            >
                              {src.stance}
                            </Badge>
                          </div>
                          {src.snippet && <p className="text-slate-400">{src.snippet}</p>}
                          <a
                            href={src.url}
                            target="_blank"
                            rel="noreferrer"
                            className="text-cyan-400 hover:underline inline-flex items-center gap-1 break-all"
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
        </div>
      )}
    </DashboardLayout>
  );
}

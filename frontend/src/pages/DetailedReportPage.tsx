import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ExternalLink, FileDown, ShieldCheck } from "lucide-react";
import { DashboardLayout } from "@/components/layout/DashboardLayout";
import { ConfidenceMeter } from "@/components/ConfidenceMeter";
import { DemoBanner } from "@/components/DemoBanner";
import { GeoMapPreview } from "@/components/GeoMapPreview";
import { ProtectedImage } from "@/components/ProtectedImage";
import { VerdictBadge } from "@/components/VerdictBadge";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Skeleton } from "@/components/ui/primitives";
import { useToast } from "@/context/ToastContext";
import { api } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import type { UnifiedReport } from "@/types";

export function DetailedReportPage() {
  const { id } = useParams<{ id: string }>();
  const { toast } = useToast();
  const [report, setReport] = useState<UnifiedReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    api
      .getReport(id)
      .then(setReport)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [id]);

  const handlePdf = async () => {
    if (!report) return;
    try {
      await api.downloadReportPdf(report.investigation_id);
      toast({ type: "success", title: "PDF Exported", description: "Report downloaded." });
    } catch (err: any) {
      toast({ type: "error", title: "Export Failed", description: err.message });
    }
  };

  return (
    <DashboardLayout
      title="Unified Investigation Report"
      subtitle={report ? `Dossier ID: ${report.report_id}` : "Loading investigation report"}
      actions={
        report && (
          <>
            <Link to={`/investigations/${report.investigation_id}/results`}>
              <Button size="sm" variant="secondary">
                Module Inspector
              </Button>
            </Link>
            <Button size="sm" onClick={handlePdf}>
              <FileDown className="h-4 w-4" /> Download PDF
            </Button>
          </>
        )
      }
    >
      {error ? (
        <Card className="p-6 border-rose-500/40 text-rose-300 text-sm">{error}</Card>
      ) : loading || !report ? (
        <div className="space-y-4">
          <Skeleton className="h-40 w-full" />
          <Skeleton className="h-72 w-full" />
        </div>
      ) : (
        <div className="space-y-6">
          {report.is_demo_data && <DemoBanner />}

          {/* Executive Dossier Header */}
          <Card className="border-cyan-500/30">
            <CardHeader>
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <div className="flex items-center gap-2 text-xs font-mono text-cyan-400">
                    <ShieldCheck className="h-4 w-4" />
                    <span>INVESTIGATION DOSSIER</span>
                  </div>
                  <h2 className="text-xl font-bold text-white mt-1">{report.title}</h2>
                  <p className="text-xs text-slate-400 font-mono mt-1">
                    Investigation ID: {report.investigation_id} • Analyzed: {formatDate(report.analysis_timestamp)}
                  </p>
                </div>
                <div className="flex flex-col items-end gap-2">
                  <VerdictBadge verdict={report.final_report.verdict_category} size="lg" />
                  <Badge variant="cyan">
                    Confidence: {report.final_report.confidence_level}
                    {report.final_report.evidence_confidence_score !== null &&
                    report.final_report.evidence_confidence_score !== undefined
                      ? ` (${report.final_report.evidence_confidence_score}/100)`
                      : ""}
                  </Badge>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-5">
              <div className="rounded-xl border border-slate-800 bg-navy-950/70 p-4">
                <p className="text-xs font-mono uppercase tracking-wider text-slate-400 mb-1.5">
                  Overall Assessment
                </p>
                <p className="text-sm text-slate-100 leading-relaxed">
                  {report.final_report.overall_assessment}
                </p>
              </div>

              <ConfidenceMeter
                confidenceLevel={report.final_report.confidence_level}
                evidenceScore={report.final_report.evidence_confidence_score}
                detectorScore={report.ai_detection_results[0]?.probability_score}
                detectorLabel={report.ai_detection_results[0]?.detection_label}
              />

              {report.uploaded_media && (
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 items-center">
                  <ProtectedImage
                    mediaId={report.uploaded_media.id}
                    alt={report.uploaded_media.original_filename}
                    className="max-h-56 w-full"
                  />
                  <div className="md:col-span-2 space-y-2 text-xs">
                    <p className="text-slate-300">
                      <strong className="text-white">Submitted File:</strong>{" "}
                      {report.uploaded_media.original_filename}
                    </p>
                    <p className="text-slate-300 font-mono break-all">
                      <strong className="text-white font-sans">SHA-256:</strong>{" "}
                      {report.uploaded_media.sha256_hash}
                    </p>
                    {report.submitted_context && (
                      <p className="text-slate-300">
                        <strong className="text-white">Submitted Context:</strong> {report.submitted_context}
                      </p>
                    )}
                  </div>
                </div>
              )}

              {report.text_analysis_result && (
                <div className="rounded-xl border border-slate-800 bg-navy-950/60 p-4 text-xs">
                  <p className="font-semibold text-slate-300 mb-1.5">Submitted Text Excerpt</p>
                  <p className="text-slate-200 whitespace-pre-wrap max-h-40 overflow-y-auto">
                    {report.text_analysis_result.submitted_text}
                  </p>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Findings Grid */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {report.reverse_search_results.length > 0 && (
              <Card>
                <CardHeader>
                  <CardTitle>Reverse Image Search Findings</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3 text-xs">
                  {report.reverse_search_results.map((r) => (
                    <div key={r.id} className="rounded-lg border border-slate-800 bg-navy-900/60 p-3 space-y-1">
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-white">{r.provider}</span>
                        <Badge variant={r.context_mismatch ? "warning" : "default"}>
                          {r.context_mismatch ? "Context Mismatch" : r.match_type}
                        </Badge>
                      </div>
                      {r.page_title && <p className="text-slate-200">{r.page_title}</p>}
                      {r.context_notes && <p className="text-slate-400">{r.context_notes}</p>}
                      {r.source_url && (
                        <a
                          href={r.source_url}
                          target="_blank"
                          rel="noreferrer"
                          className="text-cyan-400 hover:underline inline-flex items-center gap-1 break-all"
                        >
                          {r.source_url} <ExternalLink className="h-3 w-3 shrink-0" />
                        </a>
                      )}
                    </div>
                  ))}
                </CardContent>
              </Card>
            )}

            {report.geolocation_result && (
              <Card>
                <CardHeader>
                  <CardTitle>Geolocation Findings</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3 text-xs">
                  <p className="text-slate-200">
                    <strong>Estimated Area:</strong>{" "}
                    {[
                      report.geolocation_result.possible_city,
                      report.geolocation_result.possible_region,
                      report.geolocation_result.possible_country,
                    ]
                      .filter(Boolean)
                      .join(", ") || "Undetermined"}
                  </p>
                  <GeoMapPreview geo={report.geolocation_result} />
                  {report.geolocation_result.reasoning && (
                    <p className="text-slate-300">{report.geolocation_result.reasoning}</p>
                  )}
                </CardContent>
              </Card>
            )}

            {report.ai_detection_results.length > 0 && (
              <Card>
                <CardHeader>
                  <CardTitle>AI Detection Findings</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3 text-xs">
                  {report.ai_detection_results.map((ai) => (
                    <div key={ai.id} className="rounded-lg border border-slate-800 bg-navy-900/60 p-3 space-y-1.5">
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-white">
                          {ai.provider} ({ai.model_name})
                        </span>
                        <Badge variant={ai.is_demo ? "demo" : "cyan"}>{ai.detection_label}</Badge>
                      </div>
                      <p className="text-slate-300">{ai.explanation}</p>
                      <p className="text-slate-400 italic">{ai.limitations}</p>
                    </div>
                  ))}
                </CardContent>
              </Card>
            )}

            {report.evidence_sources.length > 0 && (
              <Card>
                <CardHeader>
                  <CardTitle>Evidence Sources</CardTitle>
                </CardHeader>
                <CardContent className="space-y-2.5 text-xs">
                  {report.evidence_sources.map((src) => (
                    <div key={src.id} className="rounded-lg border border-slate-800 bg-navy-900/60 p-3">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-medium text-white">{src.title}</span>
                        <Badge>{src.stance}</Badge>
                      </div>
                      <a
                        href={src.url}
                        target="_blank"
                        rel="noreferrer"
                        className="text-cyan-400 hover:underline mt-1 inline-flex items-center gap-1 break-all"
                      >
                        {src.url} <ExternalLink className="h-3 w-3 shrink-0" />
                      </a>
                    </div>
                  ))}
                </CardContent>
              </Card>
            )}
          </div>

          {/* Limitations & Next Steps */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle>Investigation Limitations</CardTitle>
              </CardHeader>
              <CardContent>
                <ul className="space-y-1.5 text-xs text-slate-300">
                  {report.final_report.limitations.map((item, i) => (
                    <li key={i}>• {item}</li>
                  ))}
                </ul>
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Recommended Next Verification Steps</CardTitle>
              </CardHeader>
              <CardContent>
                <ul className="space-y-1.5 text-xs text-slate-300">
                  {report.final_report.recommended_next_steps.map((item, i) => (
                    <li key={i}>• {item}</li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}

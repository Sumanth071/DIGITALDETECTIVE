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
import { PROJECT_FULL_TITLE } from "@/lib/constants";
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
      toast({ type: "success", title: "PDF Exported", description: "GeoTraceAI report downloaded." });
    } catch (err: any) {
      toast({ type: "error", title: "Export Failed", description: err.message });
    }
  };

  const plain = report?.final_report.plain_english_summary;

  return (
    <DashboardLayout
      title="Unified Verification Report"
      subtitle={report ? `${PROJECT_FULL_TITLE} • Report #${report.report_id.slice(0, 8)}` : "Loading report"}
      actions={
        report && (
          <>
            <Link to={`/investigations/${report.investigation_id}/results`}>
              <Button size="sm" variant="secondary">
                Interactive Summary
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
        <Card className="p-6 border-rose-200 bg-rose-50 text-rose-700 text-sm">{error}</Card>
      ) : loading || !report ? (
        <div className="space-y-4">
          <Skeleton className="h-40 w-full" />
          <Skeleton className="h-72 w-full" />
        </div>
      ) : (
        <div className="space-y-6">
          {report.is_demo_data && <DemoBanner />}

          <Card className="border-violet-200">
            <CardHeader>
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-violet-700">
                    <ShieldCheck className="h-4 w-4 text-teal-600" />
                    <span>GeoTraceAI Official Verification Dossier</span>
                  </div>
                  <h2 className="text-xl font-display font-bold text-[#1E1B4B] mt-1">{report.title}</h2>
                  <p className="text-xs text-slate-500 font-mono mt-1">
                    Case ID: {report.investigation_id} • Analyzed: {formatDate(report.analysis_timestamp)}
                  </p>
                </div>
                <div className="flex flex-col items-end gap-2">
                  <VerdictBadge verdict={report.final_report.verdict_category} size="lg" plain />
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-5">
              <div className="rounded-2xl border border-violet-100 bg-violet-50/50 p-4 space-y-2">
                <p className="text-xs font-bold uppercase tracking-wider text-violet-800">
                  Plain-English Conclusion
                </p>
                <p className="text-sm text-[#1E1B4B] leading-relaxed">
                  {report.final_report.overall_assessment}
                </p>
                {plain?.authenticity_answer && (
                  <p className="text-xs text-slate-700">
                    <strong>Authenticity:</strong> {plain.authenticity_answer}
                  </p>
                )}
                {plain?.location_answer && (
                  <p className="text-xs text-slate-700">
                    <strong>Location:</strong> {plain.location_answer}
                  </p>
                )}
                {plain?.user_takeaway && (
                  <p className="text-xs text-teal-900 font-medium">
                    <strong>Key Takeaway:</strong> {plain.user_takeaway}
                  </p>
                )}
              </div>

              <ConfidenceMeter
                confidenceLevel={report.final_report.confidence_level}
                evidenceScore={report.final_report.evidence_confidence_score}
              />

              {report.uploaded_media && report.content_type === "image" && (
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 items-center">
                  <ProtectedImage
                    mediaId={report.uploaded_media.id}
                    alt={report.uploaded_media.original_filename}
                    className="max-h-56 w-full"
                  />
                  <div className="md:col-span-2 space-y-2 text-xs text-slate-700">
                    <p>
                      <strong className="text-[#1E1B4B]">File:</strong> {report.uploaded_media.original_filename}
                    </p>
                    <p className="font-mono break-all">
                      <strong className="text-[#1E1B4B] font-sans">SHA-256:</strong> {report.uploaded_media.sha256_hash}
                    </p>
                    {report.submitted_context && (
                      <p>
                        <strong className="text-[#1E1B4B]">Caption Checked:</strong> {report.submitted_context}
                      </p>
                    )}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {report.geolocation_result && (
              <Card>
                <CardHeader>
                  <CardTitle>Geolocation Findings</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3 text-xs">
                  <GeoMapPreview geo={report.geolocation_result} />
                  {report.geolocation_result.reasoning && (
                    <p className="text-slate-700">{report.geolocation_result.reasoning}</p>
                  )}
                </CardContent>
              </Card>
            )}

            {report.ai_detection_results.length > 0 && (
              <Card>
                <CardHeader>
                  <CardTitle>AI &amp; Deepfake Findings</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3 text-xs">
                  {report.ai_detection_results.map((ai) => (
                    <div key={ai.id} className="rounded-xl border border-violet-100 bg-violet-50/40 p-3 space-y-1.5">
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-[#1E1B4B]">{ai.provider}</span>
                        <Badge variant="purple">{ai.detection_label.replace("_", " ")}</Badge>
                      </div>
                      <p className="text-slate-700">{ai.explanation}</p>
                      {ai.limitations && <p className="text-slate-500 italic">{ai.limitations}</p>}
                    </div>
                  ))}
                </CardContent>
              </Card>
            )}

            {report.evidence_sources.length > 0 && (
              <Card>
                <CardHeader>
                  <CardTitle>Reference Sources</CardTitle>
                </CardHeader>
                <CardContent className="space-y-2.5 text-xs">
                  {report.evidence_sources.map((src) => (
                    <div key={src.id} className="rounded-xl border border-violet-100 bg-white p-3">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-[#1E1B4B]">{src.title}</span>
                        <Badge>{src.stance}</Badge>
                      </div>
                      <a
                        href={src.url}
                        target="_blank"
                        rel="noreferrer"
                        className="text-violet-700 hover:underline mt-1 inline-flex items-center gap-1 break-all"
                      >
                        {src.url} <ExternalLink className="h-3 w-3 shrink-0" />
                      </a>
                    </div>
                  ))}
                </CardContent>
              </Card>
            )}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle>Important Limitations</CardTitle>
              </CardHeader>
              <CardContent>
                <ul className="space-y-1.5 text-xs text-slate-600">
                  {report.final_report.limitations.map((item, i) => (
                    <li key={i}>• {item}</li>
                  ))}
                </ul>
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Recommended Next Steps</CardTitle>
              </CardHeader>
              <CardContent>
                <ul className="space-y-1.5 text-xs text-slate-600">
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

import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { AlertCircle, ArrowRight, CheckCircle2, Loader2 } from "lucide-react";
import { DashboardLayout } from "@/components/layout/DashboardLayout";
import { PipelineStepper } from "@/components/PipelineStepper";
import { VerdictBadge } from "@/components/VerdictBadge";
import { Button, Card, CardContent, CardHeader, CardTitle, Progress, Skeleton } from "@/components/ui/primitives";
import { api } from "@/lib/api";
import type { InvestigationDetail } from "@/types";

export function AnalysisProgressPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [data, setData] = useState<InvestigationDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    let active = true;
    let timer: number | undefined;

    const poll = async () => {
      try {
        const res = await api.getInvestigation(id);
        if (!active) return;
        setData(res);
        if (res.status === "processing" || res.status === "pending") {
          timer = window.setTimeout(poll, 1000);
        }
      } catch (err: any) {
        if (active) setError(err.message || "Unable to fetch analysis progress.");
      }
    };

    poll();
    return () => {
      active = false;
      if (timer) window.clearTimeout(timer);
    };
  }, [id]);

  const isComplete = data?.status === "completed";
  const isFailed = data?.status === "failed";

  return (
    <DashboardLayout
      title="Verification Progress"
      subtitle={data ? data.title : "Tracking real-time pipeline steps"}
    >
      {error ? (
        <Card className="p-6 border-rose-200 bg-rose-50">
          <div className="flex items-center gap-3 text-rose-700">
            <AlertCircle className="h-5 w-5" />
            <p className="text-sm font-medium">{error}</p>
          </div>
        </Card>
      ) : !data ? (
        <div className="space-y-4">
          <Skeleton className="h-28 w-full" />
          <Skeleton className="h-44 w-full" />
        </div>
      ) : (
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    {isComplete ? (
                      <CheckCircle2 className="h-5 w-5 text-teal-600" />
                    ) : isFailed ? (
                      <AlertCircle className="h-5 w-5 text-rose-600" />
                    ) : (
                      <Loader2 className="h-5 w-5 animate-spin text-violet-600" />
                    )}
                    <span>
                      {isComplete
                        ? "Verification Complete"
                        : isFailed
                          ? "Verification Failed"
                          : `Running Step: ${data.current_stage.replace(/_/g, " ")}`}
                    </span>
                  </CardTitle>
                  <p className="text-xs text-slate-500 font-mono mt-1">
                    Case ID: {data.id} • Type: {data.content_type.toUpperCase()}
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  {data.final_report && <VerdictBadge verdict={data.final_report.verdict_category} size="lg" plain />}
                  <span className="font-mono text-lg font-bold text-violet-700">
                    {data.progress_percent}%
                  </span>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-6">
              <Progress value={data.progress_percent} />

              <PipelineStepper
                contentType={data.content_type}
                stagesStatus={data.stages_status}
                overallStatus={data.status}
              />

              {isFailed && (
                <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
                  {data.error_message || "An unexpected error occurred during verification."}
                </div>
              )}

              {isComplete && (
                <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-teal-200 bg-teal-50/70 p-4">
                  <p className="text-sm font-medium text-teal-900">
                    All checks and plain-English evidence synthesis are complete.
                  </p>
                  <div className="flex flex-wrap gap-3">
                    <Button onClick={() => navigate(`/investigations/${data.id}/results`)}>
                      View Easy-to-Read Results <ArrowRight className="h-4 w-4" />
                    </Button>
                    <Link to={`/reports/${data.id}`}>
                      <Button variant="outline">Open Full Report</Button>
                    </Link>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </DashboardLayout>
  );
}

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
          timer = window.setTimeout(poll, 1200);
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
      title="Analysis Orchestration Progress"
      subtitle={data ? data.title : "Tracking real-time pipeline execution"}
    >
      {error ? (
        <Card className="p-6 border-rose-500/40">
          <div className="flex items-center gap-3 text-rose-300">
            <AlertCircle className="h-5 w-5" />
            <p className="text-sm">{error}</p>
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
                      <CheckCircle2 className="h-5 w-5 text-emerald-400" />
                    ) : isFailed ? (
                      <AlertCircle className="h-5 w-5 text-rose-400" />
                    ) : (
                      <Loader2 className="h-5 w-5 animate-spin text-cyan-400" />
                    )}
                    <span>
                      {isComplete
                        ? "Verification Pipeline Completed"
                        : isFailed
                          ? "Pipeline Failed"
                          : `Executing Stage: ${data.current_stage.replace("_", " ")}`}
                    </span>
                  </CardTitle>
                  <p className="text-xs text-slate-400 font-mono mt-1">
                    Investigation ID: {data.id}
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  {data.final_report && <VerdictBadge verdict={data.final_report.verdict_category} size="lg" />}
                  <span className="font-mono text-lg font-bold text-cyan-300">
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
                <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300">
                  {data.error_message || "An unexpected error occurred during orchestration."}
                </div>
              )}

              {isComplete && (
                <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-4">
                  <p className="text-sm text-emerald-200">
                    All verification modules and final evidence synthesis are complete.
                  </p>
                  <div className="flex flex-wrap gap-3">
                    <Button onClick={() => navigate(`/investigations/${data.id}/results`)}>
                      View Module Breakdown <ArrowRight className="h-4 w-4" />
                    </Button>
                    <Link to={`/reports/${data.id}`}>
                      <Button variant="outline">Open Unified Report</Button>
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

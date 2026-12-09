import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { FileDown, FileText, Image as ImageIcon, Search, Trash2 } from "lucide-react";
import { DashboardLayout } from "@/components/layout/DashboardLayout";
import { VerdictBadge } from "@/components/VerdictBadge";
import { Badge, Button, Card, CardContent, Input, Skeleton } from "@/components/ui/primitives";
import { useToast } from "@/context/ToastContext";
import { api } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import type { InvestigationSummary } from "@/types";

export function InvestigationHistoryPage() {
  const { toast } = useToast();
  const [items, setItems] = useState<InvestigationSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState<"" | "image" | "text">("");

  const load = async (q = search, t = typeFilter) => {
    setLoading(true);
    try {
      const data = await api.listInvestigations({
        search: q.trim() || undefined,
        content_type: t || undefined,
      });
      setItems(data);
    } catch (err: any) {
      toast({ type: "error", title: "Load Failed", description: err.message });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [typeFilter]);

  const handleDelete = async (id: string) => {
    if (!window.confirm("Delete this investigation and its associated media permanently?")) return;
    try {
      await api.deleteInvestigation(id);
      setItems((prev) => prev.filter((item) => item.id !== id));
      toast({ type: "success", title: "Deleted", description: "Investigation removed." });
    } catch (err: any) {
      toast({ type: "error", title: "Delete Failed", description: err.message });
    }
  };

  const handlePdf = async (id: string) => {
    try {
      await api.downloadReportPdf(id);
    } catch (err: any) {
      toast({ type: "error", title: "PDF Export Failed", description: err.message });
    }
  };

  return (
    <DashboardLayout
      title="Investigation History"
      subtitle="Search, filter, open unified reports, export PDFs, or manage stored cases"
    >
      <Card className="mb-6">
        <CardContent className="p-4 flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="h-4 w-4 text-slate-500 absolute left-3 top-3" />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && load(search, typeFilter)}
              placeholder="Search investigations by title..."
              className="pl-9"
            />
          </div>
          <Button variant="secondary" onClick={() => load(search, typeFilter)}>
            Search
          </Button>
          <div className="flex items-center gap-1.5 rounded-lg border border-slate-800 bg-navy-950 p-1">
            {(
              [
                { value: "", label: "All" },
                { value: "image", label: "Images" },
                { value: "text", label: "Text" },
              ] as const
            ).map((opt) => (
              <button
                key={opt.label}
                onClick={() => setTypeFilter(opt.value)}
                className={`rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
                  typeFilter === opt.value
                    ? "bg-cyan-500/20 text-cyan-300 border border-cyan-500/40"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardContent className="p-0">
          {loading ? (
            <div className="p-5 space-y-3">
              <Skeleton className="h-16 w-full" />
              <Skeleton className="h-16 w-full" />
              <Skeleton className="h-16 w-full" />
            </div>
          ) : !items.length ? (
            <div className="p-12 text-center">
              <p className="text-sm font-medium text-slate-200">No matching investigations found</p>
              <p className="text-xs text-slate-400 mt-1">
                Try clearing filters or launching a new image or text investigation.
              </p>
            </div>
          ) : (
            <div className="divide-y divide-slate-800/80">
              {items.map((item) => (
                <div
                  key={item.id}
                  className="p-4 flex flex-wrap items-center justify-between gap-4 hover:bg-navy-900/40 transition-colors"
                >
                  <div className="flex items-center gap-3.5 min-w-0">
                    <div className="rounded-xl bg-navy-800 p-2.5 text-cyan-400 border border-slate-700/70">
                      {item.content_type === "image" ? (
                        <ImageIcon className="h-5 w-5" />
                      ) : (
                        <FileText className="h-5 w-5" />
                      )}
                    </div>
                    <div className="min-w-0">
                      <p className="text-sm font-semibold text-white truncate max-w-lg">{item.title}</p>
                      <div className="flex flex-wrap items-center gap-2 mt-1 text-xs text-slate-400 font-mono">
                        <span>{formatDate(item.created_at)}</span>
                        <span>•</span>
                        <span>ID: {item.id.slice(0, 8)}</span>
                        {item.is_demo_data && <Badge variant="demo">DEMO DATA</Badge>}
                      </div>
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-2.5">
                    {item.verdict_category ? (
                      <VerdictBadge verdict={item.verdict_category} />
                    ) : (
                      <Badge variant="cyan">{item.status}</Badge>
                    )}

                    <Link
                      to={
                        item.status === "completed"
                          ? `/reports/${item.id}`
                          : `/investigations/${item.id}/progress`
                      }
                    >
                      <Button size="sm" variant="secondary">
                        {item.status === "completed" ? "Report" : "Progress"}
                      </Button>
                    </Link>

                    {item.status === "completed" && (
                      <Button size="sm" variant="outline" onClick={() => handlePdf(item.id)}>
                        <FileDown className="h-3.5 w-3.5" /> PDF
                      </Button>
                    )}

                    <Button
                      size="icon"
                      variant="ghost"
                      className="text-slate-400 hover:text-rose-400"
                      onClick={() => handleDelete(item.id)}
                      aria-label="Delete investigation"
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </DashboardLayout>
  );
}

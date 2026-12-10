import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { FileDown, FileText, Image as ImageIcon, Mic, Search, Trash2, Video } from "lucide-react";
import { DashboardLayout } from "@/components/layout/DashboardLayout";
import { VerdictBadge } from "@/components/VerdictBadge";
import { Badge, Button, Card, CardContent, Input, Skeleton } from "@/components/ui/primitives";
import { useToast } from "@/context/ToastContext";
import { api } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import type { ContentType, InvestigationSummary } from "@/types";

export function InvestigationHistoryPage() {
  const { toast } = useToast();
  const [items, setItems] = useState<InvestigationSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState<"" | ContentType>("");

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
    if (!window.confirm("Delete this verification case and its uploaded file permanently?")) return;
    try {
      await api.deleteInvestigation(id);
      setItems((prev) => prev.filter((item) => item.id !== id));
      toast({ type: "success", title: "Deleted", description: "Case removed." });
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
      title="Case History"
      subtitle="Search, filter across Image, Video, Audio, and Text cases, and download PDF reports"
    >
      <Card className="mb-6">
        <CardContent className="p-4 flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="h-4 w-4 text-violet-400 absolute left-3.5 top-3" />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && load(search, typeFilter)}
              placeholder="Search cases by title..."
              className="pl-10"
            />
          </div>
          <Button variant="secondary" onClick={() => load(search, typeFilter)}>
            Search
          </Button>
          <div className="flex flex-wrap items-center gap-1 rounded-xl border border-violet-200 bg-violet-50/50 p-1">
            {(
              [
                { value: "", label: "All" },
                { value: "image", label: "Images" },
                { value: "video", label: "Videos" },
                { value: "audio", label: "Audio" },
                { value: "text", label: "Text" },
              ] as const
            ).map((opt) => (
              <button
                key={opt.label}
                onClick={() => setTypeFilter(opt.value)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors ${
                  typeFilter === opt.value
                    ? "bg-white text-violet-800 border border-violet-200 shadow-sm"
                    : "text-slate-600 hover:text-violet-800"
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
              <p className="text-sm font-semibold text-[#1E1B4B]">No matching cases found</p>
              <p className="text-xs text-slate-500 mt-1">
                Try clearing filters or verifying a new Image, Video, Audio, or Text item.
              </p>
            </div>
          ) : (
            <div className="divide-y divide-violet-100">
              {items.map((item) => {
                const Icon =
                  item.content_type === "image"
                    ? ImageIcon
                    : item.content_type === "video"
                      ? Video
                      : item.content_type === "audio"
                        ? Mic
                        : FileText;
                return (
                  <div
                    key={item.id}
                    className="p-4 flex flex-wrap items-center justify-between gap-4 hover:bg-violet-50/40 transition-colors"
                  >
                    <div className="flex items-center gap-3.5 min-w-0">
                      <div className="rounded-xl bg-violet-50 p-2.5 text-violet-700 border border-violet-100">
                        <Icon className="h-5 w-5" />
                      </div>
                      <div className="min-w-0">
                        <p className="text-sm font-bold text-[#1E1B4B] truncate max-w-lg">{item.title}</p>
                        <div className="flex flex-wrap items-center gap-2 mt-1 text-xs text-slate-500">
                          <span className="uppercase font-semibold text-teal-700">{item.content_type}</span>
                          <span>•</span>
                          <span>{formatDate(item.created_at)}</span>
                          <span>•</span>
                          <span className="font-mono">#{item.id.slice(0, 8)}</span>
                        </div>
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-2.5">
                      {item.verdict_category ? (
                        <VerdictBadge verdict={item.verdict_category} plain />
                      ) : (
                        <Badge variant="purple">{item.status}</Badge>
                      )}

                      <Link
                        to={
                          item.status === "completed"
                            ? `/investigations/${item.id}/results`
                            : `/investigations/${item.id}/progress`
                        }
                      >
                        <Button size="sm" variant="secondary">
                          {item.status === "completed" ? "Results" : "Progress"}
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
                        className="text-slate-400 hover:text-rose-600"
                        onClick={() => handleDelete(item.id)}
                        aria-label="Delete case"
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </CardContent>
      </Card>
    </DashboardLayout>
  );
}

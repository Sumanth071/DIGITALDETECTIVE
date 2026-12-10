import { useState } from "react";
import { Loader2, Save, User as UserIcon } from "lucide-react";
import { DashboardLayout } from "@/components/layout/DashboardLayout";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Input } from "@/components/ui/primitives";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";
import { api } from "@/lib/api";
import { formatDate } from "@/lib/utils";

export function ProfilePage() {
  const { user, setUser } = useAuth();
  const { toast } = useToast();
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [organization, setOrganization] = useState(user?.organization || "");
  const [saving, setSaving] = useState(false);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const updated = await api.updateMe({
        full_name: fullName.trim(),
        organization: organization.trim(),
      });
      setUser(updated);
      toast({ type: "success", title: "Profile Updated", description: "Your account details were saved." });
    } catch (err: any) {
      toast({ type: "error", title: "Update Failed", description: err.message });
    } finally {
      setSaving(false);
    }
  };

  return (
    <DashboardLayout title="User Profile" subtitle="Manage your GeoTraceAI investigator account">
      <div className="max-w-2xl space-y-6">
        <Card>
          <CardHeader>
            <div className="flex items-center gap-4">
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-violet-600 to-teal-500 text-white shadow-sm">
                <UserIcon className="h-7 w-7" />
              </div>
              <div>
                <CardTitle className="text-lg">{user?.full_name}</CardTitle>
                <p className="text-xs text-slate-500">{user?.email}</p>
                <div className="mt-1.5 flex items-center gap-2">
                  <Badge variant="purple" className="capitalize">{user?.role}</Badge>
                  {user?.created_at && (
                    <span className="text-[11px] text-slate-500 font-mono">
                      Joined {formatDate(user.created_at)}
                    </span>
                  )}
                </div>
              </div>
            </div>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSave} className="space-y-4 pt-2">
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-700">Full Name</label>
                <Input required value={fullName} onChange={(e) => setFullName(e.target.value)} />
              </div>
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-700">Organization / University / Lab</label>
                <Input
                  value={organization}
                  onChange={(e) => setOrganization(e.target.value)}
                  placeholder="Optional affiliation"
                />
              </div>
              <Button type="submit" disabled={saving}>
                {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
                Save Changes
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </DashboardLayout>
  );
}

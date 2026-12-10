import { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import {
  FileText,
  History,
  Image as ImageIcon,
  LayoutDashboard,
  LogOut,
  Menu,
  Mic,
  Settings,
  User as UserIcon,
  Video,
  X,
} from "lucide-react";
import { BrandLogo } from "@/components/BrandLogo";
import { useAuth } from "@/context/AuthContext";
import { PROJECT_FULL_TITLE } from "@/lib/constants";

const NAV_GROUPS = [
  {
    label: "Overview",
    items: [{ to: "/dashboard", label: "Dashboard", icon: LayoutDashboard }],
  },
  {
    label: "Verify Content",
    items: [
      { to: "/investigate/image", label: "Image Verification", icon: ImageIcon },
      { to: "/investigate/video", label: "Video Verification", icon: Video },
      { to: "/investigate/audio", label: "Audio Verification", icon: Mic },
      { to: "/investigate/text", label: "Text & Claims", icon: FileText },
    ],
  },
  {
    label: "Workspace",
    items: [
      { to: "/history", label: "Case History", icon: History },
      { to: "/settings", label: "System & Modules", icon: Settings },
      { to: "/profile", label: "Profile", icon: UserIcon },
    ],
  },
];

export function DashboardLayout({
  title,
  subtitle,
  actions,
  children,
}: {
  title: string;
  subtitle?: string;
  actions?: React.ReactNode;
  children: React.ReactNode;
}) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate("/");
  };

  const SidebarContent = (
    <div className="flex h-full flex-col justify-between p-4 bg-white/95">
      <div>
        <div className="px-2 pb-4 pt-1 flex items-center justify-between border-b border-violet-100">
          <BrandLogo to="/dashboard" />
          <button
            onClick={() => setMobileOpen(false)}
            className="lg:hidden text-slate-400 hover:text-violet-800"
            aria-label="Close sidebar"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="mt-4 space-y-5">
          {NAV_GROUPS.map((group) => (
            <div key={group.label}>
              <p className="px-3 mb-1.5 text-[10px] font-bold uppercase tracking-[0.14em] text-violet-500">
                {group.label}
              </p>
              <nav className="space-y-1">
                {group.items.map((item) => {
                  const Icon = item.icon;
                  return (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      onClick={() => setMobileOpen(false)}
                      className={({ isActive }) =>
                        `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-all ${
                          isActive
                            ? "bg-gradient-to-r from-violet-100/90 to-teal-50 text-violet-900 border border-violet-200/80 shadow-sm font-semibold"
                            : "text-slate-600 hover:bg-violet-50/70 hover:text-violet-900 border border-transparent"
                        }`
                      }
                    >
                      <Icon className="h-4 w-4 shrink-0 text-violet-600" />
                      {item.label}
                    </NavLink>
                  );
                })}
              </nav>
            </div>
          ))}
        </div>
      </div>

      <div className="space-y-2.5 border-t border-violet-100 pt-4">
        <Link
          to="/profile"
          className="flex items-center gap-3 rounded-xl bg-violet-50/70 border border-violet-100 p-2.5 hover:border-violet-300 transition-colors"
        >
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-violet-600 to-teal-500 text-white font-bold text-xs shadow-sm">
            {user?.full_name?.slice(0, 2).toUpperCase() || "GT"}
          </div>
          <div className="min-w-0 flex-1">
            <p className="truncate text-xs font-semibold text-[#1E1B4B]">{user?.full_name}</p>
            <p className="truncate text-[11px] text-slate-500">{user?.email}</p>
          </div>
        </Link>
        <button
          onClick={handleLogout}
          className="flex w-full items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-600 hover:bg-rose-50 hover:text-rose-700 hover:border-rose-200 transition-colors"
        >
          <LogOut className="h-3.5 w-3.5" />
          Sign Out
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 border-r border-violet-100 bg-white/90 backdrop-blur-xl sticky top-0 h-screen overflow-y-auto">
        {SidebarContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-violet-950/30 backdrop-blur-sm" onClick={() => setMobileOpen(false)} />
          <aside className="relative z-10 w-72 bg-white border-r border-violet-100 h-full overflow-y-auto shadow-2xl">
            {SidebarContent}
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 min-w-0 flex flex-col">
        {/* Project Banner Strip */}
        <div className="bg-gradient-to-r from-violet-700 via-purple-700 to-teal-700 text-white px-4 sm:px-8 py-1.5 text-[11px] font-medium tracking-wide flex items-center justify-between gap-4">
          <span className="truncate">{PROJECT_FULL_TITLE}</span>
          <span className="hidden md:inline shrink-0 text-teal-100 font-mono text-[10px] uppercase">
            Multimodal OSINT Suite
          </span>
        </div>

        <header className="sticky top-0 z-30 border-b border-violet-100/90 bg-white/85 backdrop-blur-xl px-4 sm:px-8 py-4">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <button
                onClick={() => setMobileOpen(true)}
                className="lg:hidden rounded-xl border border-violet-200 bg-white p-2 text-violet-800 hover:bg-violet-50"
                aria-label="Open navigation"
              >
                <Menu className="h-5 w-5" />
              </button>
              <div>
                <h1 className="text-lg sm:text-xl font-display font-bold text-[#1E1B4B] tracking-tight">
                  {title}
                </h1>
                {subtitle && <p className="text-xs sm:text-sm text-slate-600">{subtitle}</p>}
              </div>
            </div>
            {actions && <div className="flex flex-wrap items-center gap-2.5">{actions}</div>}
          </div>
        </header>

        <main className="flex-1 px-4 sm:px-8 py-6 max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}

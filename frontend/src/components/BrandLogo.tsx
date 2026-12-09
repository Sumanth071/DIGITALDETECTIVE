import { Link } from "react-router-dom";

export function BrandLogo({ size = "md", to = "/" }: { size?: "sm" | "md" | "lg"; to?: string }) {
  const iconDim = size === "sm" ? "h-8 w-8" : size === "lg" ? "h-11 w-11" : "h-9 w-9";
  const textSize = size === "sm" ? "text-base" : size === "lg" ? "text-2xl" : "text-lg";

  return (
    <Link to={to} className="inline-flex items-center gap-2.5 group">
      <div
        className={`${iconDim} relative flex items-center justify-center rounded-xl bg-gradient-to-br from-blue-600/25 via-cyan-500/20 to-navy-800 border border-cyan-400/40 shadow-lg shadow-cyan-500/10 group-hover:border-cyan-300/70 transition-colors`}
      >
        <svg viewBox="0 0 36 36" fill="none" className="w-6 h-6">
          <path
            d="M18 3L6 8.2V16.8C6 24.4 11.1 31.3 18 33C24.9 31.3 30 24.4 30 16.8V8.2L18 3Z"
            stroke="#38BDF8"
            strokeWidth="2"
            fill="rgba(6, 182, 212, 0.1)"
          />
          <circle cx="16.5" cy="16.5" r="5" stroke="#60A5FA" strokeWidth="2" />
          <path d="M20.5 20.5L24.5 24.5" stroke="#22D3EE" strokeWidth="2.2" strokeLinecap="round" />
          <circle cx="16.5" cy="16.5" r="1.6" fill="#22D3EE" />
        </svg>
      </div>
      <div className="flex flex-col leading-none">
        <span className={`${textSize} font-bold tracking-tight text-white`}>
          Digital <span className="text-cyan-400">Detective</span>
        </span>
        <span className="text-[10px] font-mono uppercase tracking-[0.18em] text-slate-400">
          OSINT Verification
        </span>
      </div>
    </Link>
  );
}

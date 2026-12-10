import { Link } from "react-router-dom";

export function BrandLogo({
  size = "md",
  to = "/",
  showTagline = true,
}: {
  size?: "sm" | "md" | "lg";
  to?: string;
  showTagline?: boolean;
}) {
  const iconDim = size === "sm" ? "h-8 w-8" : size === "lg" ? "h-12 w-12" : "h-9 w-9";
  const textSize = size === "sm" ? "text-base" : size === "lg" ? "text-2xl" : "text-lg";

  return (
    <Link to={to} className="inline-flex items-center gap-2.5 group">
      <div
        className={`${iconDim} relative flex items-center justify-center rounded-xl bg-gradient-to-br from-violet-600 via-purple-600 to-teal-500 shadow-md shadow-violet-500/20 group-hover:shadow-lg group-hover:shadow-violet-500/25 transition-all`}
      >
        <svg viewBox="0 0 36 36" fill="none" className="w-6 h-6">
          <circle cx="18" cy="18" r="11" stroke="rgba(255,255,255,0.88)" strokeWidth="2" />
          <path
            d="M18 7C14.5 11 14.5 25 18 29M18 7C21.5 11 21.5 25 18 29M7.5 18H28.5"
            stroke="rgba(255,255,255,0.65)"
            strokeWidth="1.5"
          />
          <circle cx="24" cy="13" r="3.2" fill="#5EEAD4" stroke="#FFFFFF" strokeWidth="1.4" />
        </svg>
      </div>
      <div className="flex flex-col leading-tight">
        <span className={`${textSize} font-display font-bold tracking-tight text-[#1E1B4B]`}>
          GeoTrace<span className="text-teal-600">AI</span>
        </span>
        {showTagline && (
          <span className="text-[10px] font-medium uppercase tracking-[0.14em] text-violet-600/80">
            OSINT &amp; Deepfake Lab
          </span>
        )}
      </div>
    </Link>
  );
}

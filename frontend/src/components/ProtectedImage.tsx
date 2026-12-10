import { useEffect, useState } from "react";
import { Image as ImageIcon } from "lucide-react";
import { api } from "@/lib/api";

export function ProtectedImage({
  mediaId,
  alt,
  className = "",
}: {
  mediaId: string;
  alt: string;
  className?: string;
}) {
  const [blobUrl, setBlobUrl] = useState<string | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    let active = true;
    let createdUrl: string | null = null;
    api
      .fetchProtectedMediaUrl(mediaId)
      .then((url) => {
        if (!active) {
          URL.revokeObjectURL(url);
          return;
        }
        createdUrl = url;
        setBlobUrl(url);
      })
      .catch(() => {
        if (active) setError(true);
      });

    return () => {
      active = false;
      if (createdUrl) URL.revokeObjectURL(createdUrl);
    };
  }, [mediaId]);

  if (error || !blobUrl) {
    return (
      <div
        className={`flex items-center justify-center rounded-xl border border-violet-200 bg-violet-50/60 text-violet-500 min-h-[180px] ${className}`}
      >
        <div className="flex flex-col items-center gap-2 p-4">
          <ImageIcon className="h-7 w-7" />
          <span className="text-xs font-medium">{error ? "Preview unavailable" : "Loading secure preview..."}</span>
        </div>
      </div>
    );
  }

  return <img src={blobUrl} alt={alt} className={`rounded-xl object-contain bg-violet-50/40 border border-violet-100 ${className}`} />;
}

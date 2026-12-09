import { MapPin, Compass } from "lucide-react";
import type { GeolocationResult } from "@/types";

export function GeoMapPreview({ geo }: { geo: GeolocationResult }) {
  const hasCoords =
    geo.coordinates_supported && typeof geo.latitude === "number" && typeof geo.longitude === "number";

  if (!hasCoords) {
    return (
      <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-700/80 bg-navy-950/60 p-6 text-center min-h-[200px]">
        <Compass className="h-8 w-8 text-slate-500 mb-2" />
        <p className="text-sm font-medium text-slate-300">Map Pin Withheld (Insufficient Coordinates)</p>
        <p className="text-xs text-slate-400 max-w-md mt-1">
          Digital Detective never plots unverified map coordinates without sufficient EXIF GPS or uniquely identifiable landmarks.
        </p>
      </div>
    );
  }

  const lat = geo.latitude!;
  const lon = geo.longitude!;
  const delta = 0.04;
  const bbox = `${lon - delta}%2C${lat - delta}%2C${lon + delta}%2C${lat + delta}`;
  const osmUrl = `https://www.openstreetmap.org/export/embed.html?bbox=${bbox}&layer=mapnik&marker=${lat}%2C${lon}`;
  const externalLink = `https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=14/${lat}/${lon}`;

  return (
    <div className="space-y-2">
      <div className="overflow-hidden rounded-xl border border-cyan-500/30 bg-navy-950 h-[250px] relative">
        <iframe
          title="Geolocation Map Preview"
          src={osmUrl}
          className="w-full h-full border-0 opacity-90"
          loading="lazy"
        />
      </div>
      <div className="flex items-center justify-between text-xs text-slate-400">
        <span className="inline-flex items-center gap-1.5 font-mono text-cyan-300">
          <MapPin className="h-3.5 w-3.5" />
          {lat.toFixed(5)}, {lon.toFixed(5)}
        </span>
        <a
          href={externalLink}
          target="_blank"
          rel="noreferrer"
          className="text-cyan-400 hover:underline"
        >
          Open in OpenStreetMap ↗
        </a>
      </div>
    </div>
  );
}

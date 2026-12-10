import { MapPin, Compass } from "lucide-react";
import type { GeolocationResult } from "@/types";

export function GeoMapPreview({ geo }: { geo: GeolocationResult }) {
  const hasCoords =
    geo.coordinates_supported && typeof geo.latitude === "number" && typeof geo.longitude === "number";

  if (!hasCoords) {
    return (
      <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-violet-200 bg-violet-50/50 p-6 text-center min-h-[190px]">
        <div className="rounded-full bg-white p-3 border border-violet-200 text-violet-500 mb-2.5 shadow-sm">
          <Compass className="h-6 w-6" />
        </div>
        <p className="text-sm font-semibold text-[#1E1B4B]">Location Pin Not Shown (No Verified GPS)</p>
        <p className="text-xs text-slate-600 max-w-md mt-1 leading-relaxed">
          We only place a pin on the map when real GPS coordinates or unmistakable landmarks are found—GeoTraceAI never guesses a location.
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
      <div className="overflow-hidden rounded-2xl border border-teal-200 bg-teal-50/30 h-[240px] relative shadow-sm">
        <iframe
          title="Geolocation Map Preview"
          src={osmUrl}
          className="w-full h-full border-0"
          loading="lazy"
        />
      </div>
      <div className="flex items-center justify-between text-xs text-slate-600">
        <span className="inline-flex items-center gap-1.5 font-mono font-medium text-teal-700">
          <MapPin className="h-3.5 w-3.5" />
          {lat.toFixed(5)}, {lon.toFixed(5)}
        </span>
        <a
          href={externalLink}
          target="_blank"
          rel="noreferrer"
          className="font-semibold text-violet-700 hover:text-violet-900 hover:underline"
        >
          Open Interactive Map ↗
        </a>
      </div>
    </div>
  );
}

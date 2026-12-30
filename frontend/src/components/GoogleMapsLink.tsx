import { formatLatLon, googleMapsUrl } from "../lib/gmaps";

/**
 * WGS84 "lat, lon" shown as text and linked to Google Maps in a new tab.
 * Outbound link only; no Google imagery or analysis (CLAUDE.md rule 2).
 */
export function GoogleMapsLink({ lat, lon, className }: { lat: number; lon: number; className?: string }) {
  const url = googleMapsUrl(lat, lon);
  const text = formatLatLon(lat, lon);
  if (!url) return <span className={className}>{text}</span>;
  return (
    <a
      href={url}
      target="_blank"
      rel="noopener noreferrer"
      aria-label={`Open in Google Maps: ${text} (opens in a new tab)`}
      title="Open in Google Maps"
      className={className ?? "font-mono text-cyan-300 underline hover:text-cyan-200"}
    >
      {text}
      <span aria-hidden="true"> ↗</span>
    </a>
  );
}

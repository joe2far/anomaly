// Outbound "Open in Google Maps" link for a candidate's WGS84 position.
//
// This is only a link the user can click to view the place in their own
// browser. It is NOT Google imagery in the app and NOT used for analysis
// (CLAUDE.md rule 2 still applies). Keep this module free of imports so
// `scripts/gmaps.test.mjs` can transpile and run it directly under Node.

/** Format a WGS84 coordinate pair as "lat, lon" to 6 decimal places. */
export function formatLatLon(lat: number, lon: number): string {
  return `${lat.toFixed(6)}, ${lon.toFixed(6)}`;
}

/**
 * Google Maps search URL for a WGS84 point (6 decimal places), or null if the
 * coordinates are not valid numbers.
 */
export function googleMapsUrl(lat: number, lon: number): string | null {
  if (!Number.isFinite(lat) || !Number.isFinite(lon)) return null;
  if (Math.abs(lat) > 90 || Math.abs(lon) > 180) return null;
  return `https://www.google.com/maps/search/?api=1&query=${lat.toFixed(6)},${lon.toFixed(6)}`;
}

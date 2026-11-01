import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "../lib/api";
import type { Run } from "../types";

interface Props {
  aoiGeoJSON: any | null;
  drawMode: boolean;
  onStartDrawing: () => void;
  onSetAOI: (geo: any | null) => void;
  onClear: () => void;
  onCreated: (run: Run) => void;
}

export function AOIPanel({
  aoiGeoJSON,
  drawMode,
  onStartDrawing,
  onSetAOI,
  onClear,
  onCreated,
}: Props) {
  const [label, setLabel] = useState("Rathcroghan trial");
  const [notes, setNotes] = useState("");
  const [allowUrban, setAllowUrban] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [coordText, setCoordText] = useState("");
  const [coordError, setCoordError] = useState<string | null>(null);
  const [coordsOpen, setCoordsOpen] = useState(false);

  const create = useMutation({
    mutationFn: api.createRun,
    onSuccess: (run) => onCreated(run),
    onError: (e: Error) => setError(e.message),
  });

  const area = aoiGeoJSON ? approxAreaKm2(aoiGeoJSON) : 0;

  return (
    <div className="p-4 space-y-4">
      <div>
        <h2 className="text-sm font-semibold text-slate-200 mb-2">Area of Interest</h2>

        {!aoiGeoJSON ? (
          <div className="space-y-2">
            <button
              type="button"
              onClick={onStartDrawing}
              disabled={drawMode}
              className={`w-full px-3 py-2 rounded text-sm font-medium border transition ${
                drawMode
                  ? "bg-amber-500/30 text-amber-200 border-amber-500"
                  : "bg-slate-800 hover:bg-slate-700 text-slate-100 border-slate-700"
              }`}
            >
              {drawMode ? "Drawing… drag on the map" : "✏ Draw AOI on map"}
            </button>
            <p className="text-[11px] text-slate-500 leading-relaxed">
              Click the button, then drag a rectangle on the map. Release to confirm,
              Esc to cancel. Shift-drag still box-zooms.
            </p>
          </div>
        ) : (
          <div className="text-xs text-slate-300 space-y-1">
            <div>
              ~<strong>{area.toFixed(2)} km²</strong>{" "}
              <span className="text-slate-500">(server enforces ≤ 25 km²)</span>
            </div>
            <div className="flex gap-3">
              <button onClick={onStartDrawing} className="text-cyan-400 hover:underline">
                redraw
              </button>
              <button onClick={onClear} className="text-slate-400 hover:underline">
                clear
              </button>
            </div>
          </div>
        )}

        {/* Coordinate input — alternative to drawing */}
        <div className="mt-3 border-t border-slate-800 pt-3">
          <button
            type="button"
            onClick={() => setCoordsOpen((v) => !v)}
            className="text-xs text-slate-400 hover:text-slate-200 flex items-center gap-1"
          >
            <span>{coordsOpen ? "▾" : "▸"}</span>
            <span>Or enter coordinates</span>
          </button>
          {coordsOpen && (
            <div className="mt-2 space-y-2">
              <textarea
                value={coordText}
                onChange={(e) => {
                  setCoordText(e.target.value);
                  setCoordError(null);
                }}
                rows={3}
                className="w-full bg-slate-800 border border-slate-700 rounded px-2 py-1 text-xs font-mono"
                placeholder="-8.3339, 53.7871, -8.3187, 53.7961"
              />
              <div className="text-[11px] text-slate-500 leading-relaxed">
                Accepts:
                <ul className="list-disc list-inside mt-1 space-y-0.5">
                  <li>
                    Bounding box (WGS84):{" "}
                    <code className="text-slate-300">minLng, minLat, maxLng, maxLat</code>
                  </li>
                  <li>
                    Centre + size:{" "}
                    <code className="text-slate-300">53.774, -8.290 @1km</code>
                  </li>
                  <li>
                    A GeoJSON polygon pasted as text
                  </li>
                </ul>
              </div>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => {
                    const parsed = parseCoordInput(coordText);
                    if (typeof parsed === "string") {
                      setCoordError(parsed);
                    } else {
                      setCoordError(null);
                      onSetAOI(parsed);
                    }
                  }}
                  className="px-3 py-1.5 rounded bg-slate-700 hover:bg-slate-600 text-xs"
                >
                  Apply
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setCoordText("-8.3339, 53.7871, -8.3187, 53.7961");
                    setCoordError(null);
                  }}
                  className="px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-xs text-slate-400"
                  title="M3 trial AOI: Rathcroghan (Glenballythomas), ITM 578000,782000 to 579000,783000, real GSI LiDAR coverage"
                >
                  Use Rathcroghan example
                </button>
              </div>
              {coordError && (
                <div className="text-[11px] text-red-400 whitespace-pre-wrap">{coordError}</div>
              )}
            </div>
          )}
        </div>
      </div>

      <div className="space-y-2">
        <label className="block text-xs font-medium text-slate-300">Label</label>
        <input
          value={label}
          onChange={(e) => setLabel(e.target.value)}
          className="w-full bg-slate-800 border border-slate-700 rounded px-2 py-1 text-sm"
        />

        <label className="block text-xs font-medium text-slate-300">Notes</label>
        <textarea
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          rows={3}
          className="w-full bg-slate-800 border border-slate-700 rounded px-2 py-1 text-sm"
          placeholder="Optional. Used by refusal checks; do not request out-of-scope content."
        />

        <label className="flex items-center gap-2 text-xs text-slate-300">
          <input
            type="checkbox"
            checked={allowUrban}
            onChange={(e) => setAllowUrban(e.target.checked)}
          />
          Include urban tiles (off by default)
        </label>
      </div>

      <button
        disabled={!aoiGeoJSON || !label || create.isPending || area > 25}
        onClick={() => {
          setError(null);
          create.mutate({ label, notes, aoi_geojson: aoiGeoJSON, allow_urban: allowUrban });
        }}
        className="w-full px-3 py-2 rounded bg-cyan-600 hover:bg-cyan-500 disabled:bg-slate-700 disabled:text-slate-500 text-sm font-medium"
      >
        {create.isPending ? "Scheduling…" : "Start run"}
      </button>
      {error && <div className="text-xs text-red-400 whitespace-pre-wrap">{error}</div>}

      <div className="text-[11px] text-slate-500 leading-relaxed">
        Starting a run writes one task file per surviving tile-stack to{" "}
        <code className="bg-slate-800 px-1 rounded">data/runs/&lt;id&gt;/pending/</code>. Open
        Claude Code in this repo and run <code className="bg-slate-800 px-1 rounded">/analyse</code>{" "}
        to process them.
      </div>
    </div>
  );
}

function approxAreaKm2(geo: any): number {
  // Very crude planar approximation for sub-50km bboxes at Irish latitudes.
  // The backend computes the real ITM area; this is for UX guidance only.
  const coords: [number, number][] = geo.coordinates[0];
  const lngs = coords.map((c) => c[0]);
  const lats = coords.map((c) => c[1]);
  const widthKm = (Math.max(...lngs) - Math.min(...lngs)) * 70;  // ~70km per degree longitude at 53°N
  const heightKm = (Math.max(...lats) - Math.min(...lats)) * 111;
  return widthKm * heightKm;
}

/**
 * Parse a free-text coordinate input into a GeoJSON Polygon (or an error string).
 *
 * Formats supported (best-effort sniffed in order):
 *   1. GeoJSON paste — any JSON starting with `{` that has a Polygon geometry
 *   2. Centre + size — `lat, lng @1km`  (size also accepts m, mi)
 *   3. Bounding box — four numbers, comma or space separated, lng/lat order
 *   4. Single lat/lng pair — defaults to a 500m square around the point
 *
 * Numbers can use commas or spaces. Cardinal letters (N/S/E/W) are tolerated.
 */
function parseCoordInput(raw: string): any | string {
  const text = raw.trim();
  if (!text) return "Enter some coordinates first.";

  // --- 1. GeoJSON ---
  if (text.startsWith("{")) {
    try {
      const obj = JSON.parse(text);
      const geom =
        obj.type === "Feature" ? obj.geometry :
        obj.type === "FeatureCollection" ? obj.features?.[0]?.geometry :
        obj;
      if (geom?.type === "Polygon" && Array.isArray(geom.coordinates)) {
        return geom;
      }
      return "GeoJSON parsed but no Polygon geometry found.";
    } catch (e) {
      return `Couldn't parse JSON: ${(e as Error).message}`;
    }
  }

  // Strip cardinal letters but remember sign.
  // e.g. "53.77 N, 8.29 W" → "53.77, -8.29".
  const normalised = text
    .replace(/([-+]?\d+(?:\.\d+)?)\s*([NSEW])/gi, (_m, num, dir) => {
      const n = parseFloat(num);
      const d = String(dir).toUpperCase();
      return d === "S" || d === "W" ? `-${Math.abs(n)}` : `${Math.abs(n)}`;
    });

  // --- 2. Centre + size: "lat, lng @1km" ---
  const atMatch = normalised.match(/^(.+?)@\s*([0-9.]+)\s*(km|m|mi)?\s*$/i);
  if (atMatch) {
    const [, latLngPart, sizeStr, unitRaw] = atMatch;
    const nums = numbersIn(latLngPart);
    if (nums.length !== 2) {
      return "Centre form expects 'lat, lng @<size>' — got " + nums.length + " numbers before @.";
    }
    const [latOrLng, lngOrLat] = nums;
    const { lat, lng } = guessLatLng(latOrLng, lngOrLat);
    const sizeNum = parseFloat(sizeStr);
    const unit = (unitRaw || "km").toLowerCase();
    const sideMetres =
      unit === "m" ? sizeNum :
      unit === "mi" ? sizeNum * 1609.34 :
      sizeNum * 1000;
    return polygonAroundPoint(lat, lng, sideMetres);
  }

  // --- 3. Four numbers: bbox ---
  const nums = numbersIn(normalised);
  if (nums.length === 4) {
    let [a, b, c, d] = nums;
    // Sniff order: if the first looks like a latitude (|x|<=60) and the second
    // looks like a longitude (|x|<=180), the user probably typed lat/lng order
    // — swap to (lng, lat) order.
    const looksLatLng = Math.abs(a) <= 60 && Math.abs(b) <= 15;
    if (looksLatLng) {
      [a, b, c, d] = [b, a, d, c]; // (lat,lng,lat,lng) -> (lng,lat,lng,lat)
    }
    const minLng = Math.min(a, c);
    const maxLng = Math.max(a, c);
    const minLat = Math.min(b, d);
    const maxLat = Math.max(b, d);
    return polygonFromBounds(minLng, minLat, maxLng, maxLat);
  }

  // --- 4. Single point ---
  if (nums.length === 2) {
    const { lat, lng } = guessLatLng(nums[0], nums[1]);
    return polygonAroundPoint(lat, lng, 500);
  }

  return "Couldn't parse. Expected a bounding box, a 'lat, lng @1km' centre, or a GeoJSON polygon.";
}

function numbersIn(s: string): number[] {
  return Array.from(s.matchAll(/-?\d+(?:\.\d+)?/g)).map((m) => parseFloat(m[0]));
}

function guessLatLng(a: number, b: number): { lat: number; lng: number } {
  // Ireland is roughly lat 51–55, lng -10.5 to -5.4. If `a` looks like a
  // latitude and `b` like a longitude (or one is outside ±60 and the other
  // isn't), trust that. Otherwise assume the user wrote lng, lat.
  const aLooksLat = Math.abs(a) <= 60 && Math.abs(b) <= 15;
  const bLooksLat = Math.abs(b) <= 60 && Math.abs(a) <= 15;
  if (aLooksLat && !bLooksLat) return { lat: a, lng: b };
  if (bLooksLat && !aLooksLat) return { lat: b, lng: a };
  // Ambiguous (both in 0–15 range or both >15). Default to "first is lat" for
  // typed input — most people write lat,lng. GeoJSON is the lng,lat path above.
  return { lat: a, lng: b };
}

function polygonFromBounds(minLng: number, minLat: number, maxLng: number, maxLat: number): any {
  return {
    type: "Polygon",
    coordinates: [[
      [minLng, minLat],
      [maxLng, minLat],
      [maxLng, maxLat],
      [minLng, maxLat],
      [minLng, minLat],
    ]],
  };
}

function polygonAroundPoint(lat: number, lng: number, sideMetres: number): any {
  // Half-side in degrees. 111_111 m/° latitude; longitude depends on cos(lat).
  const halfLat = (sideMetres / 2) / 111_111;
  const halfLng = (sideMetres / 2) / (111_111 * Math.cos((lat * Math.PI) / 180));
  return polygonFromBounds(lng - halfLng, lat - halfLat, lng + halfLng, lat + halfLat);
}

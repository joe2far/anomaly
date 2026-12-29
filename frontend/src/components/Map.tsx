import { useQuery } from "@tanstack/react-query";
import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { useEffect, useRef } from "react";
import { api } from "../lib/api";

interface Props {
  aoiGeoJSON: any | null;
  onAOIDrawn: (geo: any | null) => void;
  drawMode: boolean;
  onDrawModeChange: (on: boolean) => void;
  selectedRunId: string | null;
  selectedFindingId: string | null;
  onFindingClick: (id: string) => void;
}

// Centred on Ireland with a zoom that shows the whole island.
const INITIAL_CENTER: [number, number] = [-8.0, 53.5];
const INITIAL_ZOOM = 6.2;

// OSM raster as the base layer. Switch to OSi vector when we wire up a proper tile source.
const STYLE: maplibregl.StyleSpecification = {
  version: 8,
  sources: {
    osm: {
      type: "raster",
      tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
      tileSize: 256,
      attribution: "© OpenStreetMap contributors",
    },
  },
  layers: [{ id: "osm", type: "raster", source: "osm" }],
};

export function Map({
  aoiGeoJSON,
  onAOIDrawn,
  drawMode,
  onDrawModeChange,
  selectedRunId,
  selectedFindingId,
  onFindingClick,
}: Props) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);

  // Live state for the rubber-band rectangle while the user drags. Stored in
  // a ref so MapLibre event handlers don't need React state churn per move.
  const dragRef = useRef<{
    start: [number, number] | null;
    rafPending: boolean;
  }>({ start: null, rafPending: false });

  const findings = useQuery({
    queryKey: ["findings", selectedRunId],
    queryFn: () => (selectedRunId ? api.listFindings(selectedRunId) : Promise.resolve([])),
    enabled: !!selectedRunId,
    refetchInterval: 4000,
  });

  // Initial map setup.
  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const m = new maplibregl.Map({
      container: containerRef.current,
      style: STYLE,
      center: INITIAL_CENTER,
      zoom: INITIAL_ZOOM,
      attributionControl: { compact: true },
    });
    m.addControl(new maplibregl.NavigationControl(), "top-left");
    mapRef.current = m;

    m.on("load", () => {
      // Committed AOI layer.
      m.addSource("aoi", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
      m.addLayer({
        id: "aoi-fill",
        type: "fill",
        source: "aoi",
        paint: { "fill-color": "#22d3ee", "fill-opacity": 0.15 },
      });
      m.addLayer({
        id: "aoi-outline",
        type: "line",
        source: "aoi",
        paint: { "line-color": "#22d3ee", "line-width": 2 },
      });

      // Live rubber-band layer (only visible while dragging in draw mode).
      m.addSource("aoi-draft", {
        type: "geojson",
        data: { type: "FeatureCollection", features: [] },
      });
      m.addLayer({
        id: "aoi-draft-fill",
        type: "fill",
        source: "aoi-draft",
        paint: { "fill-color": "#facc15", "fill-opacity": 0.18 },
      });
      m.addLayer({
        id: "aoi-draft-outline",
        type: "line",
        source: "aoi-draft",
        paint: { "line-color": "#facc15", "line-width": 2, "line-dasharray": [2, 2] },
      });

      // Findings.
      m.addSource("findings", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
      m.addLayer({
        id: "findings-circle",
        type: "circle",
        source: "findings",
        paint: {
          "circle-radius": [
            "interpolate",
            ["linear"],
            ["zoom"],
            5, 3,
            14, 9,
          ],
          "circle-color": [
            "match",
            ["get", "category"],
            "ringfort", "#d97706",
            "fulacht_fiadh", "#0891b2",
            "earthwork", "#7c3aed",
            "barrow", "#be185d",
            "enclosure", "#facc15",
            "geometric_anomaly", "#22d3ee",
            "structure", "#a3a3a3",
            "dumping", "#65a30d",
            "geological", "#9a3412",
            "#dc2626",
          ],
          "circle-stroke-color": "#fff",
          "circle-stroke-width": [
            "case",
            ["==", ["get", "selected"], true],
            3,
            1,
          ],
          "circle-opacity": 0.9,
        },
      });

      m.on("click", "findings-circle", (e) => {
        const id = (e.features?.[0]?.properties as any)?.id;
        if (id) onFindingClick(id);
      });
      m.on("mouseenter", "findings-circle", () => {
        if (!dragRef.current.start) m.getCanvas().style.cursor = "pointer";
      });
      m.on("mouseleave", "findings-circle", () => {
        if (!dragRef.current.start) m.getCanvas().style.cursor = "";
      });
    });

    // Keep the canvas in step with layout changes (panel resize, viewport changes).
    const ro = new ResizeObserver(() => m.resize());
    ro.observe(containerRef.current);

    return () => {
      ro.disconnect();
      m.remove();
      mapRef.current = null;
    };
  }, []);

  // Allow Escape to bail out of draw mode.
  useEffect(() => {
    if (!drawMode) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onDrawModeChange(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [drawMode, onDrawModeChange]);

  // Draw-mode behaviour: disable pan, listen for mousedown/move/up to rubber-band a box.
  useEffect(() => {
    const m = mapRef.current;
    if (!m) return;
    const canvas = m.getCanvas();

    const setDraftRect = (a: [number, number], b: [number, number]) => {
      const src = m.getSource("aoi-draft") as maplibregl.GeoJSONSource | undefined;
      if (!src) return;
      const minx = Math.min(a[0], b[0]);
      const maxx = Math.max(a[0], b[0]);
      const miny = Math.min(a[1], b[1]);
      const maxy = Math.max(a[1], b[1]);
      src.setData({
        type: "FeatureCollection",
        features: [{
          type: "Feature",
          geometry: {
            type: "Polygon",
            coordinates: [[
              [minx, miny], [maxx, miny], [maxx, maxy], [minx, maxy], [minx, miny],
            ]],
          },
          properties: {},
        }],
      });
    };

    const clearDraft = () => {
      const src = m.getSource("aoi-draft") as maplibregl.GeoJSONSource | undefined;
      src?.setData({ type: "FeatureCollection", features: [] });
    };

    if (!drawMode) {
      // Restore normal interaction.
      m.dragPan.enable();
      m.doubleClickZoom.enable();
      canvas.style.cursor = "";
      clearDraft();
      return;
    }

    // Enter draw mode.
    m.dragPan.disable();
    m.doubleClickZoom.disable();
    canvas.style.cursor = "crosshair";

    const onMouseDown = (e: maplibregl.MapMouseEvent) => {
      // Only react to left button; ignore the box-zoom shift-drag.
      if (e.originalEvent.button !== 0 || e.originalEvent.shiftKey) return;
      e.preventDefault();
      dragRef.current.start = [e.lngLat.lng, e.lngLat.lat];
    };

    const onMouseMove = (e: maplibregl.MapMouseEvent) => {
      const start = dragRef.current.start;
      if (!start) return;
      // Coalesce moves on rAF — MapLibre fires many mousemoves a second.
      if (dragRef.current.rafPending) return;
      dragRef.current.rafPending = true;
      requestAnimationFrame(() => {
        dragRef.current.rafPending = false;
        if (!dragRef.current.start) return;
        setDraftRect(dragRef.current.start, [e.lngLat.lng, e.lngLat.lat]);
      });
    };

    const onMouseUp = (e: maplibregl.MapMouseEvent) => {
      const start = dragRef.current.start;
      dragRef.current.start = null;
      if (!start) return;
      const [sx, sy] = start;
      const lng = e.lngLat.lng;
      const lat = e.lngLat.lat;
      // Reject tiny accidental drags (< a few pixels worth).
      if (Math.abs(sx - lng) < 1e-4 && Math.abs(sy - lat) < 1e-4) {
        clearDraft();
        return;
      }
      const minx = Math.min(sx, lng);
      const maxx = Math.max(sx, lng);
      const miny = Math.min(sy, lat);
      const maxy = Math.max(sy, lat);
      onAOIDrawn({
        type: "Polygon",
        coordinates: [[
          [minx, miny], [maxx, miny], [maxx, maxy], [minx, maxy], [minx, miny],
        ]],
      });
      clearDraft();
      onDrawModeChange(false); // exit draw mode after committing
    };

    m.on("mousedown", onMouseDown);
    m.on("mousemove", onMouseMove);
    m.on("mouseup", onMouseUp);
    return () => {
      m.off("mousedown", onMouseDown);
      m.off("mousemove", onMouseMove);
      m.off("mouseup", onMouseUp);
    };
  }, [drawMode, onAOIDrawn, onDrawModeChange]);

  // Update AOI layer.
  useEffect(() => {
    const m = mapRef.current;
    if (!m) return;
    const src = m.getSource("aoi") as maplibregl.GeoJSONSource | undefined;
    if (!src) return;
    src.setData(
      aoiGeoJSON
        ? { type: "FeatureCollection", features: [{ type: "Feature", geometry: aoiGeoJSON, properties: {} }] }
        : { type: "FeatureCollection", features: [] }
    );
    if (aoiGeoJSON) {
      const coords: [number, number][] = aoiGeoJSON.coordinates[0];
      const lngs = coords.map((c) => c[0]);
      const lats = coords.map((c) => c[1]);
      m.fitBounds(
        [
          [Math.min(...lngs), Math.min(...lats)],
          [Math.max(...lngs), Math.max(...lats)],
        ],
        { padding: 80, duration: 400 }
      );
    }
  }, [aoiGeoJSON]);

  // Update findings layer.
  useEffect(() => {
    const m = mapRef.current;
    if (!m) return;
    const src = m.getSource("findings") as maplibregl.GeoJSONSource | undefined;
    if (!src) return;
    const features = (findings.data ?? []).map((f) => ({
      type: "Feature" as const,
      geometry: { type: "Point" as const, coordinates: [f.centroid_lng, f.centroid_lat] },
      properties: {
        id: f.id,
        category: f.category,
        score: f.score,
        confidence: f.confidence,
        selected: f.id === selectedFindingId,
      },
    }));
    src.setData({ type: "FeatureCollection", features });
  }, [findings.data, selectedFindingId]);

  return (
    <div className="relative h-full w-full">
      {/* MapLibre's `.maplibregl-map { position: relative }` would override `absolute`
          on the container itself, so position a wrapper and let the map fill it. */}
      <div className="absolute inset-0">
        <div ref={containerRef} className="h-full w-full" />
      </div>

      {/* Floating toolbar */}
      <div className="absolute top-3 left-14 flex gap-2 items-stretch">
        <button
          type="button"
          onClick={() => onDrawModeChange(!drawMode)}
          className={`px-3 py-2 rounded-md text-xs font-medium border transition ${
            drawMode
              ? "bg-amber-500 text-slate-900 border-amber-400 shadow-lg"
              : "bg-slate-900/90 text-slate-200 border-slate-700 hover:border-slate-500"
          }`}
        >
          {drawMode ? "✏ Drawing… (Esc to cancel)" : "✏ Draw AOI"}
        </button>
        {aoiGeoJSON && !drawMode && (
          <button
            type="button"
            onClick={() => onAOIDrawn(null)}
            className="px-3 py-2 rounded-md text-xs bg-slate-900/90 text-slate-300 border border-slate-700 hover:border-slate-500"
          >
            Clear AOI
          </button>
        )}
      </div>

      {/* Mode hint */}
      <div className="absolute bottom-12 left-3 bg-slate-900/90 text-[11px] px-3 py-2 rounded-md text-slate-300 border border-slate-700 max-w-sm">
        {drawMode ? (
          <>Click and drag on the map to draw an AOI rectangle. Release to confirm. Esc to cancel.</>
        ) : (
          <>Click <span className="text-amber-300">Draw AOI</span> then drag a rectangle. Shift-drag still box-zooms.</>
        )}
      </div>
    </div>
  );
}

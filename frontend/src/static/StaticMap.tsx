import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { useEffect, useRef, useState } from "react";
import { categoryColourExpression } from "./categories";
import { CONFIDENCE_OPACITY, candidateRadius } from "./candidateStyle";
import type { Candidate, ManifestBatch, QueueRow } from "./data";
import { cellBbox, itmBboxRing } from "./itm";

interface Props {
  candidates: Candidate[];
  categories: string[];
  batches: ManifestBatch[];
  queue: QueueRow[];
  showAnalysed: boolean;
  showQueue: boolean;
  selectedId: string | null;
  onSelect: (id: string | null) => void;
}

const INITIAL_CENTER: [number, number] = [-8.0, 53.5];
const INITIAL_ZOOM = 6.2;

// OpenStreetMap raster base layer, as in the local app (no Google/Bing/Esri).
const STYLE: maplibregl.StyleSpecification = {
  version: 8,
  sources: {
    osm: {
      type: "raster",
      tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
      tileSize: 256,
      maxzoom: 19,
      attribution:
        '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap</a> contributors',
    },
  },
  layers: [{ id: "osm", type: "raster", source: "osm" }],
};

const EMPTY: GeoJSON.FeatureCollection = { type: "FeatureCollection", features: [] };

function cellFeature(cellId: string, props: Record<string, unknown>): GeoJSON.Feature | null {
  const bb = cellBbox(cellId);
  if (!bb) return null;
  return {
    type: "Feature",
    geometry: { type: "Polygon", coordinates: [itmBboxRing(...bb)] },
    properties: { cell_id: cellId, ...props },
  };
}

export function StaticMap({
  candidates,
  categories,
  batches,
  queue,
  showAnalysed,
  showQueue,
  selectedId,
  onSelect,
}: Props) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const [loaded, setLoaded] = useState(false);
  const fittedRef = useRef(false);
  const onSelectRef = useRef(onSelect);
  onSelectRef.current = onSelect;

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const m = new maplibregl.Map({
      container: containerRef.current,
      style: STYLE,
      center: INITIAL_CENTER,
      zoom: INITIAL_ZOOM,
      // Required credits for every layer shown. Compact (an ⓘ toggle) on narrow screens,
      // expanded on wide ones; the About page repeats them in full.
      attributionControl: {
        customAttribution: [
          'LiDAR: <a href="https://www.gsi.ie/" target="_blank" rel="noreferrer">Geological Survey Ireland</a> (CC BY 4.0)',
          'OPW NASC LiDAR: © <a href="https://www.gov.ie/en/organisation/office-of-public-works/" target="_blank" rel="noreferrer">Office of Public Works</a> (CC BY 4.0)',
          'SMR: © <a href="https://www.archaeology.ie/" target="_blank" rel="noreferrer">National Monuments Service</a>, Government of Ireland (CC BY 4.0)',
          '<a href="https://maplibre.org/" target="_blank" rel="noreferrer">MapLibre</a>',
        ],
      },
    });
    m.addControl(new maplibregl.NavigationControl(), "top-left");
    m.addControl(new maplibregl.ScaleControl({ unit: "metric" }), "bottom-left");
    mapRef.current = m;

    m.on("load", () => {
      m.addSource("queue-cells", { type: "geojson", data: EMPTY });
      m.addLayer({
        id: "queue-cells-line",
        type: "line",
        source: "queue-cells",
        paint: { "line-color": "#f59e0b", "line-width": 1.5, "line-dasharray": [2, 2] },
      });
      m.addSource("analysed-cells", { type: "geojson", data: EMPTY });
      m.addLayer({
        id: "analysed-cells-fill",
        type: "fill",
        source: "analysed-cells",
        paint: { "fill-color": "#22c55e", "fill-opacity": 0.12 },
      });
      m.addLayer({
        id: "analysed-cells-line",
        type: "line",
        source: "analysed-cells",
        paint: { "line-color": "#16a34a", "line-width": 2 },
      });

      m.addSource("candidates", { type: "geojson", data: EMPTY });
      // Unrecorded ("new") candidates: solid dot with a dark outline.
      m.addLayer({
        id: "candidates-new",
        type: "circle",
        source: "candidates",
        filter: ["==", ["get", "smr_matched"], false],
        paint: {
          "circle-radius": candidateRadius([[6, 3], [13, 6], [17, 10]]) as any,
          "circle-color": "#dc2626",
          "circle-stroke-color": "#0f172a",
          "circle-stroke-width": 1.5,
          "circle-opacity": CONFIDENCE_OPACITY as any,
          "circle-stroke-opacity": CONFIDENCE_OPACITY as any,
        },
      });
      // Near a recorded SMR monument (≤60 m): dot with a thick white ring.
      m.addLayer({
        id: "candidates-smr",
        type: "circle",
        source: "candidates",
        filter: ["==", ["get", "smr_matched"], true],
        paint: {
          "circle-radius": candidateRadius([[6, 3], [13, 6], [17, 10]]) as any,
          "circle-color": "#dc2626",
          "circle-stroke-color": "#ffffff",
          "circle-stroke-width": 3,
          "circle-opacity": CONFIDENCE_OPACITY as any,
          "circle-stroke-opacity": CONFIDENCE_OPACITY as any,
        },
      });
      m.addLayer({
        id: "candidates-selected",
        type: "circle",
        source: "candidates",
        filter: ["==", ["get", "id"], ""],
        paint: {
          "circle-radius": ["interpolate", ["linear"], ["zoom"], 6, 8, 13, 12, 17, 18],
          "circle-color": "rgba(0,0,0,0)",
          "circle-stroke-color": "#22d3ee",
          "circle-stroke-width": 3,
        },
      });

      for (const layer of ["candidates-new", "candidates-smr"]) {
        m.on("click", layer, (e) => {
          const id = (e.features?.[0]?.properties as any)?.id;
          if (id) onSelectRef.current(id);
        });
        m.on("mouseenter", layer, () => (m.getCanvas().style.cursor = "pointer"));
        m.on("mouseleave", layer, () => (m.getCanvas().style.cursor = ""));
      }
      setLoaded(true);
    });

    // Keep the canvas in step with layout changes (sidebar, mobile rotation, etc.).
    const ro = new ResizeObserver(() => m.resize());
    ro.observe(containerRef.current);

    // Keep the scale above the credits whenever the two would overlap.
    const container = containerRef.current;
    const attribution = container.querySelector<HTMLElement>(".maplibregl-ctrl-attrib");
    const scaleCorner = container.querySelector<HTMLElement>(".maplibregl-ctrl-bottom-left");
    const scale = container.querySelector<HTMLElement>(".maplibregl-ctrl-scale");
    const placeScale = () => {
      if (!attribution || !scaleCorner || !scale) return;
      scaleCorner.style.bottom = "0px";
      const a = attribution.getBoundingClientRect();
      const s = scale.getBoundingClientRect();
      const map = container.getBoundingClientRect();
      if (a.width && s.width && a.left < s.right + 8 && a.right > s.left && a.top < s.bottom && a.bottom > s.top) {
        scaleCorner.style.bottom = Math.ceil(map.bottom - a.top) + "px";
      }
    };
    const attributionObserver = new ResizeObserver(placeScale);
    const mutationObserver = new MutationObserver(placeScale);
    if (attribution) {
      attributionObserver.observe(attribution);
      mutationObserver.observe(attribution, { attributes: true, attributeFilter: ["class"], childList: true, characterData: true, subtree: true });
    }
    if (scale) attributionObserver.observe(scale);
    attributionObserver.observe(container);

    return () => {
      attributionObserver.disconnect();
      mutationObserver.disconnect();
      ro.disconnect();
      m.remove();
      mapRef.current = null;
    };
  }, []);

  // Category colours (category list is known once data has loaded).
  useEffect(() => {
    const m = mapRef.current;
    if (!m || !loaded) return;
    const expr = categoryColourExpression(categories);
    m.setPaintProperty("candidates-new", "circle-color", expr);
    m.setPaintProperty("candidates-smr", "circle-color", expr);
  }, [loaded, categories]);

  // Candidate points.
  useEffect(() => {
    const m = mapRef.current;
    if (!m || !loaded) return;
    const src = m.getSource("candidates") as maplibregl.GeoJSONSource | undefined;
    src?.setData({
      type: "FeatureCollection",
      features: candidates.map((c) => ({
        type: "Feature",
        geometry: { type: "Point", coordinates: [c.lng, c.lat] },
        properties: {
          id: c.id,
          category: c.props.category,
          confidence: c.props.confidence,
          smr_matched: c.props.smr_matched,
        },
      })),
    });
  }, [loaded, candidates]);

  // Coverage cells.
  useEffect(() => {
    const m = mapRef.current;
    if (!m || !loaded) return;
    const analysed = new Set<string>();
    const analysedFeatures: GeoJSON.Feature[] = [];
    for (const b of batches) {
      for (const c of b.cells) {
        analysed.add(c);
        const f = cellFeature(c, { batch_id: b.id });
        if (f) analysedFeatures.push(f);
      }
    }
    const queueFeatures = queue
      .filter((q) => !analysed.has(q.cell_id) && q.status !== "analysed")
      .map((q) => cellFeature(q.cell_id, { area: q.area }))
      .filter((f): f is GeoJSON.Feature => f !== null);
    (m.getSource("analysed-cells") as maplibregl.GeoJSONSource | undefined)?.setData({
      type: "FeatureCollection",
      features: analysedFeatures,
    });
    (m.getSource("queue-cells") as maplibregl.GeoJSONSource | undefined)?.setData({
      type: "FeatureCollection",
      features: queueFeatures,
    });
    // First load: zoom to the analysed area.
    if (!fittedRef.current && batches.length) {
      fittedRef.current = true;
      const bb = batches.map((b) => b.bbox_wgs84);
      m.fitBounds(
        [
          [Math.min(...bb.map((b) => b[0])), Math.min(...bb.map((b) => b[1]))],
          [Math.max(...bb.map((b) => b[2])), Math.max(...bb.map((b) => b[3]))],
        ],
        { padding: 60, duration: 0, maxZoom: 15 },
      );
    }
  }, [loaded, batches, queue]);

  // Layer visibility.
  useEffect(() => {
    const m = mapRef.current;
    if (!m || !loaded) return;
    const vis = (on: boolean) => (on ? "visible" : "none");
    m.setLayoutProperty("analysed-cells-fill", "visibility", vis(showAnalysed));
    m.setLayoutProperty("analysed-cells-line", "visibility", vis(showAnalysed));
    m.setLayoutProperty("queue-cells-line", "visibility", vis(showQueue));
  }, [loaded, showAnalysed, showQueue]);

  // Selection highlight; pan to the selection if it is off-screen.
  useEffect(() => {
    const m = mapRef.current;
    if (!m || !loaded) return;
    m.setFilter("candidates-selected", ["==", ["get", "id"], selectedId ?? ""]);
    const c = candidates.find((x) => x.id === selectedId);
    if (c && !m.getBounds().contains([c.lng, c.lat])) {
      m.easeTo({ center: [c.lng, c.lat], zoom: Math.max(m.getZoom(), 15) });
    }
  }, [loaded, selectedId, candidates]);

  // MapLibre adds `.maplibregl-map { position: relative }` to the container, which
  // overrides a Tailwind `absolute` on the same element (its CSS loads later). So the
  // positioning lives on a wrapper and the map container just fills it.
  return (
    <div className="anomaly-static-map absolute inset-0">
      <div ref={containerRef} className="h-full w-full" />
    </div>
  );
}

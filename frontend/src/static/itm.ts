// Inverse Transverse Mercator for Irish Transverse Mercator (EPSG:2157) to
// lon/lat (ETRS89, which equals WGS84 to well under a metre for display).
// Snyder, "Map Projections: A Working Manual" (1987), eqs. 8-18..8-25.
// Used only to draw 1 km grid cells; candidate points carry exact WGS84
// coordinates computed by pyproj in the backend.

const A = 6378137.0; // GRS80
const F = 1 / 298.257222101;
const E2 = F * (2 - F);
const EP2 = E2 / (1 - E2);
const K0 = 0.99982;
const LAT0 = (53.5 * Math.PI) / 180;
const LON0 = (-8 * Math.PI) / 180;
const FE = 600000;
const FN = 750000;

function meridianArc(phi: number): number {
  const e4 = E2 * E2;
  const e6 = e4 * E2;
  return (
    A *
    ((1 - E2 / 4 - (3 * e4) / 64 - (5 * e6) / 256) * phi -
      ((3 * E2) / 8 + (3 * e4) / 32 + (45 * e6) / 1024) * Math.sin(2 * phi) +
      ((15 * e4) / 256 + (45 * e6) / 1024) * Math.sin(4 * phi) -
      ((35 * e6) / 3072) * Math.sin(6 * phi))
  );
}

const M0 = meridianArc(LAT0);

/** ITM easting/northing (metres) → [lng, lat] degrees. */
export function itmToWgs84(x: number, y: number): [number, number] {
  const e4 = E2 * E2;
  const e6 = e4 * E2;
  const M = M0 + (y - FN) / K0;
  const mu = M / (A * (1 - E2 / 4 - (3 * e4) / 64 - (5 * e6) / 256));
  const e1 = (1 - Math.sqrt(1 - E2)) / (1 + Math.sqrt(1 - E2));
  const phi1 =
    mu +
    ((3 * e1) / 2 - (27 * e1 ** 3) / 32) * Math.sin(2 * mu) +
    ((21 * e1 ** 2) / 16 - (55 * e1 ** 4) / 32) * Math.sin(4 * mu) +
    ((151 * e1 ** 3) / 96) * Math.sin(6 * mu) +
    ((1097 * e1 ** 4) / 512) * Math.sin(8 * mu);
  const sin1 = Math.sin(phi1);
  const cos1 = Math.cos(phi1);
  const tan1 = Math.tan(phi1);
  const C1 = EP2 * cos1 * cos1;
  const T1 = tan1 * tan1;
  const N1 = A / Math.sqrt(1 - E2 * sin1 * sin1);
  const R1 = (A * (1 - E2)) / Math.pow(1 - E2 * sin1 * sin1, 1.5);
  const D = (x - FE) / (N1 * K0);
  const phi =
    phi1 -
    ((N1 * tan1) / R1) *
      ((D * D) / 2 -
        ((5 + 3 * T1 + 10 * C1 - 4 * C1 * C1 - 9 * EP2) * D ** 4) / 24 +
        ((61 + 90 * T1 + 298 * C1 + 45 * T1 * T1 - 252 * EP2 - 3 * C1 * C1) * D ** 6) / 720);
  const lam =
    LON0 +
    (D -
      ((1 + 2 * T1 + C1) * D ** 3) / 6 +
      ((5 - 2 * C1 + 28 * T1 - 3 * C1 * C1 + 8 * EP2 + 24 * T1 * T1) * D ** 5) / 120) /
      cos1;
  return [(lam * 180) / Math.PI, (phi * 180) / Math.PI];
}

/** Closed lon/lat ring for an ITM bbox, densified so edges follow the grid. */
export function itmBboxRing(
  minx: number,
  miny: number,
  maxx: number,
  maxy: number,
  steps = 4,
): [number, number][] {
  const pts: [number, number][] = [];
  for (let i = 0; i < steps; i++) pts.push([minx + ((maxx - minx) * i) / steps, miny]);
  for (let i = 0; i < steps; i++) pts.push([maxx, miny + ((maxy - miny) * i) / steps]);
  for (let i = 0; i < steps; i++) pts.push([maxx - ((maxx - minx) * i) / steps, maxy]);
  for (let i = 0; i < steps; i++) pts.push([minx, maxy - ((maxy - miny) * i) / steps]);
  const ring = pts.map(([x, y]) => itmToWgs84(x, y));
  ring.push(ring[0]);
  return ring;
}

/** Cell id "ITM_578_782" → ITM bbox [minx, miny, maxx, maxy]. */
export function cellBbox(cellId: string): [number, number, number, number] | null {
  const m = /^ITM_(\d{3})_(\d{3})$/.exec(cellId);
  if (!m) return null;
  const e = Number(m[1]) * 1000;
  const n = Number(m[2]) * 1000;
  return [e, n, e + 1000, n + 1000];
}

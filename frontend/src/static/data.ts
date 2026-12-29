// Static-site data: everything comes from files under `${BASE_URL}data/`,
// copied from the repo's data/ dir at build time (scripts/static-data.mjs).

export interface RecallSummary {
  smr_records: number;
  within_50m: number;
  within_60m: number;
  recall_50m: number | null;
  recall_60m: number | null;
}

export interface ManifestBatch {
  id: string;
  file: string;
  area_name: string;
  bbox_itm: number[];
  bbox_wgs84: number[];
  cells: string[];
  tiles: string[];
  analyser: string;
  model: string | null;
  analysis_date: string;
  contributor: string;
  method_version: string;
  source_run_id?: string;
  candidate_count: number;
  smr_recall: RecallSummary | null;
}

export interface Manifest {
  schema_version: number;
  batches: ManifestBatch[];
}

export interface NearestSmr {
  smrs: string;
  monument_class: string;
  distance_m: number;
}

export interface CandidateProps {
  id: string;
  batch_id: string;
  itm_e: number;
  itm_n: number;
  bbox_itm: number[] | null;
  category: string;
  confidence: number;
  score: number | null;
  description: string;
  rationale: string;
  best_evidence?: string | null;
  tile_stack_id: string;
  source_finding_id?: string;
  nearest_smr: NearestSmr | null;
  smr_matched: boolean;
}

export interface Candidate {
  id: string;
  lng: number;
  lat: number;
  props: CandidateProps;
  batch: ManifestBatch;
}

export interface QueueRow {
  cell_id: string;
  min_e: number;
  min_n: number;
  max_e: number;
  max_n: number;
  county: string;
  area: string;
  smr_records: string;
  status: string;
  batch_id: string;
  notes: string;
}

export interface SiteData {
  manifest: Manifest;
  candidates: Candidate[];
  queue: QueueRow[];
  errors: string[];
}

export const dataUrl = (path: string) => `${import.meta.env.BASE_URL}data/${path}`;

async function getJson<T>(path: string): Promise<T> {
  const r = await fetch(dataUrl(path));
  if (!r.ok) throw new Error(`${path}: HTTP ${r.status}`);
  return (await r.json()) as T;
}

/** Minimal RFC 4180 CSV parser (quoted fields, doubled quotes). */
export function parseCsv(text: string): Record<string, string>[] {
  const rows: string[][] = [];
  let row: string[] = [];
  let field = "";
  let quoted = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (quoted) {
      if (ch === '"' && text[i + 1] === '"') {
        field += '"';
        i++;
      } else if (ch === '"') {
        quoted = false;
      } else {
        field += ch;
      }
    } else if (ch === '"') {
      quoted = true;
    } else if (ch === ",") {
      row.push(field);
      field = "";
    } else if (ch === "\n" || ch === "\r") {
      if (ch === "\r" && text[i + 1] === "\n") i++;
      row.push(field);
      rows.push(row);
      row = [];
      field = "";
    } else {
      field += ch;
    }
  }
  if (field !== "" || row.length) {
    row.push(field);
    rows.push(row);
  }
  const [header, ...body] = rows.filter((r) => r.length > 1 || r[0] !== "");
  if (!header) return [];
  return body.map((r) => Object.fromEntries(header.map((h, i) => [h, r[i] ?? ""])));
}

export async function loadSiteData(): Promise<SiteData> {
  const errors: string[] = [];
  const manifest = await getJson<Manifest>("manifest.json");
  const candidates: Candidate[] = [];
  await Promise.all(
    manifest.batches.map(async (b) => {
      try {
        const fc = await getJson<{ features: any[] }>(b.file);
        for (const f of fc.features) {
          const [lng, lat] = f.geometry.coordinates as [number, number];
          candidates.push({ id: f.properties.id, lng, lat, props: f.properties, batch: b });
        }
      } catch (e) {
        errors.push(`Could not load batch ${b.id}: ${(e as Error).message}`);
      }
    }),
  );
  candidates.sort((a, b) => a.id.localeCompare(b.id));
  let queue: QueueRow[] = [];
  try {
    const r = await fetch(dataUrl("queue.csv"));
    if (r.ok) {
      queue = parseCsv(await r.text()).map((q) => ({
        ...(q as unknown as QueueRow),
        min_e: Number(q.min_e),
        min_n: Number(q.min_n),
        max_e: Number(q.max_e),
        max_n: Number(q.max_n),
      }));
    }
  } catch (e) {
    errors.push(`Could not load queue.csv: ${(e as Error).message}`);
  }
  return { manifest, candidates, queue, errors };
}

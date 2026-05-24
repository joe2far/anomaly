import type { AttributionEntry, Finding, Run } from "../types";

async function jsonFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(path, init);
  if (!r.ok) {
    const body = await r.text();
    throw new Error(`${r.status}: ${body}`);
  }
  return (await r.json()) as T;
}

export const api = {
  health: () => jsonFetch<{ status: string; analyser: string }>("/api/health"),
  attribution: () => jsonFetch<{ sources: AttributionEntry[] }>("/api/attribution"),
  settings: () => jsonFetch<Record<string, unknown>>("/api/settings"),

  listRuns: () => jsonFetch<Run[]>("/api/runs"),
  getRun: (id: string) => jsonFetch<Run & { tile_stacks: any[] }>(`/api/runs/${id}`),
  createRun: (payload: {
    label: string;
    notes?: string;
    aoi_geojson: any;
    allow_urban?: boolean;
    analyser?: string;
  }) =>
    jsonFetch<Run>("/api/runs", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(payload),
    }),
  triggerIngest: (id: string) =>
    jsonFetch<{
      new_findings: number;
      completed_tile_stacks: number;
      status: string;
      finding_count: number;
    }>(`/api/runs/${id}/ingest`, { method: "POST" }),

  listFindings: (runId: string, params: Record<string, string> = {}) => {
    const q = new URLSearchParams(params).toString();
    return jsonFetch<Finding[]>(`/api/runs/${runId}/findings${q ? `?${q}` : ""}`);
  },
  getFinding: (id: string) => jsonFetch<Finding & { tile_stack: any }>(`/api/findings/${id}`),

  postFeedback: (id: string, verdict: "interesting" | "noise" | "maybe", note = "") =>
    jsonFetch(`/api/findings/${id}/feedback`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ verdict, note }),
    }),
};

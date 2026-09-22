export type RunStatus =
  | "pending"
  | "running"
  | "aggregating"
  | "complete"
  | "failed"
  | "refused";

export interface Run {
  id: string;
  label: string;
  status: RunStatus;
  jurisdiction: string;
  tile_count: number;
  completed_count: number;
  finding_count: number;
  area_km2: number;
  created_at: string;
  analyser: string;
}

export interface Finding {
  id: string;
  run_id: string;
  tile_stack_id: string;
  category: string;
  confidence: number;
  description: string;
  reasoning: string;
  best_evidence: string;
  centroid_lat: number;
  centroid_lng: number;
  bbox_itm: number[];
  bbox_in_tile: number[];
  townland: string | null;
  county: string | null;
  smr_match_classid: string | null;
  smr_match_classification: string | null;
  smr_match_distance_m: number | null;
  score: number;
  score_breakdown: Record<string, number>;
  merged_count: number;
  reviewed: boolean;
}

export interface AttributionEntry {
  name: string;
  licence: string;
  licence_url: string;
  attribution: string;
  coverage: string;
  data_type: string;
}

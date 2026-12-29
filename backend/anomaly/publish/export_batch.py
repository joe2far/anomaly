"""Export a completed local run as a committed data batch.

    uv run anomaly export-batch <run_id> --batch-id <id> --contributor <handle>

reads the run from the local SQLite DB (`data/anomaly.sqlite`, tables `run`,
`tilestack`, `finding`), writes `data/batches/<batch-id>.geojson`, and updates
`data/manifest.json` and `data/queue.csv`. `--from-csv` builds the batch from a
candidates CSV instead (e.g. `docs/m3/candidates_claude_2026-12-29.csv`) when
the DB is not available.

Coordinates are published exactly as the pipeline computed them (Joe's
decision, 29 Dec 2026): no blurring or rounding.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

from anomaly.geo.crs import wgs84_to_itm
from anomaly.publish import METHOD_VERSION, SMR_NEAR_RADIUS_M
from anomaly.publish.grid import (
    CELL_SIZE_M,
    GRID_TOLERANCE_M,
    TILE_SIZE_M,
    Cell,
    bbox_itm_to_wgs84,
    cell_for_point,
    cells_envelope,
    cells_for_bbox,
    parse_cell_id,
)
from anomaly.publish.smr_index import SMRIndex, recall

SCHEMA_VERSION = 1
BATCH_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{2,79}$")
# GitHub handle or plain name. No "@": email addresses are never published.
CONTRIBUTOR_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._'-]{0,79}$")

REPO_ROOT = Path(__file__).resolve().parents[3]
PROMPT_PATH = REPO_ROOT / "claude_code" / "prompts" / "tile_analysis.md"

DATA_SOURCES: dict[str, dict] = {
    "gsi_lidar": {
        "id": "gsi_lidar",
        "name": "Geological Survey Ireland LiDAR DTM (multi-azimuth hillshade and local relief model, computed locally)",
        "licence": "CC BY 4.0",
        "attribution": "Contains Irish Public Sector Data (Geological Survey Ireland) licensed under a Creative Commons Attribution 4.0 International (CC BY 4.0) licence.",
        "role": "imagery analysed",
    },
    "nms_smr": {
        "id": "nms_smr",
        "name": "National Monuments Service Sites and Monuments Record (Archaeological Survey of Ireland)",
        "licence": "CC BY 4.0",
        "attribution": "© National Monuments Service, Government of Ireland",
        "role": "scoring only (nearest record, SMR recall)",
    },
    "tailte_ortho": {
        "id": "tailte_ortho",
        "name": "Tailte Éireann orthophotography",
        "licence": "Tailte Éireann licence (not open data)",
        "attribution": "© Tailte Éireann",
        "role": "imagery analysed",
    },
}


class ExportError(ValueError):
    pass


@dataclass
class Candidate:
    source_finding_id: str
    tile_stack_id: str
    category: str
    confidence: float
    score: float | None
    description: str
    rationale: str
    itm_e: float
    itm_n: float
    lng: float
    lat: float
    bbox_itm: list[float] | None = None
    best_evidence: str | None = None


@dataclass
class RunData:
    run_id: str
    label: str
    aoi_bbox_itm: list[float] | None
    created_at: str | None
    analysis_date: str | None
    analyser: str
    tiles: list[dict] = field(default_factory=list)
    candidates: list[Candidate] = field(default_factory=list)
    source: str = "sqlite"


# --- Loading --------------------------------------------------------------------


def _json_col(v):
    if v is None or isinstance(v, (list, dict)):
        return v
    return json.loads(v)


def load_run_from_db(db_path: Path, run_id: str) -> RunData:
    if not Path(db_path).exists():
        raise ExportError(f"database not found: {db_path}")
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        run = con.execute("SELECT * FROM run WHERE id = ?", (run_id,)).fetchone()
        if run is None:
            raise ExportError(f"run {run_id!r} not found in {db_path}")
        status = str(run["status"]).lower()
        if status != "complete":
            raise ExportError(f"run {run_id} is {status!r}, not complete; finish /analyse and ingest first")
        findings = con.execute(
            "SELECT * FROM finding WHERE run_id = ? ORDER BY rowid", (run_id,)
        ).fetchall()
        tiles = con.execute(
            "SELECT * FROM tilestack WHERE run_id = ? ORDER BY id", (run_id,)
        ).fetchall()
    finally:
        con.close()

    cands: list[Candidate] = []
    for f in findings:
        bbox = [float(v) for v in _json_col(f["bbox_itm"])]
        e, n = (bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2
        cands.append(Candidate(
            source_finding_id=f["id"],
            tile_stack_id=f["tile_stack_id"],
            category=f["category"],
            confidence=float(f["confidence"]),
            score=float(f["score"]) if f["score"] is not None else None,
            description=f["description"] or "",
            rationale=f["reasoning"] or "",
            itm_e=e,
            itm_n=n,
            lng=float(f["centroid_lng"]),
            lat=float(f["centroid_lat"]),
            bbox_itm=bbox,
            best_evidence=f["best_evidence"],
        ))
    per_tile: dict[str, int] = {}
    for c in cands:
        per_tile[c.tile_stack_id] = per_tile.get(c.tile_stack_id, 0) + 1
    tile_rows = [{
        "id": t["id"],
        "bbox_itm": [float(v) for v in _json_col(t["bbox_itm"])],
        "status": t["status"],
        "skipped": bool(t["skipped"]),
        "skip_reason": t["skip_reason"],
        "candidate_count": per_tile.get(t["id"], 0),
    } for t in tiles]
    dates = sorted(str(f["created_at"])[:10] for f in findings if f["created_at"])
    return RunData(
        run_id=run_id,
        label=run["label"],
        aoi_bbox_itm=[float(v) for v in _json_col(run["aoi_bbox_itm"])],
        created_at=str(run["created_at"]),
        analysis_date=dates[-1] if dates else str(run["updated_at"])[:10],
        analyser=run["analyser"],
        tiles=tile_rows,
        candidates=cands,
    )


def load_run_from_csv(csv_path: Path, run_id: str) -> RunData:
    """Fallback: a candidates CSV as written for M3 labelling (columns
    finding_id, category, confidence, score, itm_e, itm_n, lat, lng,
    tile_stack_id, description; optional reasoning/rationale, bbox_itm)."""
    with open(csv_path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    cands: list[Candidate] = []
    for r in rows:
        lat, lng = float(r["lat"]), float(r["lng"])
        if r.get("itm_e") and r.get("itm_n"):
            e, n = float(r["itm_e"]), float(r["itm_n"])
        else:
            e, n = wgs84_to_itm(lng, lat)
        bbox = json.loads(r["bbox_itm"]) if r.get("bbox_itm") else None
        cands.append(Candidate(
            source_finding_id=r.get("finding_id") or r.get("id") or "",
            tile_stack_id=r.get("tile_stack_id") or "",
            category=r["category"],
            confidence=float(r["confidence"]),
            score=float(r["score"]) if r.get("score") else None,
            description=r.get("description", ""),
            rationale=r.get("rationale") or r.get("reasoning") or "",
            itm_e=e, itm_n=n, lng=lng, lat=lat, bbox_itm=bbox,
        ))
    per_tile: dict[str, int] = {}
    for c in cands:
        per_tile[c.tile_stack_id] = per_tile.get(c.tile_stack_id, 0) + 1
    return RunData(
        run_id=run_id, label=run_id, aoi_bbox_itm=None, created_at=None, analysis_date=None,
        analyser="claude_code",
        tiles=[{"id": t, "bbox_itm": None, "status": "done", "skipped": False,
                "skip_reason": None, "candidate_count": k} for t, k in sorted(per_tile.items())],
        candidates=cands, source="csv",
    )


# --- Building -------------------------------------------------------------------


def prompt_sha256(path: Path = PROMPT_PATH) -> str | None:
    if not path.exists():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve_cells(run: RunData, cell_ids: list[str] | None) -> list[Cell]:
    if cell_ids:
        return sorted({parse_cell_id(c) for c in cell_ids})
    if run.aoi_bbox_itm:
        try:
            return cells_for_bbox(run.aoi_bbox_itm)
        except ValueError as exc:
            raise ExportError(
                f"run AOI {run.aoi_bbox_itm} is not aligned to the 1 km ITM grid ({exc}). "
                "Create runs for whole cells (`anomaly run-cell`), or pass --cells."
            ) from exc
    cells = sorted({cell_for_point(c.itm_e, c.itm_n) for c in run.candidates})
    if not cells:
        raise ExportError("cannot infer grid cells: no AOI bbox and no candidates; pass --cells")
    return cells


def _ordered(cands: list[Candidate]) -> list[Candidate]:
    # Highest score first (as in the review UI and the M3 candidates CSV). The
    # sort is stable, so ties keep the input order (DB insertion order).
    return sorted(cands, key=lambda c: -(c.score if c.score is not None else -1.0))


def build_batch(
    run: RunData,
    *,
    batch_id: str,
    contributor: str,
    area_name: str | None = None,
    model: str | None = None,
    analyser_version: str | None = None,
    analysis_date: str | None = None,
    cell_ids: list[str] | None = None,
    data_sources: list[str] | None = None,
    blind: bool | None = None,
    notes: str = "",
    smr_index: SMRIndex | None = None,
) -> dict:
    if not BATCH_ID_RE.match(batch_id):
        raise ExportError(f"batch id {batch_id!r} must match {BATCH_ID_RE.pattern}")
    if not CONTRIBUTOR_RE.match(contributor):
        raise ExportError("contributor must be a GitHub handle or a name (no email addresses)")
    date = analysis_date or run.analysis_date
    if not date or not re.match(r"^\d{4}-\d{2}-\d{2}$", date):
        raise ExportError("analysis date unknown; pass --date YYYY-MM-DD")

    cells = resolve_cells(run, cell_ids)
    bbox = cells_envelope(cells)
    srcs = data_sources or ["gsi_lidar", "nms_smr"]
    unknown = [s for s in srcs if s not in DATA_SOURCES]
    if unknown:
        raise ExportError(f"unknown data source(s) {unknown}; known: {sorted(DATA_SOURCES)}")

    features = []
    for k, c in enumerate(_ordered(run.candidates), start=1):
        cid = f"{batch_id}-C{k:02d}"
        nearest = smr_index.nearest(c.itm_e, c.itm_n, SMR_NEAR_RADIUS_M) if smr_index else None
        props = {
            "id": cid,
            "batch_id": batch_id,
            "itm_e": c.itm_e,
            "itm_n": c.itm_n,
            "bbox_itm": c.bbox_itm,
            "category": c.category,
            "confidence": c.confidence,
            "score": c.score,
            "description": c.description,
            "rationale": c.rationale,
            "best_evidence": c.best_evidence,
            "tile_stack_id": c.tile_stack_id,
            "source_finding_id": c.source_finding_id,
            "nearest_smr": nearest,
            "smr_matched": nearest is not None,
        }
        features.append({
            "type": "Feature",
            "id": cid,
            "geometry": {"type": "Point", "coordinates": [c.lng, c.lat]},
            "properties": props,
        })

    smr = None
    if smr_index is not None:
        r = recall(smr_index, [c.bbox_itm for c in cells],
                   [(f["properties"]["itm_e"], f["properties"]["itm_n"]) for f in features])
        for rec in r["records"]:
            j = rec.pop("nearest_candidate_index")
            rec["nearest_candidate"] = features[j]["id"] if j is not None else None
        smr = r

    batch_meta = {
        "schema_version": SCHEMA_VERSION,
        "id": batch_id,
        "area_name": area_name or run.label,
        "crs": "EPSG:2157",
        "bbox_itm": list(bbox),
        "bbox_wgs84": bbox_itm_to_wgs84(bbox),
        "grid": {"cell_size_m": CELL_SIZE_M, "tile_size_m": TILE_SIZE_M,
                 "tolerance_m": GRID_TOLERANCE_M},
        "cells": [c.id for c in cells],
        "tiles": run.tiles,
        "analyser": run.analyser,
        "model": model,
        "analyser_version": analyser_version,
        "analysis_date": date,
        "contributor": contributor,
        "method_version": METHOD_VERSION,
        "prompt_sha256": prompt_sha256(),
        "source_run": {
            "run_id": run.run_id,
            "label": run.label,
            "aoi_bbox_itm": run.aoi_bbox_itm,
            "created_at": run.created_at,
            "exported_from": run.source,
        },
        "data_sources": [DATA_SOURCES[s] for s in srcs],
        "blind": blind,
        "notes": notes,
        "candidate_count": len(features),
        "smr_recall": smr,
    }
    return {"type": "FeatureCollection", "batch": batch_meta, "features": features}


# --- Writing --------------------------------------------------------------------


def dump_json(obj, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def manifest_entry(batch: dict, file: str) -> dict:
    b = batch["batch"]
    r = b.get("smr_recall")
    return {
        "id": b["id"],
        "file": file,
        "area_name": b["area_name"],
        "bbox_itm": b["bbox_itm"],
        "bbox_wgs84": b["bbox_wgs84"],
        "cells": b["cells"],
        "tiles": [t["id"] for t in b["tiles"]],
        "analyser": b["analyser"],
        "model": b["model"],
        "analysis_date": b["analysis_date"],
        "contributor": b["contributor"],
        "method_version": b["method_version"],
        "source_run_id": b["source_run"]["run_id"],
        "candidate_count": b["candidate_count"],
        "smr_recall": None if r is None else {
            k: r[k] for k in ("smr_records", "within_50m", "within_60m", "recall_50m", "recall_60m")
        },
    }


def empty_manifest() -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "description": "Index of Anomaly candidate batches. See data/README.md.",
        "licence": "CC BY 4.0 (see data/LICENSE)",
        "grid": {"crs": "EPSG:2157", "cell_size_m": CELL_SIZE_M, "tile_size_m": TILE_SIZE_M,
                 "cell_id_format": "ITM_<easting km>_<northing km>"},
        "batches": [],
    }


def update_manifest(manifest_path: Path, entry: dict) -> dict:
    m = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else empty_manifest()
    m["batches"] = [b for b in m.get("batches", []) if b["id"] != entry["id"]] + [entry]
    m["batches"].sort(key=lambda b: b["id"])
    dump_json(m, manifest_path)
    return m


QUEUE_HEADER = ["cell_id", "min_e", "min_n", "max_e", "max_n", "county", "area",
                "smr_records", "status", "batch_id", "notes"]


def read_queue(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def write_queue(path: Path, rows: list[dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=QUEUE_HEADER, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in QUEUE_HEADER})


def update_queue(path: Path, batch: dict, smr_index: SMRIndex | None = None) -> None:
    b = batch["batch"]
    rows = read_queue(path)
    by_id = {r["cell_id"]: r for r in rows}
    for cid in b["cells"]:
        row = by_id.get(cid)
        if row is None:
            cell = parse_cell_id(cid)
            minx, miny, maxx, maxy = (int(v) for v in cell.bbox_itm)
            row = {"cell_id": cid, "min_e": minx, "min_n": miny, "max_e": maxx, "max_n": maxy,
                   "county": "", "area": b["area_name"],
                   "smr_records": len(smr_index.in_bbox(cell.bbox_itm)) if smr_index else "",
                   "notes": ""}
            rows.append(row)
            by_id[cid] = row
        row["status"] = "analysed"
        row["batch_id"] = b["id"]
    write_queue(path, rows)


def export(
    run: RunData,
    out_dir: Path,
    *,
    smr_index_path: Path | None = None,
    **kwargs,
) -> tuple[Path, dict]:
    out_dir = Path(out_dir)
    idx_path = smr_index_path or out_dir / "reference" / "smr_index.csv.gz"
    smr_index = SMRIndex.load(idx_path) if Path(idx_path).exists() else None
    batch = build_batch(run, smr_index=smr_index, **kwargs)
    bid = batch["batch"]["id"]
    rel = f"batches/{bid}.geojson"
    path = out_dir / rel
    dump_json(batch, path)
    update_manifest(out_dir / "manifest.json", manifest_entry(batch, rel))
    update_queue(out_dir / "queue.csv", batch, smr_index)
    return path, batch


__all__ = [
    "DATA_SOURCES",
    "ExportError",
    "build_batch",
    "export",
    "load_run_from_csv",
    "load_run_from_db",
    "manifest_entry",
    "update_manifest",
    "update_queue",
]

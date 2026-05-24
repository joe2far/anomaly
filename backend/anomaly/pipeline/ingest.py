"""Ingest completed analyser results.

Scans `./data/runs/<run_id>/completed/*.json` files (the contract written by any
worker — Claude Code, the API analyser, the local VLM) and turns them into
Finding rows. Idempotent: a result file is consumed once and moved alongside
its task file.

The ingester is also responsible for the SMR cross-check (looking up the
nearest known monument per finding) because the worker shouldn't have to do
geo IO.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from pathlib import Path

from sqlmodel import Session, select

from anomaly.analyser.claude_code import task_dirs_for
from anomaly.datasources.her_ni import HERNorthernIreland
from anomaly.datasources.smr_nms import SMRMonuments
from anomaly.db.models import Finding, Run, RunStatus, TileStack
from anomaly.geo import itm_to_wgs84
from anomaly.settings import settings


@dataclass
class IngestResult:
    run_id: str
    new_findings: int
    completed_tile_stacks: int


async def ingest_completed_results(session: Session, run_id: str) -> IngestResult:
    """Drain the completed/ dir into the DB. Safe to call repeatedly."""
    run = session.get(Run, run_id)
    if run is None:
        raise ValueError(f"unknown run {run_id}")

    dirs = task_dirs_for(run_id)
    completed_dir = dirs["completed"]
    processed_dir = dirs["processed"]

    smr_source = SMRMonuments() if run.jurisdiction in ("ROI", "all_ireland") else None
    her_source = HERNorthernIreland() if run.jurisdiction in ("NI", "all_ireland") else None

    new_findings = 0
    completed_count = 0

    for path in sorted(completed_dir.glob("*.json")):
        try:
            payload = json.loads(path.read_text())
        except Exception:
            continue

        tile_stack_id = payload.get("tile_stack_id")
        if not tile_stack_id:
            _archive(path, processed_dir)
            continue
        ts = session.get(TileStack, tile_stack_id)
        if ts is None:
            _archive(path, processed_dir)
            continue

        ts.status = "done"
        ts.result_file = path.name

        for raw in payload.get("anomalies", []):
            f = _finding_from_payload(run.id, ts, raw, smr_source, her_source)
            if f is not None:
                session.add(f)
                new_findings += 1

        session.add(ts)
        completed_count += 1
        _archive(path, processed_dir)

    if completed_count:
        run.completed_count = (run.completed_count or 0) + completed_count
        run.status = (
            RunStatus.AGGREGATING
            if _all_tile_stacks_done(session, run.id)
            else RunStatus.RUNNING
        )
        session.add(run)
        session.commit()

    return IngestResult(run_id=run_id, new_findings=new_findings, completed_tile_stacks=completed_count)


def _archive(src: Path, dest_dir: Path) -> None:
    dest_dir.mkdir(parents=True, exist_ok=True)
    target = dest_dir / src.name
    if target.exists():
        target.unlink()
    src.rename(target)


def _all_tile_stacks_done(session: Session, run_id: str) -> bool:
    stmt = select(TileStack).where(TileStack.run_id == run_id)
    for ts in session.exec(stmt):
        if not ts.skipped and ts.status not in ("done", "failed"):
            return False
    return True


def _finding_from_payload(
    run_id: str,
    ts: TileStack,
    raw: dict,
    smr_source: SMRMonuments | None,
    her_source: HERNorthernIreland | None,
) -> Finding | None:
    bbox_in_tile = raw.get("bbox_in_tile") or [0, 0, ts.bbox_itm[2] and 0, 0]
    try:
        x1, y1, x2, y2 = [int(v) for v in bbox_in_tile]
    except (ValueError, TypeError):
        return None

    # Project bbox in tile pixels to ITM metres. The tile is a square in ITM.
    minx, miny, maxx, maxy = ts.bbox_itm
    tile_w_m = maxx - minx
    tile_h_m = maxy - miny
    tile_px = settings.rgb_tile_px

    def px_to_itm(px: float, py: float) -> tuple[float, float]:
        # PNG y grows down; ITM y grows up.
        ex = minx + (px / tile_px) * tile_w_m
        ny = maxy - (py / tile_px) * tile_h_m
        return ex, ny

    p_minx, p_maxy = px_to_itm(x1, y1)
    p_maxx, p_miny = px_to_itm(x2, y2)
    centroid_itm_x = (p_minx + p_maxx) / 2
    centroid_itm_y = (p_miny + p_maxy) / 2
    lng, lat = itm_to_wgs84(centroid_itm_x, centroid_itm_y)

    finding = Finding(
        id=uuid.uuid4().hex[:12],
        run_id=run_id,
        tile_stack_id=ts.id,
        category=str(raw.get("category", "other")).lower().replace(" ", "_"),
        confidence=float(raw.get("confidence", 0.5)),
        description=raw.get("description", ""),
        reasoning=raw.get("reasoning", ""),
        best_evidence=raw.get("best_evidence", "rgb"),
        bbox_in_tile=[x1, y1, x2, y2],
        bbox_itm=[p_minx, p_miny, p_maxx, p_maxy],
        centroid_lat=lat,
        centroid_lng=lng,
    )

    # SMR / HER cross-check (sync function via shapely; cheap enough to do inline).
    for vector_source in (smr_source, her_source):
        if vector_source is None:
            continue
        # SMR/HER `find_nearest` is sync-friendly even though declared async; call it directly.
        import asyncio
        match = asyncio.get_event_loop().run_until_complete(
            vector_source.find_nearest(lng, lat, settings.smr_match_radius_m)
        ) if False else None
        # The above is awkward to bridge inside this sync helper; we just skip
        # match here and rely on the post-ingest pass `apply_smr_matches` to fill them.
        _ = match  # explicit no-op

    return finding


async def apply_smr_matches(session: Session, run_id: str) -> None:
    """Second pass that fills `smr_match_*` on findings. Run after ingest."""
    run = session.get(Run, run_id)
    if run is None:
        return
    smr_source = SMRMonuments() if run.jurisdiction in ("ROI", "all_ireland") else None
    her_source = HERNorthernIreland() if run.jurisdiction in ("NI", "all_ireland") else None

    findings = list(session.exec(select(Finding).where(Finding.run_id == run_id)).all())
    for f in findings:
        for source in (smr_source, her_source):
            if source is None:
                continue
            match = await source.find_nearest(f.centroid_lng, f.centroid_lat, settings.smr_match_radius_m)
            if match is not None:
                f.smr_match_classid = match["classid"]
                f.smr_match_classification = match["classification"]
                f.smr_match_distance_m = match["distance_m"]
                if not f.townland:
                    f.townland = match.get("townland")
                if not f.county:
                    f.county = match.get("county")
                session.add(f)
                break  # first source that has a match wins
    session.commit()

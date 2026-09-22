"""Run orchestration: AOI → tiles → prefilter → task files.

The runner is a single async function that does everything between the user
clicking 'go' and the system being in a state where it's waiting for the
worker. Most of the heavy lifting is fan-out (one source.fetch per tile per
layer) which we run with a small concurrency bound to keep cache writes sane.
"""

from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass
from datetime import datetime

from shapely.geometry import box, shape
from sqlmodel import Session

from anomaly.analyser import get_analyser
from anomaly.analyser.base import TileContext
from anomaly.datasources import enabled_sources
from anomaly.db.models import Run, RunStatus, TileStack
from anomaly.geo import BBox, bbox_area_km2, project_geom
from anomaly.geo.crs import ITM, WGS84
from anomaly.geo.ireland import jurisdictions_for_bbox_wgs84
from anomaly.pipeline.prefilter import prefilter_tile
from anomaly.pipeline.tiling import tile_aoi
from anomaly.refusal import check_refusal
from anomaly.settings import settings


@dataclass
class RunSpec:
    label: str
    aoi_geojson: dict          # WGS84 GeoJSON Polygon
    notes: str = ""
    allow_urban: bool = False
    analyser_name: str | None = None  # None => use settings.analyser


async def start_run(session: Session, spec: RunSpec) -> Run:
    """Create a run, prefilter tiles, write analyser tasks.

    Returns the created Run row in `PENDING` state (or `REFUSED` if the notes
    failed the refusal check, or `COMPLETE` with zero tiles if nothing survived
    prefilter)."""
    refusal = check_refusal(spec.label, spec.notes)
    if refusal is not None:
        run = _new_run(spec, status=RunStatus.REFUSED, refusal=refusal.message,
                       jurisdiction="ROI", sources=[], aoi_bbox_itm=[0, 0, 1, 1], area_km2=0)
        session.add(run)
        session.commit()
        return run

    aoi_wgs = shape(spec.aoi_geojson)
    if not aoi_wgs.is_valid:
        raise ValueError("AOI geometry is invalid")

    min_lng, min_lat, max_lng, max_lat = aoi_wgs.bounds
    jurisdiction = jurisdictions_for_bbox_wgs84(min_lng, min_lat, max_lng, max_lat)

    # Reproject AOI bounds to ITM for tiling.
    aoi_itm_geom = project_geom(aoi_wgs, WGS84, ITM)
    minx, miny, maxx, maxy = aoi_itm_geom.bounds
    aoi_itm = BBox(minx=minx, miny=miny, maxx=maxx, maxy=maxy, crs=ITM)

    area = bbox_area_km2(aoi_itm)
    if area > settings.max_aoi_km2:
        raise ValueError(
            f"AOI is {area:.1f} km² which exceeds the configured max of "
            f"{settings.max_aoi_km2} km². Increase ANOMALY_MAX_AOI_KM2 or pick a smaller AOI."
        )

    sources = enabled_sources(jurisdiction)
    run = _new_run(
        spec,
        status=RunStatus.PENDING,
        jurisdiction=jurisdiction,
        sources=list(sources.keys()),
        aoi_bbox_itm=[minx, miny, maxx, maxy],
        area_km2=area,
    )
    session.add(run)
    session.commit()
    session.refresh(run)

    # Tile.
    footprints = tile_aoi(aoi_itm)
    run.tile_count = len(footprints)
    session.add(run)
    session.commit()

    # Fetch + prefilter + (if survives) schedule analyser task.
    analyser = get_analyser(spec.analyser_name)
    rgb_source = sources.get("rgb") or sources.get("rgb_ni")
    hs_source = sources.get("hillshade")
    lrm_source = sources.get("lrm")
    smr_source = sources.get("smr") or sources.get("her")

    sem = asyncio.Semaphore(4)

    async def process(tile_idx: int, footprint) -> None:
        async with sem:
            tile_bbox = footprint.bbox_itm
            # Skip tiles that don't actually intersect the polygon (the AOI may
            # be non-rectangular even though we tiled its bbox).
            if not aoi_itm_geom.intersects(box(*tile_bbox.as_tuple())):
                return

            rgb = await rgb_source.fetch_bbox_image(tile_bbox, settings.rgb_tile_px) if rgb_source else None
            hs = await hs_source.fetch_bbox_image(tile_bbox, settings.rgb_tile_px) if hs_source else None
            lrm = await lrm_source.fetch_bbox_image(tile_bbox, settings.rgb_tile_px) if lrm_source else None

            pre = prefilter_tile(rgb, hs, lrm, allow_urban=spec.allow_urban)

            nearby_smr: list[dict] = []
            if smr_source:
                features = await smr_source.fetch_bbox_features(tile_bbox)
                nearby_smr = [f["properties"] for f in features]

            ts = TileStack(
                id=uuid.uuid4().hex[:12],
                run_id=run.id,
                bbox_itm=list(tile_bbox.as_tuple()),
                rgb_path=str(rgb) if rgb else None,
                hillshade_path=str(hs) if hs else None,
                lrm_path=str(lrm) if lrm else None,
                prefilter_score=pre.score,
                prefilter_reasons=pre.reasons,
                skipped=pre.skip,
                skip_reason=pre.skip_reason,
                status="skipped" if pre.skip else "pending",
            )

            if not pre.skip:
                ctx = TileContext(
                    tile_stack_id=ts.id,
                    run_id=run.id,
                    bbox_itm=list(tile_bbox.as_tuple()),
                    tile_px=settings.rgb_tile_px,
                    jurisdiction=jurisdiction,
                    nearby_smr=nearby_smr,
                )
                analysis = await analyser.analyse_tile(rgb, hs, lrm, ctx)
                # ClaudeCodeAnalyser returns an empty stub now and the real result
                # arrives via the ingester; other analysers return inline results
                # which the ingester writes into the DB directly. To keep one path,
                # we write a result file even for inline analysers so the ingester
                # is the only thing that touches Finding rows.
                if analyser.name != "claude_code" and analysis.anomalies:
                    _write_inline_result(run.id, ts.id, analysis)
                ts.task_file = f"{ts.id}.json"  # convenient pointer
            session.add(ts)

    await asyncio.gather(*[process(i, fp) for i, fp in enumerate(footprints)])
    session.commit()
    session.refresh(run)
    return run


def _new_run(
    spec: RunSpec,
    *,
    status: RunStatus,
    jurisdiction: str,
    sources: list[str],
    aoi_bbox_itm: list[float],
    area_km2: float,
    refusal: str | None = None,
) -> Run:
    return Run(
        id=uuid.uuid4().hex[:12],
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
        label=spec.label,
        notes=spec.notes,
        aoi_geojson=spec.aoi_geojson,
        aoi_bbox_itm=aoi_bbox_itm,
        area_km2=area_km2,
        jurisdiction=jurisdiction,
        sources=sources,
        analyser=spec.analyser_name or settings.analyser,
        status=status,
        refusal_reason=refusal,
    )


def _write_inline_result(run_id: str, tile_stack_id: str, analysis) -> None:
    """For inline analysers (api, local), write the result to completed/ so the
    ingester is the single path that creates Finding rows."""
    import json

    from anomaly.analyser.claude_code import task_dirs_for

    dirs = task_dirs_for(run_id)
    payload = {
        "task_id": tile_stack_id,
        "tile_stack_id": tile_stack_id,
        "analyser": analysis.analyser,
        "anomalies": [a.model_dump() for a in analysis.anomalies],
        "tile_summary": analysis.tile_summary,
    }
    (dirs["completed"] / f"{tile_stack_id}.json").write_text(json.dumps(payload))

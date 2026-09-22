"""Run CRUD endpoints + SSE progress stream."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlmodel import Session, select
from sse_starlette.sse import EventSourceResponse

from anomaly.db import get_session
from anomaly.db.models import Run, RunStatus, TileStack
from anomaly.pipeline.aggregator import aggregate_run
from anomaly.pipeline.ingest import apply_smr_matches, ingest_completed_results
from anomaly.pipeline.runner import RunSpec, start_run

router = APIRouter()


class CreateRunRequest(BaseModel):
    label: str = Field(min_length=1, max_length=120)
    notes: str = ""
    aoi_geojson: dict
    allow_urban: bool = False
    analyser: str | None = None  # override settings.analyser


class RunListItem(BaseModel):
    id: str
    label: str
    status: str
    jurisdiction: str
    tile_count: int
    completed_count: int
    finding_count: int
    area_km2: float
    created_at: str
    analyser: str


@router.post("/runs", response_model=RunListItem)
async def create_run(req: CreateRunRequest, session: Session = Depends(get_session)) -> RunListItem:
    try:
        run = await start_run(
            session,
            RunSpec(
                label=req.label,
                aoi_geojson=req.aoi_geojson,
                notes=req.notes,
                allow_urban=req.allow_urban,
                analyser_name=req.analyser,
            ),
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    return _as_list_item(run)


@router.get("/runs", response_model=list[RunListItem])
async def list_runs(session: Session = Depends(get_session)) -> list[RunListItem]:
    rows = session.exec(select(Run).order_by(Run.created_at.desc())).all()
    return [_as_list_item(r) for r in rows]


@router.get("/runs/{run_id}")
async def get_run(run_id: str, session: Session = Depends(get_session)) -> dict:
    run = session.get(Run, run_id)
    if run is None:
        raise HTTPException(404, "run not found")
    tile_stacks = session.exec(select(TileStack).where(TileStack.run_id == run_id)).all()
    return {
        **_as_list_item(run).model_dump(),
        "notes": run.notes,
        "aoi_geojson": run.aoi_geojson,
        "aoi_bbox_itm": run.aoi_bbox_itm,
        "sources": run.sources,
        "refusal_reason": run.refusal_reason,
        "tile_stacks": [
            {
                "id": t.id,
                "bbox_itm": t.bbox_itm,
                "prefilter_score": t.prefilter_score,
                "prefilter_reasons": t.prefilter_reasons,
                "skipped": t.skipped,
                "status": t.status,
                "rgb_path": _public_path(t.rgb_path),
                "hillshade_path": _public_path(t.hillshade_path),
                "lrm_path": _public_path(t.lrm_path),
            }
            for t in tile_stacks
        ],
    }


@router.post("/runs/{run_id}/ingest")
async def trigger_ingest(run_id: str, session: Session = Depends(get_session)) -> dict:
    """Manually drain completed/ and run aggregation. Useful from the UI 'refresh' button."""
    result = await ingest_completed_results(session, run_id)
    await apply_smr_matches(session, run_id)
    # Re-fetch session-bound run for status update.
    run = session.get(Run, run_id)
    if run is not None and run.status == RunStatus.AGGREGATING:
        survivors = aggregate_run(session, run_id)
        run.status = RunStatus.COMPLETE
        run.finding_count = survivors
        session.add(run)
        session.commit()
    return {
        "new_findings": result.new_findings,
        "completed_tile_stacks": result.completed_tile_stacks,
        "status": run.status.value if run else "unknown",
        "finding_count": run.finding_count if run else 0,
    }


@router.get("/runs/{run_id}/stream")
async def stream_run(run_id: str) -> EventSourceResponse:
    """SSE stream of progress events.

    Lightweight: polls the DB every second and emits diffs. Real-time enough
    for the UI to feel live, simple enough to need no message broker."""

    async def gen():
        last_completed = -1
        last_findings = -1
        last_status: str | None = None
        # tight bounded loop; close when status reaches a terminal state.
        for _ in range(60 * 60 * 6):  # ~6 hours of seconds; client will normally close first
            with next(get_session()) as session:
                run = session.get(Run, run_id)
                if run is None:
                    yield {"event": "error", "data": json.dumps({"message": "unknown run"})}
                    return
                if (
                    run.completed_count != last_completed
                    or run.finding_count != last_findings
                    or run.status.value != last_status
                ):
                    yield {
                        "event": "progress",
                        "data": json.dumps({
                            "status": run.status.value,
                            "tile_count": run.tile_count,
                            "completed_count": run.completed_count,
                            "finding_count": run.finding_count,
                        }),
                    }
                    last_completed = run.completed_count
                    last_findings = run.finding_count
                    last_status = run.status.value
                if run.status in (RunStatus.COMPLETE, RunStatus.FAILED, RunStatus.REFUSED):
                    return
            await asyncio.sleep(1.0)

    return EventSourceResponse(gen())


def _as_list_item(r: Run) -> RunListItem:
    return RunListItem(
        id=r.id,
        label=r.label,
        status=r.status.value,
        jurisdiction=r.jurisdiction,
        tile_count=r.tile_count,
        completed_count=r.completed_count,
        finding_count=r.finding_count,
        area_km2=round(r.area_km2, 3),
        created_at=r.created_at.isoformat(),
        analyser=r.analyser,
    )


def _public_path(path: str | None) -> str | None:
    """Translate local cache paths to /cache/ URLs the UI can fetch."""
    if not path:
        return None
    from anomaly.settings import settings as s
    try:
        rel = str(Path(path).resolve().relative_to(s.cache_dir.resolve()))
        return f"/cache/{rel}"
    except Exception:
        return None



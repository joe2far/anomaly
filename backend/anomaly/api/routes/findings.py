"""Finding list + detail endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select

from anomaly.db import get_session
from anomaly.db.models import Finding, TileStack

router = APIRouter()


@router.get("/runs/{run_id}/findings")
async def list_findings(
    run_id: str,
    category: str | None = Query(None),
    min_score: float = Query(0.0, ge=0, le=1),
    smr_match: str | None = Query(None, description="'matched', 'novel', or None"),
    only_unreviewed: bool = False,
    session: Session = Depends(get_session),
) -> list[dict]:
    stmt = select(Finding).where(Finding.run_id == run_id)
    if category:
        stmt = stmt.where(Finding.category == category)
    if min_score > 0:
        stmt = stmt.where(Finding.score >= min_score)
    if smr_match == "matched":
        stmt = stmt.where(Finding.smr_match_classid.is_not(None))
    elif smr_match == "novel":
        stmt = stmt.where(Finding.smr_match_classid.is_(None))
    if only_unreviewed:
        stmt = stmt.where(Finding.reviewed.is_(False))

    rows = session.exec(stmt.order_by(Finding.score.desc())).all()
    return [_serialise(f) for f in rows]


@router.get("/findings/{finding_id}")
async def get_finding(finding_id: str, session: Session = Depends(get_session)) -> dict:
    f = session.get(Finding, finding_id)
    if f is None:
        raise HTTPException(404, "finding not found")
    ts = session.get(TileStack, f.tile_stack_id)
    return {
        **_serialise(f),
        "tile_stack": {
            "id": ts.id if ts else None,
            "bbox_itm": ts.bbox_itm if ts else None,
            "rgb_path": ts.rgb_path if ts else None,
            "hillshade_path": ts.hillshade_path if ts else None,
            "lrm_path": ts.lrm_path if ts else None,
            "prefilter_score": ts.prefilter_score if ts else None,
        },
    }


def _serialise(f: Finding) -> dict:
    return {
        "id": f.id,
        "run_id": f.run_id,
        "tile_stack_id": f.tile_stack_id,
        "category": f.category,
        "confidence": f.confidence,
        "description": f.description,
        "reasoning": f.reasoning,
        "best_evidence": f.best_evidence,
        "centroid_lat": f.centroid_lat,
        "centroid_lng": f.centroid_lng,
        "bbox_itm": f.bbox_itm,
        "bbox_in_tile": f.bbox_in_tile,
        "townland": f.townland,
        "county": f.county,
        "smr_match_classid": f.smr_match_classid,
        "smr_match_classification": f.smr_match_classification,
        "smr_match_distance_m": f.smr_match_distance_m,
        "score": f.score,
        "score_breakdown": f.score_breakdown,
        "merged_count": f.merged_count,
        "reviewed": f.reviewed,
    }

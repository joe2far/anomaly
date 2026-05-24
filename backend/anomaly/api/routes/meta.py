"""Meta endpoints: health, attribution, settings echo."""

from __future__ import annotations

from fastapi import APIRouter

from anomaly.datasources.registry import source_for
from anomaly.settings import settings

router = APIRouter()


@router.get("/health")
async def health() -> dict:
    return {"status": "ok", "version": "0.1.0", "analyser": settings.analyser}


@router.get("/attribution")
async def attribution() -> dict:
    """Per-source licence and attribution text, for surfacing in the UI footer
    and in exports."""
    names = [
        "tailte_orthophoto",
        "gsi_lidar_hillshade",
        "gsi_lidar_lrm",
        "osi_historic_6inch",
        "smr_nms",
        "lps_aerial_ni",
        "her_ni",
    ]
    out = []
    for n in names:
        src = source_for(n)
        if src is None:
            continue
        out.append({
            "name": src.name,
            "licence": src.licence,
            "licence_url": src.licence_url,
            "attribution": src.attribution,
            "coverage": src.coverage,
            "data_type": src.data_type,
        })
    return {"sources": out}


@router.get("/settings")
async def settings_echo() -> dict:
    """Echo non-secret runtime settings for the frontend to display."""
    return {
        "analyser": settings.analyser,
        "max_aoi_km2": settings.max_aoi_km2,
        "rgb_tile_px": settings.rgb_tile_px,
        "dedup_radius_m": settings.dedup_radius_m,
        "smr_match_radius_m": settings.smr_match_radius_m,
    }

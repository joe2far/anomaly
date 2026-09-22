"""Aggregation, deduplication, and ranking of findings.

Two passes:
1. `cluster_findings` — DBSCAN over (lat, lng) projected to ITM, radius
   ~settings.dedup_radius_m. Same cluster_id means we'll merge them.
2. `rank_findings` — compute a `score` per finding:
       confidence × interestingness(category) × rarity × novelty
   where:
     - interestingness: per-category weights from category map
     - rarity: 1/sqrt(cluster_size_in_neighbourhood) ish, lower for busy areas
     - novelty: +0.25 if not within smr_match_radius_m of an SMR record
"""

from __future__ import annotations

import math
import uuid
from collections.abc import Iterable

from shapely.geometry import Point
from sqlmodel import Session, select

from anomaly.db.models import Finding, Run
from anomaly.geo.crs import WGS84, project_geom
from anomaly.settings import settings

CATEGORY_WEIGHTS: dict[str, float] = {
    "ringfort": 1.0,
    "rath": 1.0,
    "cashel": 1.0,
    "enclosure": 0.95,
    "fulacht_fiadh": 0.95,
    "barrow": 0.95,
    "mound": 0.9,
    "earthwork": 0.9,
    "field_system": 0.5,
    "lazy_beds": 0.5,
    "vegetation_mark": 0.85,
    "parchmark": 0.85,
    "cropmark": 0.85,
    "geometric_anomaly": 0.8,
    "structure": 0.7,
    "souterrain": 0.85,
    "ground_impression": 0.75,
    "dumping": 0.4,
    "geological": 0.6,
    "other": 0.5,
}


def _category_weight(category: str) -> float:
    return CATEGORY_WEIGHTS.get(category.lower().replace(" ", "_"), 0.5)


def cluster_findings(findings: list[Finding], radius_m: float | None = None) -> dict[str, str]:
    """Single-pass union-find-like clustering by ITM distance.

    Returns a mapping from finding.id → cluster_id. Findings within `radius_m`
    of each other share a cluster id.
    """
    radius = radius_m if radius_m is not None else settings.dedup_radius_m

    # Project all to ITM once.
    pts: list[tuple[str, Point]] = []
    for f in findings:
        p_itm = project_geom(Point(f.centroid_lng, f.centroid_lat), WGS84, "EPSG:2157")
        assert isinstance(p_itm, Point)
        pts.append((f.id, p_itm))

    # Naive O(n^2) clustering is fine for typical run sizes (hundreds of findings).
    cluster_of: dict[str, str] = {}
    for i, (fid_i, pt_i) in enumerate(pts):
        if fid_i in cluster_of:
            continue
        cid = uuid.uuid4().hex[:10]
        cluster_of[fid_i] = cid
        for j in range(i + 1, len(pts)):
            fid_j, pt_j = pts[j]
            if fid_j in cluster_of:
                continue
            if pt_i.distance(pt_j) <= radius:
                cluster_of[fid_j] = cid
    return cluster_of


def rank_findings(findings: Iterable[Finding]) -> list[Finding]:
    """Compute and assign `score` and `score_breakdown` on each finding in place.

    Returns the same list sorted descending by score.
    """
    findings = list(findings)

    # Rarity: count cluster sizes
    cluster_sizes: dict[str, int] = {}
    for f in findings:
        if f.cluster_id:
            cluster_sizes[f.cluster_id] = cluster_sizes.get(f.cluster_id, 0) + 1

    for f in findings:
        c_weight = _category_weight(f.category)
        size = cluster_sizes.get(f.cluster_id or "", 1) if f.cluster_id else 1
        rarity = 1.0 / math.sqrt(size)
        novelty = 1.0 if f.smr_match_classid is None else 0.6
        # multi-modal bonus: if `best_evidence` is "combined" it's seen across layers
        modal_bonus = 1.1 if f.best_evidence == "combined" else 1.0
        score = f.confidence * c_weight * rarity * novelty * modal_bonus
        f.score = round(score, 4)
        f.score_breakdown = {
            "confidence": f.confidence,
            "category_weight": c_weight,
            "rarity": round(rarity, 3),
            "novelty": novelty,
            "modal_bonus": modal_bonus,
        }
    findings.sort(key=lambda x: x.score, reverse=True)
    return findings


def aggregate_run(session: Session, run_id: str) -> int:
    """Cluster, dedupe, rank all findings for a run. Returns the number of findings
    after merging."""
    findings = list(session.exec(select(Finding).where(Finding.run_id == run_id)).all())
    if not findings:
        return 0

    cluster_of = cluster_findings(findings)

    # Group by cluster, keep the highest-confidence representative, sum merged_count.
    by_cluster: dict[str, list[Finding]] = {}
    for f in findings:
        f.cluster_id = cluster_of[f.id]
        by_cluster.setdefault(f.cluster_id, []).append(f)

    survivors: list[Finding] = []
    for _cluster_id, group in by_cluster.items():
        group.sort(key=lambda x: x.confidence, reverse=True)
        keeper, dropped = group[0], group[1:]
        keeper.merged_count = len(group)
        # combine reasoning lines
        if dropped:
            keeper.reasoning = (
                keeper.reasoning
                + "\n\n[merged with "
                + str(len(dropped))
                + " nearby finding(s)]"
            )
        for d in dropped:
            session.delete(d)
        survivors.append(keeper)

    rank_findings(survivors)
    for f in survivors:
        session.add(f)

    run = session.get(Run, run_id)
    if run is not None:
        run.finding_count = len(survivors)
        session.add(run)
    session.commit()
    return len(survivors)

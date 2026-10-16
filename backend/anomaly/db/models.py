"""Persistence schema.

Keep this file boring and explicit. Findings table is the hot path so it stays
denormalised: storing redundant bbox / WGS84 lat-lng columns so list views don't
need joins or reprojection on every request.

NOTE: do NOT add `from __future__ import annotations` here — SQLModel needs to
introspect the relationship annotations at runtime, which only works when they
are real types rather than strings.
"""

from datetime import UTC, datetime
from enum import Enum

from sqlmodel import JSON, Column, Field, Relationship, SQLModel


def utcnow() -> datetime:
    """Naive UTC timestamp (same value as the deprecated datetime.utcnow())."""
    return datetime.now(UTC).replace(tzinfo=None)


class RunStatus(str, Enum):
    PENDING = "pending"          # tiled, prefiltered, tasks written, awaiting worker
    RUNNING = "running"          # worker has picked up at least one task
    AGGREGATING = "aggregating"  # all tasks done, pipeline is dedup/ranking
    COMPLETE = "complete"
    FAILED = "failed"
    REFUSED = "refused"          # out-of-scope content blocked


class Verdict(str, Enum):
    INTERESTING = "interesting"
    NOISE = "noise"
    MAYBE = "maybe"


class Run(SQLModel, table=True):
    id: str = Field(primary_key=True)  # uuid-like
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)

    label: str
    notes: str = ""

    # AOI stored both in ITM (working CRS) and WGS84 (display + portability)
    aoi_geojson: dict = Field(sa_column=Column(JSON))  # WGS84 GeoJSON Polygon
    aoi_bbox_itm: list[float] = Field(sa_column=Column(JSON))  # [minx,miny,maxx,maxy]
    area_km2: float

    jurisdiction: str  # 'ROI' | 'NI' | 'all_ireland'
    sources: list[str] = Field(sa_column=Column(JSON))  # which IrishDataSources used
    analyser: str

    status: RunStatus = Field(default=RunStatus.PENDING)
    refusal_reason: str | None = None

    tile_count: int = 0
    completed_count: int = 0
    finding_count: int = 0

    tile_stacks: list["TileStack"] = Relationship(back_populates="run")
    findings: list["Finding"] = Relationship(back_populates="run")


class TileStack(SQLModel, table=True):
    """A spatially-coherent group of co-located tiles (RGB + hillshade + LRM)."""

    id: str = Field(primary_key=True)
    run_id: str = Field(foreign_key="run.id", index=True)

    # Tile bbox in ITM. Web Mercator (display) bbox is derived on demand.
    bbox_itm: list[float] = Field(sa_column=Column(JSON))

    # Paths (relative to data_dir) of each layer image. Nulls allowed when a source
    # didn't cover this tile (e.g. NI LiDAR gaps).
    rgb_path: str | None = None
    hillshade_path: str | None = None
    lrm_path: str | None = None

    prefilter_score: float = 0.0
    prefilter_reasons: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    skipped: bool = False
    skip_reason: str | None = None

    status: str = "pending"  # pending | analysing | done | failed
    task_file: str | None = None  # filename in pending/ when written
    result_file: str | None = None  # filename in completed/ when ingested

    run: Run = Relationship(back_populates="tile_stacks")
    findings: list["Finding"] = Relationship(back_populates="tile_stack")


class Finding(SQLModel, table=True):
    id: str = Field(primary_key=True)
    run_id: str = Field(foreign_key="run.id", index=True)
    tile_stack_id: str = Field(foreign_key="tilestack.id", index=True)
    created_at: datetime = Field(default_factory=utcnow)

    category: str
    confidence: float  # 0..1 from analyser
    description: str
    reasoning: str = ""
    best_evidence: str = "rgb"  # rgb | hillshade | lrm | combined

    # Bounding box in the analyser-local tile coords (pixels) — kept for replay
    bbox_in_tile: list[int] = Field(sa_column=Column(JSON))
    # Bounding box projected back to ITM (metres)
    bbox_itm: list[float] = Field(sa_column=Column(JSON))
    # Centroid in WGS84 for display
    centroid_lat: float
    centroid_lng: float

    # Townland / county from OSi reverse-lookup (filled when available)
    townland: str | None = None
    county: str | None = None

    # SMR cross-check
    smr_match_classid: str | None = None
    smr_match_classification: str | None = None
    smr_match_distance_m: float | None = None

    # Final ranked score
    score: float = 0.0
    score_breakdown: dict = Field(default_factory=dict, sa_column=Column(JSON))

    # Deduplication group — findings with the same cluster_id were merged.
    cluster_id: str | None = Field(default=None, index=True)
    merged_count: int = 1

    reviewed: bool = False

    run: Run = Relationship(back_populates="findings")
    tile_stack: TileStack = Relationship(back_populates="findings")
    feedback: list["Feedback"] = Relationship(back_populates="finding")


class Feedback(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    finding_id: str = Field(foreign_key="finding.id", index=True)
    created_at: datetime = Field(default_factory=utcnow)
    verdict: Verdict
    note: str = ""

    finding: Finding = Relationship(back_populates="feedback")

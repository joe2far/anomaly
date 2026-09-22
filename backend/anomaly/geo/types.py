"""Shared geographic value types.

We keep these as plain Pydantic models rather than tuples so callers can't accidentally
swap lat/lng order — a very common source of geospatial bugs.
"""

from __future__ import annotations

from pydantic import BaseModel, Field, model_validator


class LatLng(BaseModel):
    """A WGS84 coordinate. Ireland spans roughly 51.4–55.4N, -10.6 to -5.4E."""

    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class BBox(BaseModel):
    """A bounding box. CRS is whatever the caller is working in — by convention the
    pipeline uses EPSG:2157 (ITM) for analysis and EPSG:3857 for display."""

    minx: float
    miny: float
    maxx: float
    maxy: float
    crs: str = "EPSG:2157"

    @model_validator(mode="after")
    def _ordered(self) -> BBox:
        if self.minx >= self.maxx or self.miny >= self.maxy:
            raise ValueError(
                f"BBox must have minx<maxx and miny<maxy; got {self.minx},{self.miny} "
                f"{self.maxx},{self.maxy}"
            )
        return self

    @property
    def width(self) -> float:
        return self.maxx - self.minx

    @property
    def height(self) -> float:
        return self.maxy - self.miny

    def as_tuple(self) -> tuple[float, float, float, float]:
        return (self.minx, self.miny, self.maxx, self.maxy)

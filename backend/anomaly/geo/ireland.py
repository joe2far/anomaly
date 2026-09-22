"""Island-of-Ireland gating and ROI/NI jurisdiction detection.

Two coarse polygons:
- `_IRELAND_HULL` — convex-ish outline of the island, used to reject AOIs that
  fall in Britain, the Atlantic, or further afield. Generous on coastlines so we
  don't false-reject AOIs that brush the shore.
- `_NI_BBOX` — a generous bounding box of Northern Ireland, used to pick which
  jurisdiction's data sources to consult. AOIs straddling the border return
  `"all_ireland"` so both stacks get queried.

The hull is intentionally hand-coded rather than loaded from a shapefile so the
package has no shapefile dependency for a one-bit decision.
"""

from __future__ import annotations

from typing import Literal

from shapely.geometry import Point, Polygon, box

# Coarse island outline in WGS84 (lng, lat). Walks roughly clockwise from Malin Head.
_IRELAND_HULL = Polygon(
    [
        (-7.4, 55.45),   # Malin Head
        (-6.0, 55.30),   # Fair Head
        (-5.40, 54.65),  # Ards
        (-5.45, 54.05),  # Mournes coast
        (-6.05, 53.50),  # Dublin
        (-6.05, 52.95),  # Wicklow
        (-6.20, 52.20),  # Wexford
        (-7.50, 51.45),  # Cork harbour mouth
        (-9.60, 51.40),  # Mizen / Bantry approach
        (-10.65, 51.85), # Dingle peninsula tip
        (-10.45, 52.55), # Kerry head
        (-10.05, 53.30), # Slyne head, Connemara
        (-10.30, 54.30), # Mayo cliffs
        (-9.40, 55.10),  # Donegal Bay coast
        (-8.30, 55.30),  # Inishowen approach
        (-7.40, 55.45),  # back to Malin
    ]
)

_NI_BBOX = box(-8.20, 53.95, -5.30, 55.35)  # generous; includes south Armagh/Fermanagh

Jurisdiction = Literal["ROI", "NI", "all_ireland"]


def is_in_ireland(lng: float, lat: float) -> bool:
    return _IRELAND_HULL.contains(Point(lng, lat))


def jurisdiction_of(lng: float, lat: float) -> Jurisdiction:
    """Pointwise jurisdiction. For AOIs spanning the border use `jurisdictions_for_bbox`."""
    if not is_in_ireland(lng, lat):
        raise ValueError(f"Point ({lat:.4f}, {lng:.4f}) is outside the island of Ireland")
    return "NI" if _NI_BBOX.contains(Point(lng, lat)) else "ROI"


def jurisdictions_for_bbox_wgs84(
    min_lng: float, min_lat: float, max_lng: float, max_lat: float
) -> Jurisdiction:
    """Returns 'all_ireland' if the bbox straddles the NI box edge, else the side it's on."""
    bbox = box(min_lng, min_lat, max_lng, max_lat)
    if not _IRELAND_HULL.intersects(bbox):
        raise ValueError("Bounding box does not intersect the island of Ireland")
    intersects_ni = _NI_BBOX.intersects(bbox)
    contained_in_ni = _NI_BBOX.contains(bbox)
    if contained_in_ni:
        return "NI"
    if not intersects_ni:
        return "ROI"
    return "all_ireland"

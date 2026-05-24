"""Picks which IrishDataSources to consult for a given AOI."""

from __future__ import annotations

from anomaly.datasources.base import IrishDataSource, Jurisdiction
from anomaly.datasources.gsi_lidar import GSILiDARDTM
from anomaly.datasources.her_ni import HERNorthernIreland
from anomaly.datasources.lps_aerial import LPSAerialNorthernIreland
from anomaly.datasources.osi_historic import OSiHistoric6Inch
from anomaly.datasources.smr_nms import SMRMonuments
from anomaly.datasources.tailte_orthophoto import TailteOrthophoto


def enabled_sources(jurisdiction: Jurisdiction) -> dict[str, IrishDataSource]:
    """Return the data sources we'll consult for a run in the given jurisdiction.

    Keys are stable identifiers used in the run record. The pipeline treats
    raster sources (orthophoto + LiDAR derivatives + historic map) as inputs to
    the analyser, and vector sources as overlays / cross-check inputs.
    """
    sources: dict[str, IrishDataSource] = {}

    if jurisdiction in ("ROI", "all_ireland"):
        sources["rgb"] = TailteOrthophoto()
        sources["hillshade"] = GSILiDARDTM(product="hillshade")
        sources["lrm"] = GSILiDARDTM(product="lrm")
        sources["historic"] = OSiHistoric6Inch()
        sources["smr"] = SMRMonuments()

    if jurisdiction in ("NI", "all_ireland"):
        # Northern Ireland uses LPS aerial as the RGB layer. When the AOI straddles
        # the border we keep Tailte for the ROI side and rely on the pipeline to
        # pick the right source per tile (TODO: per-tile jurisdiction).
        sources.setdefault("rgb_ni", LPSAerialNorthernIreland())
        sources.setdefault("her", HERNorthernIreland())

    return sources


def source_for(name: str) -> IrishDataSource | None:
    """Lookup a source by stable name. Useful for endpoints that re-fetch by name."""
    table = {
        "tailte_orthophoto": TailteOrthophoto(),
        "gsi_lidar_hillshade": GSILiDARDTM(product="hillshade"),
        "gsi_lidar_lrm": GSILiDARDTM(product="lrm"),
        "gsi_lidar_dtm": GSILiDARDTM(product="dtm"),
        "osi_historic_6inch": OSiHistoric6Inch(),
        "smr_nms": SMRMonuments(),
        "lps_aerial_ni": LPSAerialNorthernIreland(),
        "her_ni": HERNorthernIreland(),
    }
    return table.get(name)

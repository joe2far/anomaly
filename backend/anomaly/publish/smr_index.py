"""Compact SMR reference index for scoring batches offline (CI included).

`data/reference/smr_index.csv.gz` holds four columns derived from the NMS SMR
(CC BY 4.0, © National Monuments Service, Government of Ireland):

    smrs, class, itm_e, itm_n

It is built from the full SMR GeoJSON (`anomaly fetch-smr` output, ~81 MB) with
`anomaly build-smr-index`. Records with no location (ITM 0,0) are dropped. SMR
ids keep the NMS form minus trailing dashes (``RO021-042017-`` →
``RO021-042017``), matching the rest of the code base.
"""

from __future__ import annotations

import csv
import gzip
import io
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from anomaly.publish import SMR_HIT_RADIUS_M, SMR_NEAR_RADIUS_M

INDEX_HEADER = ["smrs", "class", "itm_e", "itm_n"]
ATTRIBUTION = "© National Monuments Service, Government of Ireland (CC BY 4.0)"


@dataclass
class SMRIndex:
    ids: list[str]
    classes: list[str]
    x: np.ndarray
    y: np.ndarray

    def __len__(self) -> int:
        return len(self.ids)

    @classmethod
    def from_records(cls, records: list[tuple[str, str, float, float]]) -> SMRIndex:
        return cls(
            ids=[r[0] for r in records],
            classes=[r[1] for r in records],
            x=np.asarray([r[2] for r in records], dtype=np.float64),
            y=np.asarray([r[3] for r in records], dtype=np.float64),
        )

    @classmethod
    def load(cls, path: Path) -> SMRIndex:
        """Load a `.csv.gz` / `.csv` index or an SMR GeoJSON (full NMS schema)."""
        path = Path(path)
        if path.suffix in (".geojson", ".json"):
            return cls.from_records(records_from_geojson(path))
        opener = gzip.open if path.suffix == ".gz" else open
        with opener(path, "rt", newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        return cls.from_records(
            [(r["smrs"], r["class"], float(r["itm_e"]), float(r["itm_n"])) for r in rows]
        )

    def in_bbox(self, bbox: tuple[float, float, float, float] | list[float]) -> list[int]:
        """Indices of records inside [minx, maxx) × [miny, maxy) (half-open, so a
        record on a shared cell edge counts for exactly one cell)."""
        minx, miny, maxx, maxy = bbox
        mask = (self.x >= minx) & (self.x < maxx) & (self.y >= miny) & (self.y < maxy)
        return [int(i) for i in np.flatnonzero(mask)]

    def nearest(self, e: float, n: float, max_distance_m: float) -> dict | None:
        if not self.ids:
            return None
        d = np.hypot(self.x - e, self.y - n)
        i = int(np.argmin(d))
        if float(d[i]) > max_distance_m:
            return None
        return {
            "smrs": self.ids[i],
            "monument_class": self.classes[i],
            "distance_m": round(float(d[i]), 1),
        }


def clean_smrs(raw: str) -> str:
    return str(raw).strip().rstrip("-")


def records_from_geojson(path: Path) -> list[tuple[str, str, float, float]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    out: list[tuple[str, str, float, float]] = []
    seen: set[tuple[str, int, int]] = set()
    for f in data.get("features", []):
        p = f.get("properties") or {}
        e, n = p.get("ITM_E"), p.get("ITM_N")
        smrs = p.get("SMRS") or p.get("classid")
        if not smrs or not e or not n:
            continue
        key = (clean_smrs(smrs), int(e), int(n))
        if key in seen:
            continue
        seen.add(key)
        out.append((key[0], str(p.get("MONUMENT_CLASS") or p.get("classification") or ""),
                    float(e), float(n)))
    out.sort(key=lambda r: r[0])
    return out


def write_index(records: list[tuple[str, str, float, float]], out: Path) -> None:
    """Write a deterministic gzip CSV (mtime 0 so rebuilding is byte-identical)."""
    out.parent.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(INDEX_HEADER)
    for smrs, cls_, e, n in records:
        w.writerow([smrs, cls_, _num(e), _num(n)])
    raw = buf.getvalue().encode("utf-8")
    with open(out, "wb") as fh, gzip.GzipFile(filename="", mode="wb", fileobj=fh, mtime=0) as gz:
        gz.write(raw)


def _num(v: float) -> str:
    return str(int(v)) if float(v).is_integer() else repr(float(v))


def recall(
    index: SMRIndex,
    cells_bboxes: list[tuple[float, float, float, float]],
    candidates_itm: list[tuple[float, float]],
) -> dict:
    """SMR recall for an area made of grid cells: share of SMR records inside
    the cells with a candidate centre within 50 m and within 60 m."""
    rec_idx: list[int] = []
    for b in cells_bboxes:
        rec_idx.extend(index.in_bbox(b))
    rec_idx = sorted(set(rec_idx))
    cx = np.asarray([c[0] for c in candidates_itm], dtype=np.float64)
    cy = np.asarray([c[1] for c in candidates_itm], dtype=np.float64)
    per_record = []
    raw: list[float] = []
    for i in rec_idx:
        if len(cx):
            d = np.hypot(cx - index.x[i], cy - index.y[i])
            j = int(np.argmin(d))
            dist = float(d[j])
        else:
            j, dist = -1, float("inf")
        raw.append(dist)
        per_record.append({
            "smrs": index.ids[i],
            "monument_class": index.classes[i],
            "nearest_candidate_index": j if j >= 0 else None,
            "distance_m": round(dist, 1) if dist != float("inf") else None,
        })
    n = len(per_record)
    hits50 = sum(1 for d in raw if d <= SMR_HIT_RADIUS_M)
    hits60 = sum(1 for d in raw if d <= SMR_NEAR_RADIUS_M)
    return {
        "smr_records": n,
        "within_50m": hits50,
        "within_60m": hits60,
        "recall_50m": round(hits50 / n, 4) if n else None,
        "recall_60m": round(hits60 / n, 4) if n else None,
        "records": per_record,
    }

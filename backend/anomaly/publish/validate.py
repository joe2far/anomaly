"""Validate the committed data under `data/` (run in CI on every push and PR).

    uv run anomaly validate-data [--data-dir ../data] [--summary "$GITHUB_STEP_SUMMARY"]

Checks: JSON Schema for the manifest and every batch; cells on the 1 km ITM
grid and on the island of Ireland (same hull as `anomaly.geo.ireland`); batch
bbox = envelope of its cells; candidate points inside the batch cells and
consistent between WGS84 and ITM; unique candidate ids across the repo; no
duplicate candidates; no grid cell in two batches; manifest consistent with the
batch files; queue.csv consistent with the batches; no email addresses. It also
scores SMR recall for each batch area against the committed SMR index and
writes a markdown table for reviewers.
"""

from __future__ import annotations

import csv
import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

from anomaly.geo.crs import itm_to_wgs84
from anomaly.publish import SMR_NEAR_RADIUS_M
from anomaly.publish.export_batch import QUEUE_HEADER, manifest_entry
from anomaly.publish.grid import (
    GRID_TOLERANCE_M,
    bbox_itm_to_wgs84,
    cell_island_status,
    cells_envelope,
    parse_cell_id,
)
from anomaly.publish.schema_check import load_schema, validate
from anomaly.publish.smr_index import SMRIndex, recall

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
QUEUE_STATUSES = {"available", "analysed"}
POINT_ITM_TOLERANCE_M = 2.0   # WGS84 point vs itm_e/itm_n (CSV exports are rounded to 1 m)
DUPLICATE_RADIUS_M = 1.0


@dataclass
class BatchScore:
    id: str
    area_name: str
    cells: list[str]
    contributor: str
    analysis_date: str
    candidates: int
    smr_matched: int
    smr_records: int | None = None
    within_50m: int | None = None
    within_60m: int | None = None
    recall_50m: float | None = None
    recall_60m: float | None = None
    records: list[dict] = field(default_factory=list)


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    scores: list[BatchScore] = field(default_factory=list)
    smr_index_records: int | None = None

    @property
    def ok(self) -> bool:
        return not self.errors

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)


def _walk_strings(obj, path=""):
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from _walk_strings(v, f"{path}/{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _walk_strings(v, f"{path}/{i}")


def _check_no_emails(rep: Report, label: str, obj) -> None:
    for p, s in _walk_strings(obj):
        if EMAIL_RE.search(s):
            rep.error(f"{label}{p}: contains an email address; publish a GitHub handle or name only")


def _close(a, b, tol: float) -> bool:
    return all(abs(float(x) - float(y)) <= tol for x, y in zip(a, b, strict=True))


def check_batch(
    rep: Report,
    batch: dict,
    file_stem: str,
    batch_schema: dict,
    smr_index: SMRIndex | None,
) -> None:
    label = f"batches/{file_stem}.geojson"
    for e in validate(batch, batch_schema):
        rep.error(f"{label}: schema: {e}")
    if rep.errors and any(e.startswith(f"{label}: schema") for e in rep.errors):
        return  # structural problems; the remaining checks would just cascade
    _check_no_emails(rep, label, batch)

    b = batch["batch"]
    bid = b["id"]
    if bid != file_stem:
        rep.error(f"{label}: batch.id {bid!r} does not match the file name")

    # Grid cells
    cells = []
    for cid in b["cells"]:
        try:
            cell = parse_cell_id(cid)
        except ValueError as exc:
            rep.error(f"{label}: {exc}")
            continue
        cells.append(cell)
        status = cell_island_status(cell)
        if status == "outside":
            rep.error(f"{label}: cell {cid} is outside the island of Ireland")
        elif status == "coastal":
            rep.warn(f"{label}: cell {cid} is on the coast (only partly inside the island hull)")
    if not cells:
        return
    env = cells_envelope(cells)
    if any(float(v) % 1000 for v in b["bbox_itm"]):
        rep.error(f"{label}: bbox_itm {b['bbox_itm']} is not aligned to the 1 km grid")
    elif list(env) != [float(v) for v in b["bbox_itm"]]:
        rep.error(f"{label}: bbox_itm {b['bbox_itm']} is not the envelope of its cells {list(env)}")
    if not _close(b["bbox_wgs84"], bbox_itm_to_wgs84(env), 1e-6):
        rep.error(f"{label}: bbox_wgs84 does not match bbox_itm")
    aoi = (b.get("source_run") or {}).get("aoi_bbox_itm")
    if aoi and not _close(aoi, env, GRID_TOLERANCE_M):
        rep.warn(f"{label}: source run AOI {aoi} differs from the cells by more than {GRID_TOLERANCE_M} m")

    tile_ids = [t["id"] for t in b["tiles"]]
    if len(tile_ids) != len(set(tile_ids)):
        rep.error(f"{label}: duplicate tile ids")

    feats = batch["features"]
    if b["candidate_count"] != len(feats):
        rep.error(f"{label}: candidate_count {b['candidate_count']} != {len(feats)} features")

    seen_src: set[str] = set()
    pts: list[tuple[str, str, float, float]] = []
    matched = 0
    for f in feats:
        p = f["properties"]
        fid = p["id"]
        where = f"{label}: {fid}"
        if f["id"] != fid:
            rep.error(f"{where}: Feature.id {f['id']!r} != properties.id")
        if p["batch_id"] != bid or not fid.startswith(f"{bid}-C"):
            rep.error(f"{where}: id/batch_id must belong to batch {bid}")
        e, n = float(p["itm_e"]), float(p["itm_n"])
        if not any(c.contains_itm(e, n, GRID_TOLERANCE_M) for c in cells):
            rep.error(f"{where}: point ITM {e:.1f},{n:.1f} is outside the batch cells")
        lng, lat = f["geometry"]["coordinates"]
        elng, elat = itm_to_wgs84(e, n)
        # metres per degree at this latitude (good to well under a metre here)
        dx = (lng - elng) * 111_320 * math.cos(math.radians(lat))
        dy = (lat - elat) * 110_574
        if math.hypot(dx, dy) > POINT_ITM_TOLERANCE_M:
            rep.error(f"{where}: WGS84 point and itm_e/itm_n disagree by {math.hypot(dx, dy):.1f} m")
        if p.get("bbox_itm"):
            x0, y0, x1, y1 = p["bbox_itm"]
            if not (x0 <= x1 and y0 <= y1):
                rep.error(f"{where}: bbox_itm is not ordered")
        nearest = p["nearest_smr"]
        if p["smr_matched"] != (nearest is not None):
            rep.error(f"{where}: smr_matched must be true exactly when nearest_smr is set")
        if nearest is not None:
            matched += 1
        if smr_index is not None:
            want = smr_index.nearest(e, n, SMR_NEAR_RADIUS_M)
            got_id = nearest["smrs"] if nearest else None
            want_id = want["smrs"] if want else None
            if got_id != want_id:
                rep.warn(f"{where}: nearest_smr {got_id} differs from the SMR index ({want_id}); re-export to refresh")
        src = p.get("source_finding_id")
        if src:
            if src in seen_src:
                rep.error(f"{where}: duplicate source_finding_id {src}")
            seen_src.add(src)
        for oid, ocat, oe, on in pts:
            if ocat == p["category"] and math.hypot(oe - e, on - n) < DUPLICATE_RADIUS_M:
                rep.error(f"{where}: duplicate of {oid} (same category within {DUPLICATE_RADIUS_M} m)")
        pts.append((fid, p["category"], e, n))

    score = BatchScore(
        id=bid, area_name=b["area_name"], cells=list(b["cells"]), contributor=b["contributor"],
        analysis_date=b["analysis_date"], candidates=len(feats), smr_matched=matched,
    )
    if smr_index is not None:
        r = recall(smr_index, [c.bbox_itm for c in cells], [(x[2], x[3]) for x in pts])
        for rec in r["records"]:
            j = rec.pop("nearest_candidate_index")
            rec["nearest_candidate"] = pts[j][0] if j is not None else None
        score.smr_records = r["smr_records"]
        score.within_50m, score.within_60m = r["within_50m"], r["within_60m"]
        score.recall_50m, score.recall_60m = r["recall_50m"], r["recall_60m"]
        score.records = r["records"]
        stored = b.get("smr_recall")
        if stored is not None and (
            stored["smr_records"], stored["within_50m"], stored["within_60m"]
        ) != (r["smr_records"], r["within_50m"], r["within_60m"]):
            rep.warn(f"{label}: stored smr_recall differs from the recomputed score; re-export to refresh")
    rep.scores.append(score)


def validate_data_dir(data_dir: Path, smr_index_path: Path | None = None) -> Report:
    data_dir = Path(data_dir)
    rep = Report()
    schema_dir = data_dir / "schema"
    batch_schema = load_schema(schema_dir / "batch.schema.json")
    manifest_schema = load_schema(schema_dir / "manifest.schema.json")

    idx_path = smr_index_path or data_dir / "reference" / "smr_index.csv.gz"
    smr_index = None
    if Path(idx_path).exists():
        smr_index = SMRIndex.load(idx_path)
        rep.smr_index_records = len(smr_index)
    else:
        rep.warn(f"SMR index {idx_path} not found; SMR recall not scored")

    # Batches
    batches: dict[str, dict] = {}
    for path in sorted((data_dir / "batches").glob("*.geojson")):
        try:
            batch = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            rep.error(f"batches/{path.name}: invalid JSON ({exc})")
            continue
        check_batch(rep, batch, path.stem, batch_schema, smr_index)
        if isinstance(batch, dict) and isinstance(batch.get("batch"), dict):
            batches[path.stem] = batch
    other = [p.name for p in (data_dir / "batches").glob("*") if p.suffix != ".geojson"] \
        if (data_dir / "batches").exists() else []
    for name in other:
        if name != ".gitkeep":
            rep.error(f"batches/{name}: only .geojson batch files belong in data/batches/")

    # Repo-wide: unique candidate ids, no overlapping cells
    ids: dict[str, str] = {}
    cell_owner: dict[str, str] = {}
    for stem, batch in batches.items():
        for f in batch.get("features", []):
            fid = (f.get("properties") or {}).get("id")
            if fid in ids and ids[fid] != stem:
                rep.error(f"candidate id {fid} appears in {ids[fid]} and {stem}")
            elif fid in ids:
                rep.error(f"candidate id {fid} appears twice in {stem}")
            ids[fid] = stem
        for cid in (batch.get("batch") or {}).get("cells", []):
            if cid in cell_owner:
                rep.error(f"cell {cid} is in both {cell_owner[cid]} and {stem}; "
                          "a re-analysis must replace the earlier batch in the same PR")
            else:
                cell_owner[cid] = stem

    # Manifest
    mpath = data_dir / "manifest.json"
    if not mpath.exists():
        rep.error("manifest.json is missing")
        return rep
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    for e in validate(manifest, manifest_schema):
        rep.error(f"manifest.json: schema: {e}")
    _check_no_emails(rep, "manifest.json", manifest)
    entries = {m.get("id"): m for m in manifest.get("batches", [])}
    if len(entries) != len(manifest.get("batches", [])):
        rep.error("manifest.json: duplicate batch ids")
    for bid, m in entries.items():
        if bid not in batches:
            rep.error(f"manifest.json: batch {bid} has no file data/{m.get('file')}")
            continue
        if m.get("file") != f"batches/{bid}.geojson":
            rep.error(f"manifest.json: batch {bid} file should be batches/{bid}.geojson")
        try:
            want = manifest_entry(batches[bid], f"batches/{bid}.geojson")
        except (KeyError, TypeError):
            continue
        for k, v in want.items():
            if k == "smr_recall":
                continue
            if m.get(k) != v:
                rep.error(f"manifest.json: batch {bid} field {k!r} does not match the batch file")
        if m.get("smr_recall") != want["smr_recall"]:
            rep.warn(f"manifest.json: batch {bid} smr_recall differs from the batch file")
    for bid in batches:
        if bid not in entries:
            rep.error(f"manifest.json: batch file {bid}.geojson is not listed")

    # Queue
    qpath = data_dir / "queue.csv"
    if not qpath.exists():
        rep.warn("queue.csv is missing")
        return rep
    with open(qpath, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        header = reader.fieldnames or []
        rows = list(reader)
    if header != QUEUE_HEADER:
        rep.error(f"queue.csv: header must be {','.join(QUEUE_HEADER)}")
        return rep
    _check_no_emails(rep, "queue.csv", rows)
    seen_q: set[str] = set()
    for i, r in enumerate(rows, start=2):
        where = f"queue.csv line {i}"
        try:
            cell = parse_cell_id(r["cell_id"])
        except ValueError as exc:
            rep.error(f"{where}: {exc}")
            continue
        if r["cell_id"] in seen_q:
            rep.error(f"{where}: duplicate cell {r['cell_id']}")
        seen_q.add(r["cell_id"])
        try:
            bb = [float(r[k]) for k in ("min_e", "min_n", "max_e", "max_n")]
        except ValueError:
            rep.error(f"{where}: bbox values must be numbers")
            continue
        if bb != list(cell.bbox_itm):
            rep.error(f"{where}: bbox does not match cell {r['cell_id']}")
        if cell_island_status(cell) == "outside":
            rep.error(f"{where}: cell {r['cell_id']} is outside the island of Ireland")
        if r["status"] not in QUEUE_STATUSES:
            rep.error(f"{where}: status must be one of {sorted(QUEUE_STATUSES)}")
        owner = cell_owner.get(r["cell_id"])
        if r["status"] == "analysed" and (not r["batch_id"] or r["batch_id"] != owner):
            rep.error(f"{where}: analysed cell {r['cell_id']} must name its batch ({owner})")
        if r["status"] != "analysed" and owner:
            rep.error(f"{where}: cell {r['cell_id']} is in batch {owner} but not marked analysed")
    return rep


def _fmt_ratio(n: int | None, d: int | None, r: float | None) -> str:
    if n is None or d is None:
        return "n/a"
    if not d:
        return "0 of 0 (no SMR records)"
    return f"{n} of {d} ({(r or 0) * 100:.0f}%)"


def markdown_summary(rep: Report) -> str:
    lines = ["## Anomaly data validation", ""]
    lines.append(f"**Result:** {'✅ passed' if rep.ok else '❌ failed'} "
                 f"({len(rep.errors)} errors, {len(rep.warnings)} warnings)")
    if rep.smr_index_records is not None:
        lines.append(f"SMR index: {rep.smr_index_records:,} records "
                     "(© National Monuments Service, Government of Ireland, CC BY 4.0).")
    lines += ["", "### SMR recall per batch", "",
              "Share of SMR records inside the batch cells that have a candidate centre "
              "within 50 m / 60 m. Proximity only: it does not mean the category is right, "
              "and co-located records inflate it.", "",
              "| Batch | Area | Cells | Contributor | Date | Candidates | Near SMR (≤60 m) | New | "
              "SMR records | Recall ≤50 m | Recall ≤60 m |",
              "|---|---|---|---|---|---:|---:|---:|---:|---|---|"]
    for s in rep.scores:
        lines.append(
            f"| `{s.id}` | {s.area_name} | {', '.join(s.cells)} | {s.contributor} | {s.analysis_date} | "
            f"{s.candidates} | {s.smr_matched} | {s.candidates - s.smr_matched} | "
            f"{s.smr_records if s.smr_records is not None else 'n/a'} | "
            f"{_fmt_ratio(s.within_50m, s.smr_records, s.recall_50m)} | "
            f"{_fmt_ratio(s.within_60m, s.smr_records, s.recall_60m)} |"
        )
    for s in rep.scores:
        if not s.records:
            continue
        lines += ["", f"<details><summary>{s.id}: per-record distances</summary>", "",
                  "| SMR | Class | Nearest candidate | Distance (m) |", "|---|---|---|---:|"]
        for r in s.records:
            lines.append(f"| {r['smrs']} | {r['monument_class']} | {r['nearest_candidate'] or '-'} | "
                         f"{r['distance_m'] if r['distance_m'] is not None else '-'} |")
        lines += ["", "</details>"]
    if rep.errors:
        lines += ["", "### Errors", ""] + [f"- {e}" for e in rep.errors]
    if rep.warnings:
        lines += ["", "### Warnings", ""] + [f"- {w}" for w in rep.warnings]
    return "\n".join(lines) + "\n"

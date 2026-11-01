"""Typer CLI for ops tasks: init DB, list runs, validate, tune.

The web UI is the main interaction surface; the CLI is here for headless ops
and for the `validate` / `tune` flows the spec calls out.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

import typer
from rich.console import Console
from rich.table import Table

from anomaly.db import engine, init_db
from anomaly.db.models import Finding, Run

if TYPE_CHECKING:
    from anomaly.geo import BBox

app = typer.Typer(no_args_is_help=True, help="Anomaly — Irish landscape anomaly detection.")
console = Console()


@app.command()
def init() -> None:
    """Create the SQLite database and required directories."""
    init_db()
    console.print("[green]✓[/] data dirs + DB initialised")


@app.command()
def runs() -> None:
    """List all runs."""
    from sqlmodel import Session, select

    table = Table(title="Anomaly runs")
    for col in ("id", "label", "status", "tiles", "done", "findings", "area km²"):
        table.add_column(col)
    with Session(engine) as s:
        for r in s.exec(select(Run).order_by(Run.created_at.desc())).all():
            table.add_row(
                r.id, r.label, r.status.value, str(r.tile_count),
                str(r.completed_count), str(r.finding_count), f"{r.area_km2:.2f}",
            )
    console.print(table)


@app.command()
def export(run_id: str, out: Path = Path("findings.csv")) -> None:
    """Export a run's findings (and feedback) as CSV."""
    import csv

    from sqlmodel import Session, select

    with Session(engine) as s:
        rows = s.exec(select(Finding).where(Finding.run_id == run_id)).all()
        with out.open("w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["id", "category", "confidence", "score", "lat", "lng", "smr_classid", "description"])
            for f in rows:
                w.writerow([
                    f.id, f.category, f.confidence, f.score,
                    f.centroid_lat, f.centroid_lng,
                    f.smr_match_classid or "", f.description,
                ])
    console.print(f"[green]wrote[/] {out} ({len(rows)} findings)")


@app.command()
def validate(run_id: str) -> None:
    """Compute SMR rediscovery rate for a run.

    For each known SMR record inside the run's AOI, check if a finding lands
    within `smr_match_radius_m`. Crude — assumes the AOI is the run's bbox and
    that the SMR dataset is loaded. With the fixture-only SMR data this prints
    informational counts rather than a true validation."""
    from sqlmodel import Session

    from anomaly.datasources.smr_nms import SMRMonuments
    from anomaly.geo import BBox

    with Session(engine) as s:
        run = s.get(Run, run_id)
        if run is None:
            raise typer.BadParameter("unknown run")
        bbox = BBox(
            minx=run.aoi_bbox_itm[0],
            miny=run.aoi_bbox_itm[1],
            maxx=run.aoi_bbox_itm[2],
            maxy=run.aoi_bbox_itm[3],
            crs="EPSG:2157",
        )
        smr = SMRMonuments()
        import asyncio
        known = asyncio.run(smr.fetch_bbox_features(bbox))
        findings = s.exec(__import__("sqlmodel").select(Finding).where(Finding.run_id == run_id)).all()

    matched = sum(1 for f in findings if f.smr_match_classid)
    novel = len(findings) - matched

    console.print(f"Known SMR records in AOI: {len(known)}")
    console.print(f"Findings:                  {len(findings)}")
    console.print(f"   matched to SMR:         {matched}")
    console.print(f"   novel (unknowns):       {novel}")


def _parse_bbox(text: str, wgs84: bool) -> BBox:
    from anomaly.geo import BBox
    from anomaly.geo.crs import ITM, WGS84, project_bbox

    try:
        minx, miny, maxx, maxy = (float(v) for v in text.split(","))
    except ValueError as exc:
        raise typer.BadParameter("expected minx,miny,maxx,maxy") from exc
    bbox = BBox(minx=minx, miny=miny, maxx=maxx, maxy=maxy, crs=WGS84 if wgs84 else ITM)
    return project_bbox(bbox, ITM)


@app.command("fetch-smr")
def fetch_smr(
    bbox: str | None = typer.Option(
        None, help="Only records in this bbox: minx,miny,maxx,maxy (ITM metres; "
        "add --wgs84 for lon/lat)."),
    wgs84: bool = typer.Option(False, help="Interpret --bbox as WGS84 lon/lat."),
    county: str | None = typer.Option(None, help="Only this county, e.g. Roscommon."),
    keep_notes: bool = typer.Option(
        False, help="Keep WEB_NOTES/REFERENCES_ (much bigger file)."),
    out: Path | None = typer.Option(
        None, help="Output path (default: <data_dir>/sources/smr.geojson)."),
) -> None:
    """Download the NMS SMR (CC BY 4.0) to data/sources/smr.geojson.

    With no filters this pulls all ~151k records (~76 requests); use --county or
    --bbox for a small AOI."""
    import asyncio

    from anomaly.datasources.smr_nms import download_smr
    from anomaly.settings import settings

    target = out or settings.sources_dir / "smr.geojson"
    bbox_itm = _parse_bbox(bbox, wgs84) if bbox else None
    with console.status("fetching NMS SMR…") as status:
        n = asyncio.run(download_smr(
            target, bbox_itm=bbox_itm, county=county, keep_notes=keep_notes,
            progress=lambda k: status.update(f"fetching NMS SMR… {k} records"),
        ))
    size_mb = target.stat().st_size / 1e6
    console.print(f"[green]wrote[/] {target} ({n} records, {size_mb:.1f} MB)")
    console.print("Attribution: © National Monuments Service, Government of Ireland (CC BY 4.0)")


@app.command()
def tune() -> None:
    """Summarise feedback and suggest category weight tweaks."""
    from collections import Counter

    from sqlmodel import Session, select

    from anomaly.db.models import Feedback

    with Session(engine) as s:
        rows = s.exec(select(Feedback)).all()
        if not rows:
            console.print("No feedback yet.")
            return
        verdicts = Counter(r.verdict.value for r in rows)
        # join feedback ↔ finding to get per-category breakdown
        per_cat: dict[str, Counter] = {}
        for fb in rows:
            f = s.get(Finding, fb.finding_id)
            if f is None:
                continue
            per_cat.setdefault(f.category, Counter())[fb.verdict.value] += 1
        console.print(json.dumps({"totals": verdicts, "per_category": {k: dict(v) for k, v in per_cat.items()}}, indent=2))


if __name__ == "__main__":
    app()

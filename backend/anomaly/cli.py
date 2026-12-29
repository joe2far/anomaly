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

# Committed, published data (batches, manifest, queue) always lives in the repo's
# data/ dir, independent of ANOMALY_DATA_DIR (which holds the local run DB).
REPO_DATA_DIR = Path(__file__).resolve().parents[2] / "data"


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


@app.command("run-cell")
def run_cell(
    cell_ids: list[str] = typer.Argument(..., help="Grid cell id(s), e.g. ITM_578_782 (adjacent cells form one run)."),
    label: str | None = typer.Option(None, help="Run label (default: the cell ids)."),
) -> None:
    """Create a run for whole 1 km grid cells (see data/README.md), ready for
    `claude -p "/analyse <run_id>"`."""
    import asyncio

    from sqlmodel import Session

    from anomaly.geo.crs import ITM, WGS84, project_geom
    from anomaly.pipeline.runner import RunSpec, start_run
    from anomaly.publish.grid import cells_envelope, parse_cell_id
    from anomaly.publish.grid import itm_box as _box

    cells = sorted({parse_cell_id(c) for c in cell_ids})
    env = cells_envelope(cells)
    if len(cells) != round((env[2] - env[0]) * (env[3] - env[1]) / 1e6):
        raise typer.BadParameter("cells must form a filled rectangle")
    aoi = project_geom(_box(env).segmentize(250.0), ITM, WGS84).__geo_interface__
    init_db()
    with Session(engine) as s:
        run = asyncio.run(start_run(s, RunSpec(
            label=label or " ".join(c.id for c in cells),
            aoi_geojson={"type": "Polygon", "coordinates": aoi["coordinates"]},
        )))
        console.print(f"[green]run[/] {run.id} status={run.status.value} tiles={run.tile_count} "
                      f"bbox_itm={[round(v, 2) for v in run.aoi_bbox_itm]}")
        console.print(f'Next: from the repo root run  claude -p "/analyse {run.id}"')


@app.command("export-batch")
def export_batch_cmd(
    run_id: str = typer.Argument(..., help="Completed run id (or a label for --from-csv)."),
    batch_id: str = typer.Option(..., help="Batch id, e.g. rathcroghan-itm578-782-2026-12-29."),
    contributor: str = typer.Option(..., help="Your GitHub handle or name. No email addresses."),
    model: str | None = typer.Option(None, help="Model used by the analyser, if known."),
    analyser_version: str | None = typer.Option(None, help="e.g. 'Claude Code 2.1.347'."),
    area_name: str | None = typer.Option(None, help="Human-readable area name (default: run label)."),
    date: str | None = typer.Option(None, help="Analysis date YYYY-MM-DD (default: from findings)."),
    cells: str | None = typer.Option(None, help="Comma-separated cell ids (default: from run AOI)."),
    data_sources: str = typer.Option("gsi_lidar,nms_smr", help="Comma-separated source ids."),
    blind: bool | None = typer.Option(None, "--blind/--not-blind",
                                      help="Whether nearby_smr was stripped before /analyse."),
    notes: str = typer.Option("", help="Free-text notes (caveats, stub layers, gaps)."),
    out_dir: Path | None = typer.Option(None, help="Data dir to write (default: <repo>/data)."),
    db: Path | None = typer.Option(None, help="SQLite DB (default: settings.db_path)."),
    from_csv: Path | None = typer.Option(None, help="Build from a candidates CSV instead of the DB."),
    smr_index: Path | None = typer.Option(None, help="SMR index (default: <out-dir>/reference/smr_index.csv.gz)."),
) -> None:
    """Export a completed run as data/batches/<batch-id>.geojson and update
    data/manifest.json and data/queue.csv."""
    from anomaly.publish.export_batch import (
        ExportError,
        export,
        load_run_from_csv,
        load_run_from_db,
    )
    from anomaly.settings import settings

    try:
        run = (load_run_from_csv(from_csv, run_id) if from_csv
               else load_run_from_db(db or settings.db_path, run_id))
        path, batch = export(
            run, out_dir or REPO_DATA_DIR, smr_index_path=smr_index,
            batch_id=batch_id, contributor=contributor, model=model,
            analyser_version=analyser_version, area_name=area_name, analysis_date=date,
            cell_ids=[c for c in (cells or "").split(",") if c] or None,
            data_sources=[s for s in data_sources.split(",") if s], blind=blind, notes=notes,
        )
    except ExportError as exc:
        console.print(f"[red]export failed:[/] {exc}")
        raise typer.Exit(1) from exc
    b = batch["batch"]
    console.print(f"[green]wrote[/] {path} ({b['candidate_count']} candidates, cells {', '.join(b['cells'])})")
    r = b.get("smr_recall")
    if r:
        console.print(f"SMR recall: {r['within_50m']}/{r['smr_records']} within 50 m, "
                      f"{r['within_60m']}/{r['smr_records']} within 60 m")
    console.print("Next: uv run anomaly validate-data")


@app.command("validate-data")
def validate_data_cmd(
    data_dir: Path | None = typer.Option(None, help="Data dir (default: <repo>/data)."),
    smr_index: Path | None = typer.Option(None, help="SMR index (default: <data-dir>/reference/smr_index.csv.gz)."),
    summary: Path | None = typer.Option(None, help="Append a markdown report here (e.g. $GITHUB_STEP_SUMMARY)."),
    strict: bool = typer.Option(False, help="Treat warnings as errors."),
) -> None:
    """Validate data/ (schema, grid, Ireland, ids, overlaps, manifest, queue)
    and score SMR recall per batch."""
    from anomaly.publish.validate import markdown_summary, validate_data_dir

    rep = validate_data_dir(data_dir or REPO_DATA_DIR, smr_index)
    md = markdown_summary(rep)
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write(md)
    typer.echo(md)  # plain stdout: no rich wrapping inside the markdown table
    if rep.errors or (strict and rep.warnings):
        raise typer.Exit(1)


@app.command("build-smr-index")
def build_smr_index(
    smr_geojson: Path = typer.Argument(..., help="Full SMR GeoJSON from `anomaly fetch-smr`."),
    out: Path | None = typer.Option(None, help="Default: <repo>/data/reference/smr_index.csv.gz"),
) -> None:
    """Build the compact committed SMR index (smrs, class, ITM E/N) used by
    export-batch and validate-data."""
    from anomaly.publish.smr_index import records_from_geojson, write_index

    target = out or REPO_DATA_DIR / "reference" / "smr_index.csv.gz"
    recs = records_from_geojson(smr_geojson)
    write_index(recs, target)
    console.print(f"[green]wrote[/] {target} ({len(recs)} records, {target.stat().st_size / 1e6:.2f} MB)")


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

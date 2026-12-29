"""Static-site publishing: grid, SMR index, exporter, validator."""

from __future__ import annotations

import copy
import csv
import json
import shutil
from pathlib import Path

import pytest
from sqlmodel import Session, SQLModel

from anomaly.geo.crs import itm_to_wgs84
from anomaly.publish.export_batch import (
    ExportError,
    build_batch,
    export,
    load_run_from_csv,
    load_run_from_db,
)
from anomaly.publish.grid import (
    Cell,
    cell_island_status,
    cell_tiles,
    cells_for_bbox,
    parse_cell_id,
    snap_bbox_to_grid,
)
from anomaly.publish.schema_check import _Lite, load_schema
from anomaly.publish.smr_index import SMRIndex, recall, records_from_geojson, write_index
from anomaly.publish.validate import markdown_summary, validate_data_dir
from anomaly.settings import settings

REPO = Path(__file__).resolve().parents[3]
REPO_DATA = REPO / "data"
RATHCROGHAN_RUN_BBOX = [577996.678227426, 781995.1304119332, 579002.8187292786, 783001.2575173035]


# --- grid ---------------------------------------------------------------------------


def test_cell_id_roundtrip_and_bbox():
    c = parse_cell_id("ITM_578_782")
    assert c == Cell(578, 782)
    assert c.id == "ITM_578_782"
    assert c.bbox_itm == (578000.0, 782000.0, 579000.0, 783000.0)
    with pytest.raises(ValueError):
        parse_cell_id("578_782")


def test_rathcroghan_run_bbox_snaps_to_one_cell():
    assert snap_bbox_to_grid(RATHCROGHAN_RUN_BBOX) == (578000.0, 782000.0, 579000.0, 783000.0)
    assert [c.id for c in cells_for_bbox(RATHCROGHAN_RUN_BBOX)] == ["ITM_578_782"]


def test_misaligned_bbox_rejected():
    with pytest.raises(ValueError, match="not aligned"):
        cells_for_bbox([578300, 782000, 579300, 783000])


def test_multi_cell_bbox():
    cells = cells_for_bbox([577000, 781000, 579000, 782000])
    assert [c.id for c in cells] == ["ITM_577_781", "ITM_578_781"]


def test_cell_tiles_match_pipeline_tiling():
    tiles = cell_tiles(Cell(578, 782))
    assert len(tiles) == 4
    assert tiles[0]["bbox_itm"] == [578000, 782000, 578512, 782512]
    assert tiles[3]["bbox_itm"] == [578512, 782512, 579000, 783000]


def test_island_status():
    assert cell_island_status(Cell(578, 782)) == "inside"          # Roscommon
    assert cell_island_status(Cell(420, 500)) == "outside"         # Atlantic
    assert cell_island_status(Cell(900, 700)) == "outside"         # beyond ITM extent (Wales)


# --- SMR index ----------------------------------------------------------------------


def _toy_index() -> SMRIndex:
    return SMRIndex.from_records([
        ("RO021-000001", "Ringfort - rath", 578100.0, 782100.0),
        ("RO021-000002", "Enclosure", 578500.0, 782500.0),
        ("RO021-000003", "Barrow", 578900.0, 782900.0),
        ("RO021-000004", "Souterrain", 579500.0, 782500.0),  # next cell east
    ])


def test_recall_counts_records_in_cells_only():
    idx = _toy_index()
    r = recall(idx, [Cell(578, 782).bbox_itm], [(578100, 782140), (578500, 782555), (578000, 782000)])
    assert r["smr_records"] == 3
    assert r["within_50m"] == 1        # 40 m
    assert r["within_60m"] == 2        # 55 m
    assert r["recall_50m"] == pytest.approx(1 / 3, abs=1e-4)


def test_index_roundtrip(tmp_path: Path):
    gj = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [-8.3, 53.79]},
         "properties": {"SMRS": "RO021-042017-", "MONUMENT_CLASS": "Ringfort - cashel",
                        "ITM_E": 578766, "ITM_N": 782702}},
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [0, 0]},
         "properties": {"SMRS": "XX000-000000-", "MONUMENT_CLASS": "Unlocated",
                        "ITM_E": 0, "ITM_N": 0}},
    ]}
    src = tmp_path / "smr.geojson"
    src.write_text(json.dumps(gj))
    recs = records_from_geojson(src)
    assert recs == [("RO021-042017", "Ringfort - cashel", 578766.0, 782702.0)]
    out = tmp_path / "idx.csv.gz"
    write_index(recs, out)
    first = out.read_bytes()
    write_index(recs, out)
    assert out.read_bytes() == first  # deterministic
    idx = SMRIndex.load(out)
    assert idx.nearest(578770, 782700, 60) == {
        "smrs": "RO021-042017", "monument_class": "Ringfort - cashel", "distance_m": 4.5}
    assert idx.nearest(578900, 782700, 60) is None


# --- exporter -----------------------------------------------------------------------


def _make_db(n_dupe: bool = False) -> None:
    import anomaly.db.session as sess
    from anomaly.db import Finding, Run, RunStatus, TileStack

    SQLModel.metadata.create_all(sess.engine)
    with Session(sess.engine) as s:
        s.add(Run(id="run1", label="toy", aoi_geojson={}, aoi_bbox_itm=RATHCROGHAN_RUN_BBOX,
                  area_km2=1.0, jurisdiction="ROI", sources=["hillshade"], analyser="claude_code",
                  status=RunStatus.COMPLETE))
        s.add(TileStack(id="t1", run_id="run1", bbox_itm=RATHCROGHAN_RUN_BBOX, status="done"))
        for fid, (e, n), score in (("f1", (578100, 782140), 0.5), ("f2", (578500, 782555), 0.9)):
            lng, lat = itm_to_wgs84(e, n)
            s.add(Finding(id=fid, run_id="run1", tile_stack_id="t1", category="ringfort",
                          confidence=0.7, description="ring", reasoning="because",
                          bbox_in_tile=[0, 0, 1, 1], bbox_itm=[e - 10, n - 10, e + 10, n + 10],
                          centroid_lat=lat, centroid_lng=lng, score=score))
        s.commit()


def _seed_data_dir(tmp: Path, idx: SMRIndex | None = None) -> Path:
    data = tmp / "pubdata"
    shutil.copytree(REPO_DATA / "schema", data / "schema")
    (data / "batches").mkdir(parents=True)
    rows = [["cell_id", "min_e", "min_n", "max_e", "max_n", "county", "area", "smr_records",
             "status", "batch_id", "notes"],
            ["ITM_578_782", "578000", "782000", "579000", "783000", "Roscommon", "toy", "3",
             "available", "", ""]]
    with open(data / "queue.csv", "w", newline="") as fh:
        csv.writer(fh, lineterminator="\n").writerows(rows)
    idx = idx or _toy_index()
    write_index(list(zip(idx.ids, idx.classes, idx.x.tolist(), idx.y.tolist(), strict=True)),
                data / "reference" / "smr_index.csv.gz")
    return data


def test_export_from_db_writes_batch_manifest_queue(tmp_path: Path):
    _make_db()
    data = _seed_data_dir(tmp_path)
    run = load_run_from_db(settings.db_path, "run1")
    path, batch = export(run, data, batch_id="toy-itm578-782", contributor="someone")
    assert path == data / "batches" / "toy-itm578-782.geojson"
    feats = batch["features"]
    # highest score first, stable ids
    assert [f["id"] for f in feats] == ["toy-itm578-782-C01", "toy-itm578-782-C02"]
    assert feats[0]["properties"]["source_finding_id"] == "f2"
    assert feats[0]["properties"]["nearest_smr"]["smrs"] == "RO021-000002"
    assert feats[0]["properties"]["smr_matched"] is True
    b = batch["batch"]
    assert b["cells"] == ["ITM_578_782"]
    assert b["bbox_itm"] == [578000.0, 782000.0, 579000.0, 783000.0]
    assert b["smr_recall"]["smr_records"] == 3
    manifest = json.loads((data / "manifest.json").read_text())
    assert [m["id"] for m in manifest["batches"]] == ["toy-itm578-782"]
    q = list(csv.DictReader((data / "queue.csv").read_text().splitlines()))
    assert q[0]["status"] == "analysed" and q[0]["batch_id"] == "toy-itm578-782"
    rep = validate_data_dir(data)
    assert rep.ok, rep.errors
    assert rep.scores[0].within_60m == 2
    # Re-export is idempotent for the manifest
    export(run, data, batch_id="toy-itm578-782", contributor="someone")
    assert len(json.loads((data / "manifest.json").read_text())["batches"]) == 1


def test_export_rejects_email_contributor_and_bad_ids():
    _make_db()
    run = load_run_from_db(settings.db_path, "run1")
    with pytest.raises(ExportError, match="email"):
        build_batch(run, batch_id="toy-batch", contributor="someone@example.org")
    with pytest.raises(ExportError, match="batch id"):
        build_batch(run, batch_id="Toy Batch", contributor="someone")


def test_export_requires_complete_run():
    _make_db()
    import sqlite3
    con = sqlite3.connect(settings.db_path)
    con.execute("UPDATE run SET status='PENDING'")
    con.commit()
    con.close()
    with pytest.raises(ExportError, match="not complete"):
        load_run_from_db(settings.db_path, "run1")


def test_export_from_m3_csv_fallback():
    run = load_run_from_csv(REPO / "docs" / "m3" / "candidates_claude_2026-12-29.csv", "de25818d3db9")
    idx = SMRIndex.load(REPO_DATA / "reference" / "smr_index.csv.gz")
    b = build_batch(run, batch_id="csv-test", contributor="joe2far", analysis_date="2026-12-29",
                    cell_ids=["ITM_578_782"], smr_index=idx)
    assert b["batch"]["candidate_count"] == 33
    r = b["batch"]["smr_recall"]
    assert (r["smr_records"], r["within_50m"], r["within_60m"]) == (13, 12, 13)


# --- validator ----------------------------------------------------------------------


@pytest.fixture
def good_data(tmp_path: Path) -> Path:
    _make_db()
    data = _seed_data_dir(tmp_path)
    export(load_run_from_db(settings.db_path, "run1"), data,
           batch_id="toy-itm578-782", contributor="someone")
    return data


def _batch_path(data: Path) -> Path:
    return data / "batches" / "toy-itm578-782.geojson"


def _edit_batch(data: Path, fn) -> None:
    p = _batch_path(data)
    b = json.loads(p.read_text())
    fn(b)
    p.write_text(json.dumps(b))


def test_validator_flags_point_outside_cells(good_data: Path):
    def move(b):
        f = b["features"][0]
        e, n = 580500.0, 782500.0
        f["properties"]["itm_e"], f["properties"]["itm_n"] = e, n
        f["geometry"]["coordinates"] = list(itm_to_wgs84(e, n))
    _edit_batch(good_data, move)
    rep = validate_data_dir(good_data)
    assert any("outside the batch cells" in e for e in rep.errors)


def test_validator_flags_wgs84_itm_mismatch(good_data: Path):
    _edit_batch(good_data, lambda b: b["features"][0]["geometry"]["coordinates"].__setitem__(1, 53.80))
    rep = validate_data_dir(good_data)
    assert any("disagree" in e for e in rep.errors)


def test_validator_flags_duplicates(good_data: Path):
    def dupe(b):
        f = copy.deepcopy(b["features"][0])
        f["id"] = f["properties"]["id"] = "toy-itm578-782-C03"
        f["properties"]["source_finding_id"] = "other"
        b["features"].append(f)
        b["batch"]["candidate_count"] = 3
    _edit_batch(good_data, dupe)
    rep = validate_data_dir(good_data)
    assert any("duplicate of" in e for e in rep.errors)
    assert any("candidate_count" in e for e in rep.errors)  # manifest now disagrees too


def test_validator_flags_misaligned_bbox_and_outside_ireland(good_data: Path):
    def bad(b):
        b["batch"]["bbox_itm"] = [578100.0, 782000.0, 579000.0, 783000.0]
    _edit_batch(good_data, bad)
    rep = validate_data_dir(good_data)
    assert any("not aligned" in e for e in rep.errors)

    def atlantic(b):
        b["batch"]["cells"] = ["ITM_420_500"]
    _edit_batch(good_data, atlantic)
    rep = validate_data_dir(good_data)
    assert any("outside the island" in e for e in rep.errors)


def test_validator_flags_overlapping_batches_and_cross_batch_ids(good_data: Path):
    b = json.loads(_batch_path(good_data).read_text())
    b2 = copy.deepcopy(b)
    b2["batch"]["id"] = "toy2-itm578-782"
    (good_data / "batches" / "toy2-itm578-782.geojson").write_text(json.dumps(b2))
    rep = validate_data_dir(good_data)
    assert any("is in both" in e for e in rep.errors)
    assert any("appears in" in e for e in rep.errors)
    assert any("not listed" in e for e in rep.errors)


def test_validator_flags_manifest_and_queue_inconsistency(good_data: Path):
    m = json.loads((good_data / "manifest.json").read_text())
    m["batches"][0]["contributor"] = "someone-else"
    (good_data / "manifest.json").write_text(json.dumps(m))
    rows = (good_data / "queue.csv").read_text().replace(",analysed,toy-itm578-782,", ",available,,")
    (good_data / "queue.csv").write_text(rows)
    rep = validate_data_dir(good_data)
    assert any("'contributor' does not match" in e for e in rep.errors)
    assert any("not marked analysed" in e for e in rep.errors)


def test_validator_flags_email_addresses(good_data: Path):
    _edit_batch(good_data, lambda b: b["batch"].__setitem__("notes", "ping me at a.person@example.org"))
    rep = validate_data_dir(good_data)
    assert any("email address" in e for e in rep.errors)


def test_validator_schema_errors(good_data: Path):
    _edit_batch(good_data, lambda b: b["features"][0]["properties"].__setitem__("confidence", 3))
    rep = validate_data_dir(good_data)
    assert any("schema" in e and "confidence" in e for e in rep.errors)


def test_markdown_summary_has_recall_table(good_data: Path):
    md = markdown_summary(validate_data_dir(good_data))
    assert "| `toy-itm578-782` |" in md
    assert "2 of 3 (67%)" in md


def test_lite_schema_validator_agrees_on_basics():
    schema = load_schema(REPO_DATA / "schema" / "manifest.schema.json")
    assert _Lite(schema).errors({"schema_version": 1, "grid": {"crs": "EPSG:2157", "cell_size_m": 1000},
                                 "batches": []}) == []
    errs = _Lite(schema).errors({"schema_version": 2, "grid": {"crs": "EPSG:4326"}, "batches": [{}]})
    assert any("schema_version" in e for e in errs)
    assert any("cell_size_m" in e for e in errs)
    assert any("'id' is a required property" in e for e in errs)


# --- the committed data ---------------------------------------------------------------


def test_committed_data_is_valid_and_reproduces_m3():
    """data/ in the repo must always validate; the first batch reproduces M3."""
    rep = validate_data_dir(REPO_DATA)
    assert rep.ok, rep.errors
    s = {x.id: x for x in rep.scores}["rathcroghan-itm578-782-2026-12-29"]
    assert s.candidates == 33
    assert (s.smr_records, s.within_50m, s.within_60m) == (13, 12, 13)


# --- run-cell CLI ---------------------------------------------------------------------


def test_run_cell_creates_grid_aligned_run(monkeypatch: pytest.MonkeyPatch):
    from typer.testing import CliRunner

    import anomaly.cli as cli
    import anomaly.db.session as sess
    from anomaly.db import Run

    monkeypatch.setattr(cli, "engine", sess.engine)
    res = CliRunner().invoke(cli.app, ["run-cell", "ITM_578_782"])
    assert res.exit_code == 0, res.output
    with Session(sess.engine) as s:
        run = s.exec(__import__("sqlmodel").select(Run)).one()
    assert [c.id for c in cells_for_bbox(run.aoi_bbox_itm)] == ["ITM_578_782"]
    assert run.tile_count == 4

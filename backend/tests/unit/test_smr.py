"""SMR cross-check: built-in fixture, real NMS schema, and the downloader."""

import json
import shutil
from pathlib import Path

import httpx
import pytest

import anomaly.datasources._http as http_mod
from anomaly.datasources.smr_nms import SMRMonuments, download_smr, normalise_properties
from anomaly.geo import BBox
from anomaly.settings import settings


@pytest.mark.asyncio
async def test_find_nearest_returns_rathcroghan():
    smr = SMRMonuments()
    # Very close to the Rathcroghan fixture point (-8.292, 53.774)
    match = await smr.find_nearest(-8.292, 53.774, max_distance_m=200)
    assert match is not None
    assert match["classid"] == "RO022-053"
    assert match["county"] == "Roscommon"


@pytest.mark.asyncio
async def test_find_nearest_returns_none_when_far():
    smr = SMRMonuments()
    match = await smr.find_nearest(-9.99, 51.50, max_distance_m=100)
    assert match is None


# --- Real NMS schema ---------------------------------------------------------------

SAMPLE = Path(__file__).parents[1] / "fixtures" / "smr_nms_sample.geojson"


@pytest.fixture
def real_smr():
    settings.sources_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy(SAMPLE, settings.sources_dir / "smr.geojson")


def test_normalise_properties_maps_nms_schema():
    p = normalise_properties({"SMRS": "RO021-042017-", "MONUMENT_CLASS": "Ringfort - cashel",
                              "TOWNLAND": "GLENBALLYTHOMAS", "COUNTY": "ROSCOMMON"})
    assert p["classid"] == "RO021-042017"
    assert p["classification"] == "Ringfort - cashel"
    assert p["townland"] == "GLENBALLYTHOMAS"
    assert p["county"] == "Roscommon"
    assert p["SMRS"] == "RO021-042017-"  # originals kept


def test_normalise_properties_leaves_fixture_schema_alone():
    p = {"classid": "RO022-053", "classification": "Ringfort - rath",
         "townland": "Rathcroghan", "county": "Roscommon"}
    assert normalise_properties(p) == p


async def test_real_schema_find_nearest(real_smr):
    match = await SMRMonuments().find_nearest(-8.32227, 53.79344, max_distance_m=50)
    assert match is not None
    assert match["classid"] == "RO021-042017"
    assert match["classification"] == "Ringfort - cashel"
    assert match["county"] == "Roscommon"
    assert match["distance_m"] < 5
    # The 5-site fixture is no longer used once a real dump is present.
    assert await SMRMonuments().find_nearest(-8.292, 53.774, 200) is None


async def test_real_schema_bbox_and_unlocated_records_dropped(real_smr):
    smr = SMRMonuments()
    aoi = BBox(minx=578000, miny=782000, maxx=579000, maxy=783000, crs="EPSG:2157")
    feats = await smr.fetch_bbox_features(aoi)
    assert sorted(f["properties"]["classid"] for f in feats) == [
        "RO021-042017", "RO021-042022", "RO021-042024"]
    everywhere = BBox(minx=-1e7, miny=-1e7, maxx=1e7, maxy=1e7, crs="EPSG:2157")
    assert len(await smr.fetch_bbox_features(everywhere)) == 3  # ITM 0,0 record skipped


async def test_bad_dump_falls_back_to_fixture():
    settings.sources_dir.mkdir(parents=True, exist_ok=True)
    (settings.sources_dir / "smr.geojson").write_text("{not json")
    match = await SMRMonuments().find_nearest(-8.292, 53.774, 200)
    assert match is not None and match["classid"] == "RO022-053"


async def test_download_smr_pages_filters_and_drops_notes(monkeypatch, tmp_path):
    sample = json.loads(SAMPLE.read_text())["features"]
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        offset = int(request.url.params["resultOffset"])
        page = sample[offset:offset + 2]
        more = offset + 2 < len(sample)
        return httpx.Response(200, json={
            "type": "FeatureCollection", "features": page,
            "properties": {"exceededTransferLimit": True} if more else {},
        })

    monkeypatch.setattr(settings, "offline", False)
    monkeypatch.setattr(http_mod, "_transport", httpx.MockTransport(handler))
    out = tmp_path / "smr.geojson"
    n = await download_smr(out, county="Roscommon", page_size=2,
                           bbox_itm=BBox(minx=1, miny=2, maxx=3, maxy=4, crs="EPSG:2157"))

    assert n == 3  # 4 served, unlocated one dropped
    # A full last page without exceededTransferLimit costs one extra (empty) request.
    assert [r.url.params["resultOffset"] for r in seen] == ["0", "2", "4"]
    params = seen[0].url.params
    assert params["where"] == "COUNTY='ROSCOMMON'"
    assert params["geometry"] == "1.0,2.0,3.0,4.0" and params["inSR"] == "2157"
    assert "WEB_NOTES" not in params["outFields"] and "SMRS" in params["outFields"]
    data = json.loads(out.read_text())
    assert data["type"] == "FeatureCollection" and len(data["features"]) == 3


def test_fetch_smr_cli(monkeypatch, tmp_path):
    from typer.testing import CliRunner

    from anomaly.cli import app

    sample = json.loads(SAMPLE.read_text())["features"]
    monkeypatch.setattr(http_mod, "_transport", httpx.MockTransport(
        lambda r: httpx.Response(200, json={"features": sample})))
    out = tmp_path / "out.geojson"
    result = CliRunner().invoke(app, ["fetch-smr", "--bbox", "-8.34,53.78,-8.31,53.80",
                                      "--wgs84", "--out", str(out)])
    assert result.exit_code == 0, result.output
    assert len(json.loads(out.read_text())["features"]) == 3

"""GSI LiDAR source against a mocked GSI (httpx.MockTransport; no network)."""

import io
import logging
import zipfile

import httpx
import numpy as np
import pytest
from PIL import Image

import anomaly.datasources._http as http_mod
import anomaly.datasources.gsi_lidar as gsi
from anomaly.datasources.gsi_lidar import GSILiDARDTM
from anomaly.geo import BBox
from anomaly.settings import settings

LAYER = "https://gsi.example/server/rest/services/Lidar/Coverage/FeatureServer/0"
HS_SERVICE = "https://gsi.example/imagehost/rest/services/Lidar/HS/ImageServer"
TILE_URL = "https://gsi.geodata.gov.ie/downloads/LIDAR/P_578782.zip"
# A 200 m x 200 m synthetic survey tile at 1 m, lower-left corner (578000, 782000).
TILE_BOUNDS = (578000.0, 782000.0, 578200.0, 782200.0)


def _ring_fort_dtm(n: int = 200) -> np.ndarray:
    yy, xx = np.mgrid[0:n, 0:n]
    r = np.hypot(xx - 100, yy - 100)
    bank = 0.8 * np.exp(-(((r - 20) / 3.0) ** 2))  # 40 m circular bank
    return (100.0 + 0.02 * xx + bank).astype(np.float32)


def _asc_zip(dtm: np.ndarray, *, dtm_name: str = "P_578782/DTM/P_578782_dtm.asc",
             with_dsm: bool = True) -> bytes:
    nrows, ncols = dtm.shape
    header = (f"ncols {ncols}\nnrows {nrows}\nxllcorner {TILE_BOUNDS[0]}\n"
              f"yllcorner {TILE_BOUNDS[1]}\ncellsize 1\nnodata_value -9999\n")
    body = "\n".join(" ".join(f"{v:.3f}" for v in row) for row in dtm)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("P_578782/Copyright_and_Licence.txt", "CC BY 4.0")
        if with_dsm:
            zf.writestr("P_578782/DSM/P_578782_dsm.asc", header + body.replace("100.", "130."))
        if dtm_name:
            zf.writestr(dtm_name, header + body)
    return buf.getvalue()


def _coverage_json(features: list[dict]) -> dict:
    return {"features": features}


def _tile_feature(url: str = TILE_URL, name: str = "P_578782") -> dict:
    x0, y0, x1, y1 = TILE_BOUNDS
    return {
        "attributes": {"DATA_URL": url, "DATA_NAME": name, "RESOLUTION": 1.0},
        "geometry": {"rings": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]]},
    }


def _png(arr: np.ndarray, mode: str) -> bytes:
    buf = io.BytesIO()
    Image.fromarray(arr, mode=mode).save(buf, "PNG")
    return buf.getvalue()


class FakeGSI:
    """Routes requests to canned responses and records them."""

    def __init__(self, *, features=None, zip_bytes=None, hs_png=None):
        self.features = [_tile_feature()] if features is None else features
        self.zip_bytes = zip_bytes if zip_bytes is not None else _asc_zip(_ring_fort_dtm())
        self.hs_png = hs_png
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        url = str(request.url)
        if url.startswith(LAYER):
            return httpx.Response(200, json=_coverage_json(self.features))
        if url.endswith(".zip"):
            return httpx.Response(200, content=self.zip_bytes,
                                  headers={"content-type": "application/zip"})
        if url.startswith(HS_SERVICE) and self.hs_png is not None:
            return httpx.Response(200, content=self.hs_png,
                                  headers={"content-type": "image/png"})
        return httpx.Response(404)

    def count(self, fragment: str) -> int:
        return sum(fragment in str(r.url) for r in self.requests)


@pytest.fixture
def fake_gsi(monkeypatch):
    def install(**kwargs) -> FakeGSI:
        fake = FakeGSI(**kwargs)
        monkeypatch.setattr(settings, "offline", False)
        monkeypatch.setattr(settings, "gsi_lidar_coverage_layers", [LAYER])
        monkeypatch.setattr(settings, "gsi_lidar_hillshade_services", [HS_SERVICE])
        monkeypatch.setattr(http_mod, "_transport", httpx.MockTransport(fake))
        return fake
    return install


def _bbox(x0=578050.0, y0=782050.0, size=100.0) -> BBox:
    return BBox(minx=x0, miny=y0, maxx=x0 + size, maxy=y0 + size, crs="EPSG:2157")


def _is_real(path, source: str, bbox: BBox, px: int) -> bool:
    return path == http_mod.image_cache_path(source, bbox, px)


@pytest.mark.parametrize("product", ["hillshade", "lrm", "dtm"])
async def test_products_computed_from_raw_dtm(fake_gsi, product):
    fake_gsi()
    bbox = _bbox()
    path = await GSILiDARDTM(product).fetch_bbox_image(bbox, 100)
    assert _is_real(path, f"gsi_lidar_{product}", bbox, 100)
    arr = np.array(Image.open(path))
    assert arr.shape == (100, 100, 3)
    assert arr.std() > 5  # real structure, not a flat fill


async def test_lrm_shows_the_bank_as_positive(fake_gsi):
    fake_gsi()
    bbox = _bbox()  # 578050..578150 -> ring centre (578100, 782100) is the image centre
    arr = np.array(Image.open(await GSILiDARDTM("lrm").fetch_bbox_image(bbox, 100)))
    # The bank at radius 20 m is red (r > b); the interior centre is not raised.
    on_bank = arr[50, 70]
    assert on_bank[0] > on_bank[2]


async def test_tile_downloaded_once_and_coverage_memoised(fake_gsi):
    fake = fake_gsi()
    await GSILiDARDTM("hillshade").fetch_bbox_image(_bbox(), 64)
    await GSILiDARDTM("lrm").fetch_bbox_image(_bbox(578060, 782060, 80), 64)
    assert fake.count(".zip") == 1
    assert fake.count("/query") == 1  # same 2 km cell -> one coverage query
    assert (gsi.tiles_dir() / "P_578782_dtm.tif").exists()


async def test_cached_image_skips_network(fake_gsi):
    fake = fake_gsi()
    src = GSILiDARDTM("hillshade")
    first = await src.fetch_bbox_image(_bbox(), 64)
    n = len(fake.requests)
    assert await src.fetch_bbox_image(_bbox(), 64) == first
    assert len(fake.requests) == n


async def test_dsm_only_zip_is_rejected_then_stub(fake_gsi, caplog):
    fake = fake_gsi(zip_bytes=_asc_zip(_ring_fort_dtm(), dtm_name=""))
    with caplog.at_level(logging.WARNING):
        path = await GSILiDARDTM("lrm").fetch_bbox_image(_bbox(), 64)
    assert not _is_real(path, "gsi_lidar_lrm", _bbox(), 64)
    assert "no DTM grid" in caplog.text
    # The broken tile is remembered for this process, not re-downloaded.
    await GSILiDARDTM("dtm").fetch_bbox_image(_bbox(), 64)
    assert fake.count(".zip") == 1


async def test_single_unlabelled_grid_is_used(fake_gsi):
    """TII zips hold one GeoTIFF/grid with no 'dtm' in its name."""
    fake_gsi(zip_bytes=_asc_zip(_ring_fort_dtm(), dtm_name="TII_1/TII_1.asc", with_dsm=False))
    path = await GSILiDARDTM("hillshade").fetch_bbox_image(_bbox(), 64)
    assert _is_real(path, "gsi_lidar_hillshade", _bbox(), 64)


async def test_untrusted_download_host_refused(fake_gsi, caplog):
    fake = fake_gsi(features=[_tile_feature(url="https://evil.example/x.zip")])
    with caplog.at_level(logging.WARNING):
        path = await GSILiDARDTM("lrm").fetch_bbox_image(_bbox(), 64)
    assert not _is_real(path, "gsi_lidar_lrm", _bbox(), 64)
    assert fake.count(".zip") == 0
    assert "untrusted host" in caplog.text


async def test_partial_coverage_below_threshold_falls_back(fake_gsi):
    fake_gsi()
    # Mostly east of the 200 m synthetic tile: ~10% covered.
    bbox = BBox(minx=578180, miny=782050, maxx=578380, maxy=782250, crs="EPSG:2157")
    path = await GSILiDARDTM("lrm").fetch_bbox_image(bbox, 64)
    assert not _is_real(path, "gsi_lidar_lrm", bbox, 64)


async def test_hillshade_service_fallback_when_no_dtm_tile(fake_gsi):
    grey = np.full((64, 64), 90, dtype=np.uint8)
    alpha = np.full((64, 64), 255, dtype=np.uint8)
    alpha[:, :8] = 0  # a strip of nodata
    fake = fake_gsi(features=[], hs_png=_png(np.stack([grey, alpha], -1), "LA"))
    bbox = _bbox()
    path = await GSILiDARDTM("hillshade").fetch_bbox_image(bbox, 64)
    assert _is_real(path, "gsi_lidar_hillshade", bbox, 64)
    arr = np.array(Image.open(path))
    assert arr[10, 20, 0] == 90 and arr[10, 2, 0] == 128  # nodata -> neutral grey
    assert fake.count("exportImage") == 1


async def test_empty_hillshade_service_and_no_tiles_gives_stub(fake_gsi, caplog):
    empty = _png(np.zeros((64, 64, 2), dtype=np.uint8), "LA")  # fully transparent
    fake_gsi(features=[], hs_png=empty)
    with caplog.at_level(logging.WARNING):
        path = await GSILiDARDTM("hillshade").fetch_bbox_image(_bbox(), 64)
    assert not _is_real(path, "gsi_lidar_hillshade", _bbox(), 64)
    assert "using STUB image" in caplog.text


async def test_offline_uses_stub_without_requests(fake_gsi, monkeypatch):
    fake = fake_gsi()
    monkeypatch.setattr(settings, "offline", True)
    path = await GSILiDARDTM("hillshade").fetch_bbox_image(_bbox(), 64)
    assert not _is_real(path, "gsi_lidar_hillshade", _bbox(), 64)
    assert fake.requests == []


async def test_network_error_degrades_to_stub(monkeypatch, caplog):
    # conftest's default transport refuses every request.
    monkeypatch.setattr(settings, "offline", False)
    with caplog.at_level(logging.WARNING):
        path = await GSILiDARDTM("lrm").fetch_bbox_image(_bbox(), 64)
    assert path.exists()
    assert "STUB" in caplog.text


async def test_clipped_edge_tile_is_still_square(fake_gsi):
    """Ingest maps 0..tile_px onto the tile extent on both axes, like the stub."""
    fake_gsi()
    bbox = BBox(minx=578050, miny=782050, maxx=578150, maxy=782110, crs="EPSG:2157")
    for product in ("hillshade", "lrm"):
        path = await GSILiDARDTM(product).fetch_bbox_image(bbox, 64)
        assert _is_real(path, f"gsi_lidar_{product}", bbox, 64)
        assert Image.open(path).size == (64, 64)


async def test_hillshade_service_requested_at_true_aspect(fake_gsi):
    hs = _png(np.full((38, 64), 90, dtype=np.uint8), "L")
    fake = fake_gsi(features=[], hs_png=hs)
    bbox = BBox(minx=578050, miny=782050, maxx=578150, maxy=782110, crs="EPSG:2157")
    path = await GSILiDARDTM("hillshade").fetch_bbox_image(bbox, 64)
    assert fake.requests[-1].url.params["size"] == "64,38"
    assert Image.open(path).size == (64, 64)


async def test_padding_does_not_pull_neighbouring_tiles(fake_gsi):
    """An LRM tile flush with a survey-tile edge needs ~30 m of padding from the
    neighbour; that must not cost a second download."""
    x0, y0, _x1, y1 = TILE_BOUNDS
    neighbour = {
        "attributes": {"DATA_URL": "https://gsi.geodata.gov.ie/downloads/LIDAR/N.zip",
                       "DATA_NAME": "N", "RESOLUTION": 1.0},
        "geometry": {"rings": [[[x0 - 200, y0], [x0, y0], [x0, y1], [x0 - 200, y1]]]},
    }
    fake = fake_gsi(features=[_tile_feature(), neighbour])
    bbox = BBox(minx=x0, miny=y0 + 50, maxx=x0 + 100, maxy=y0 + 150, crs="EPSG:2157")
    path = await GSILiDARDTM("lrm").fetch_bbox_image(bbox, 64)
    assert _is_real(path, "gsi_lidar_lrm", bbox, 64)
    assert fake.count("N.zip") == 0 and fake.count("P_578782.zip") == 1

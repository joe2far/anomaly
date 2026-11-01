"""Tailte orthophoto client: off by default, WMS / ArcGIS export when configured."""

import io
import logging

import httpx
import numpy as np
import pytest
from PIL import Image
from pydantic import SecretStr

import anomaly.datasources._http as http_mod
from anomaly.datasources.tailte_orthophoto import TailteOrthophoto
from anomaly.geo import BBox
from anomaly.settings import settings

BBOX = BBox(minx=578000, miny=782000, maxx=578512, maxy=782512, crs="EPSG:2157")


def _png_bytes(w: int = 64, h: int = 64) -> bytes:
    buf = io.BytesIO()
    Image.fromarray(np.full((h, w, 3), (40, 120, 60), dtype=np.uint8)).save(buf, "PNG")
    return buf.getvalue()


@pytest.fixture
def capture(monkeypatch):
    seen: list[httpx.Request] = []

    def install(response: httpx.Response):
        def handler(request):
            seen.append(request)
            return response
        monkeypatch.setattr(settings, "offline", False)
        monkeypatch.setattr(http_mod, "_transport", httpx.MockTransport(handler))
        return seen
    return install


def _real_path(px: int):
    return http_mod.image_cache_path("tailte_orthophoto", BBOX, px)


async def test_unconfigured_is_stub_and_never_calls_network(capture, caplog):
    seen = capture(httpx.Response(500))
    with caplog.at_level(logging.WARNING):
        path = await TailteOrthophoto().fetch_bbox_image(BBOX, 64)
    assert path != _real_path(64) and path.exists()
    assert seen == []
    assert "not configured" in caplog.text


async def test_wms_getmap(capture, monkeypatch):
    seen = capture(httpx.Response(200, content=_png_bytes(),
                                  headers={"content-type": "image/png"}))
    monkeypatch.setattr(settings, "tailte_ortho_url", "https://wms.example/ortho")
    monkeypatch.setattr(settings, "tailte_ortho_layer", "Ortho2023")
    monkeypatch.setattr(settings, "tailte_ortho_username", "joe")
    monkeypatch.setattr(settings, "tailte_ortho_password", SecretStr("pw"))

    path = await TailteOrthophoto().fetch_bbox_image(BBOX, 64)
    assert path == _real_path(64)
    assert np.array(Image.open(path)).shape == (64, 64, 3)
    q = seen[0].url.params
    assert q["REQUEST"] == "GetMap" and q["LAYERS"] == "Ortho2023"
    assert q["CRS"] == "EPSG:2157"
    assert q["BBOX"] == "578000.0,782000.0,578512.0,782512.0"
    assert q["WIDTH"] == "64" and q["HEIGHT"] == "64"
    assert seen[0].headers["authorization"].startswith("Basic ")

    # Second call is served from the cache.
    await TailteOrthophoto().fetch_bbox_image(BBOX, 64)
    assert len(seen) == 1


async def test_arcgis_export_with_token(capture, monkeypatch):
    seen = capture(httpx.Response(200, content=_png_bytes(),
                                  headers={"content-type": "image/png"}))
    monkeypatch.setattr(settings, "tailte_ortho_url", "https://maps.example/rest/Ortho/MapServer")
    monkeypatch.setattr(settings, "tailte_ortho_protocol", "arcgis")
    monkeypatch.setattr(settings, "tailte_ortho_layer", "0")
    monkeypatch.setattr(settings, "tailte_ortho_token", SecretStr("t0ken"))

    path = await TailteOrthophoto().fetch_bbox_image(BBOX, 64)
    assert path == _real_path(64)
    req = seen[0]
    assert req.url.path.endswith("/MapServer/export")
    assert req.url.params["token"] == "t0ken"
    assert req.url.params["bboxSR"] == "2157" and req.url.params["layers"] == "show:0"


async def test_service_exception_falls_back_without_leaking_token(capture, monkeypatch, caplog):
    capture(httpx.Response(200, text="<ServiceExceptionReport>denied</ServiceExceptionReport>",
                           headers={"content-type": "text/xml"}))
    monkeypatch.setattr(settings, "tailte_ortho_url", "https://wms.example/ortho")
    monkeypatch.setattr(settings, "tailte_ortho_token", SecretStr("s3cret"))
    with caplog.at_level(logging.WARNING):
        path = await TailteOrthophoto().fetch_bbox_image(BBOX, 64)
    assert path != _real_path(64) and path.exists()
    assert "STUB" in caplog.text and "s3cret" not in caplog.text


async def test_http_401_falls_back_without_leaking_token(capture, monkeypatch, caplog):
    capture(httpx.Response(401))
    monkeypatch.setattr(settings, "tailte_ortho_url", "https://wms.example/ortho")
    monkeypatch.setattr(settings, "tailte_ortho_token", SecretStr("s3cret"))
    with caplog.at_level(logging.WARNING):
        path = await TailteOrthophoto().fetch_bbox_image(BBOX, 64)
    assert path.exists() and path != _real_path(64)
    assert "HTTP 401" in caplog.text and "s3cret" not in caplog.text

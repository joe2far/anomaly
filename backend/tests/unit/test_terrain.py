"""Terrain derivatives (hillshade / LRM / DTM rendering)."""

import sys

import numpy as np

from anomaly.datasources import terrain


def _plane_rising_east(n: int = 32) -> np.ndarray:
    return np.tile(np.arange(n, dtype=np.float64), (n, 1))  # z = x (1 m per 1 m cell)


def test_hillshade_lit_from_the_side_the_slope_faces():
    dtm = _plane_rising_east()
    # Slope rises to the east, so it faces west: light from the west is brighter.
    from_west = terrain.hillshade(dtm, 1.0, azimuth=270, altitude=35)
    from_east = terrain.hillshade(dtm, 1.0, azimuth=90, altitude=35)
    assert from_west.mean() > from_east.mean()


def test_hillshade_north_is_row_zero():
    n = 32
    # Elevation grows with row index, i.e. rises to the south, so it faces north.
    dtm = np.tile(np.arange(n, dtype=np.float64)[:, None], (1, n))
    from_south = terrain.hillshade(dtm, 1.0, azimuth=180, altitude=35)
    from_north = terrain.hillshade(dtm, 1.0, azimuth=0, altitude=35)
    assert from_north.mean() > from_south.mean()


def test_multi_azimuth_hillshade_shape_and_nodata():
    dtm = _plane_rising_east(16)
    dtm[0, 0] = np.nan
    rgb = terrain.multi_azimuth_hillshade(dtm, 1.0)
    assert rgb.shape == (16, 16, 3) and rgb.dtype == np.uint8
    assert tuple(rgb[0, 0]) == (terrain.NODATA_GREY,) * 3


def _bump(n: int = 101, height: float = 1.0) -> np.ndarray:
    yy, xx = np.mgrid[0:n, 0:n]
    r = np.hypot(xx - n // 2, yy - n // 2)
    return 50.0 + height * np.exp(-(r / 4.0) ** 2) + 0.01 * xx  # bump on a gentle tilt


def test_local_relief_isolates_small_features():
    lrm = terrain.local_relief(_bump(), cell_m=1.0, sigma_m=10.0)
    assert lrm[50, 50] > 0.5          # the mound stands out
    assert abs(lrm[5, 5]) < 0.05      # the regional tilt is removed


def test_local_relief_keeps_nodata_and_ignores_it():
    dtm = _bump()
    dtm[:, :10] = np.nan
    lrm = terrain.local_relief(dtm, cell_m=1.0, sigma_m=10.0)
    assert np.isnan(lrm[:, :10]).all()
    assert np.isfinite(lrm[:, 10:]).all()
    assert lrm[50, 50] > 0.5


def test_local_relief_without_scipy_matches(monkeypatch):
    with_scipy = terrain.local_relief(_bump(), 1.0, 10.0)
    monkeypatch.setitem(sys.modules, "scipy.ndimage", None)  # force ImportError
    fallback = terrain.local_relief(_bump(), 1.0, 10.0)
    assert np.allclose(with_scipy, fallback, atol=0.02)


def test_render_lrm_palette():
    lrm = np.array([[1.0, -1.0, 0.0, np.nan]])
    rgb = terrain.render_lrm(lrm)
    assert rgb[0, 0, 0] > 200 and rgb[0, 0, 2] < 50     # positive -> red
    assert rgb[0, 1, 2] > 200 and rgb[0, 1, 0] < 50     # negative -> blue
    assert tuple(rgb[0, 3]) == (terrain.NODATA_GREY,) * 3


def test_render_dtm_stretch():
    rgb = terrain.render_dtm(np.array([[10.0, 20.0], [15.0, np.nan]]))
    assert rgb[0, 0, 0] == 0 and rgb[0, 1, 0] == 255
    assert rgb[1, 1, 0] == terrain.NODATA_GREY

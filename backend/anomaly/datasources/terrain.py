"""Terrain derivatives from a DTM grid: multi-azimuth hillshade, LRM, plain DTM.

Pure numpy + OpenCV (both core deps). If the optional `lidar` extra is installed,
scipy's gaussian filter is used for the LRM low-pass instead of OpenCV; results
are equivalent to within rounding.

Inputs are float arrays in metres with NaN for nodata, row 0 = north. Cell size is
either one number or (row_m, col_m) for non-square pixels. Outputs are
uint8 RGB arrays ready for `save_png`. NoData renders as neutral grey (128), which
is also "zero residual" in the LRM palette, so gaps never read as features.
"""

from __future__ import annotations

import cv2
import numpy as np

NODATA_GREY = 128

# Light from a half-circle around the NW: keeps the cartographic NW-lit
# convention while not hiding features that run parallel to any one azimuth.
# (Averaging azimuths spread over the full circle would cancel the directional
# term and leave only slope shading.)
HILLSHADE_AZIMUTHS = (225.0, 270.0, 315.0, 360.0)
HILLSHADE_ALTITUDE = 35.0
# Vertical exaggeration + a per-tile 1-99 percentile stretch: Irish pasture is
# flat enough that an unexaggerated hillshade is a near-uniform grey.
HILLSHADE_Z_FACTOR = 2.0

# LRM colour scale saturates at ±this many metres. Fixed (not per-tile) so colour
# means the same height everywhere and flat fields don't get noise amplified.
LRM_CLIP_M = 0.5


Cell = float | tuple[float, float]


def _cells(cell_m: Cell) -> tuple[float, float]:
    return (cell_m, cell_m) if isinstance(cell_m, int | float) else (cell_m[0], cell_m[1])


def _fill_nans(dtm: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    valid = np.isfinite(dtm)
    if not valid.any():
        return np.zeros_like(dtm, dtype=np.float64), valid
    filled = np.where(valid, dtm, float(np.nanmean(dtm))).astype(np.float64)
    return filled, valid


def _gaussian(arr: np.ndarray, sigma_rc: tuple[float, float]) -> np.ndarray:
    try:
        from scipy.ndimage import gaussian_filter
    except ImportError:
        return cv2.GaussianBlur(arr, (0, 0), sigmaX=sigma_rc[1], sigmaY=sigma_rc[0],
                                borderType=cv2.BORDER_REFLECT)
    return gaussian_filter(arr, sigma=sigma_rc, mode="reflect")


def hillshade(dtm: np.ndarray, cell_m: Cell, azimuth: float, altitude: float,
              z_factor: float = 1.0) -> np.ndarray:
    """Single-azimuth hillshade in [0, 1]. Azimuth is the compass direction the
    light comes FROM (0 = north, 90 = east)."""
    z, _ = _fill_nans(dtm)
    dz_drow, dz_dcol = np.gradient(z * z_factor, *_cells(cell_m))
    dz_dx = dz_dcol              # east
    dz_dy = -dz_drow             # north (rows increase southward)
    # Surface normal n = (-dz/dx, -dz/dy, 1); light vector from the azimuth.
    az, alt = np.deg2rad(azimuth), np.deg2rad(altitude)
    lx, ly, lz = np.cos(alt) * np.sin(az), np.cos(alt) * np.cos(az), np.sin(alt)
    shade = (-dz_dx * lx - dz_dy * ly + lz) / np.sqrt(1.0 + dz_dx**2 + dz_dy**2)
    return np.clip(shade, 0.0, 1.0)


def multi_azimuth_hillshade(dtm: np.ndarray, cell_m: Cell) -> np.ndarray:
    valid = np.isfinite(dtm)
    shade = np.mean([hillshade(dtm, cell_m, a, HILLSHADE_ALTITUDE, HILLSHADE_Z_FACTOR)
                     for a in HILLSHADE_AZIMUTHS], axis=0)
    if valid.any():
        lo, hi = np.percentile(shade[valid], [1, 99])
        if hi - lo > 0.02:  # don't blow sensor noise up to full range on dead-flat tiles
            shade = np.clip((shade - lo) / (hi - lo), 0.0, 1.0)
    grey = (shade * 255).round().astype(np.uint8)
    grey[~valid] = NODATA_GREY
    return np.stack([grey] * 3, axis=-1)


def local_relief(dtm: np.ndarray, cell_m: Cell, sigma_m: float) -> np.ndarray:
    """DTM minus its Gaussian low-pass (metres). NaN-aware via normalised convolution."""
    z, valid = _fill_nans(dtm)
    sigma_px = tuple(max(sigma_m / c, 0.5) for c in _cells(cell_m))
    w = valid.astype(np.float64)
    smooth = _gaussian(np.where(valid, z, 0.0), sigma_px) / np.maximum(_gaussian(w, sigma_px), 1e-6)
    lrm = z - smooth
    lrm[~valid] = np.nan
    return lrm


def render_lrm(lrm: np.ndarray, clip_m: float = LRM_CLIP_M) -> np.ndarray:
    """Diverging palette: positive (banks, mounds) red, negative (ditches) blue."""
    valid = np.isfinite(lrm)
    t = np.clip(np.where(valid, lrm, 0.0) / clip_m, -1.0, 1.0)
    r = np.clip(128 + t * 127, 0, 255).astype(np.uint8)
    b = np.clip(128 - t * 127, 0, 255).astype(np.uint8)
    g = (128 - np.abs(t) * 64).astype(np.uint8)
    rgb = np.stack([r, g, b], axis=-1)
    rgb[~valid] = NODATA_GREY
    return rgb


def render_dtm(dtm: np.ndarray) -> np.ndarray:
    """Min-max stretched greyscale elevation."""
    valid = np.isfinite(dtm)
    out = np.full(dtm.shape, NODATA_GREY, dtype=np.uint8)
    if valid.any():
        lo, hi = float(np.nanmin(dtm)), float(np.nanmax(dtm))
        span = hi - lo if hi > lo else 1.0
        out[valid] = ((dtm[valid] - lo) / span * 255).round().astype(np.uint8)
    return np.stack([out] * 3, axis=-1)

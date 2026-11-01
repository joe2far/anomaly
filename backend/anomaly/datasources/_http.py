"""Shared plumbing for network-backed sources: HTTP client, cache paths, PNG output.

Tests swap `_transport` for an `httpx.MockTransport` so no request ever leaves the
process; production leaves it as None (real network).
"""

from __future__ import annotations

import hashlib
import io
import os
from pathlib import Path

import httpx
import numpy as np
from PIL import Image

from anomaly.geo import BBox
from anomaly.settings import settings

# Test hook: set to an httpx.MockTransport to intercept every request.
_transport: httpx.AsyncBaseTransport | None = None


def http_client(**kwargs) -> httpx.AsyncClient:
    headers = {"User-Agent": settings.http_user_agent, **kwargs.pop("headers", {})}
    return httpx.AsyncClient(
        transport=_transport,
        timeout=settings.http_timeout_s,
        follow_redirects=True,
        headers=headers,
        **kwargs,
    )


def image_cache_path(source: str, bbox: BBox, target_px: int, variant: str = "") -> Path:
    """Cache location for a rendered image, keyed on source + bbox + px (+ variant).

    Distinct from the stub cache key so a stub written while offline never masks
    real imagery on the next (online) run."""
    key = hashlib.sha256(
        f"real|{source}|{bbox.minx:.2f}|{bbox.miny:.2f}|{bbox.maxx:.2f}|{bbox.maxy:.2f}"
        f"|{target_px}|{variant}".encode()
    ).hexdigest()[:16]
    return settings.cache_dir / f"{source}-{key}.png"


def output_size(bbox: BBox, target_px: int) -> tuple[int, int]:
    """(width, height) in px. Always target_px square, like the stub: ingest maps
    `bbox_in_tile` pixels to ITM assuming 0..tile_px spans the tile on both axes,
    so clipped edge tiles get slightly non-square pixels rather than a smaller image."""
    del bbox
    return target_px, target_px


def request_size(bbox: BBox, target_px: int) -> tuple[int, int]:
    """(width, height) to ask a remote map service for: long side target_px, true
    aspect, so WMS/ArcGIS don't silently grow the extent to fit a square."""
    w, h = bbox.maxx - bbox.minx, bbox.maxy - bbox.miny
    if w >= h:
        return target_px, max(1, round(target_px * h / w))
    return max(1, round(target_px * w / h)), target_px


def save_png(arr: np.ndarray, out: Path) -> Path:
    """Write a uint8 HxW or HxWx3 array as an RGB PNG, atomically."""
    img = Image.fromarray(arr)
    if img.mode != "RGB":
        img = img.convert("RGB")
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(f".tmp{os.getpid()}.png")
    img.save(tmp, "PNG", optimize=True)
    tmp.replace(out)
    return out


def decode_image(content: bytes) -> Image.Image:
    img = Image.open(io.BytesIO(content))
    img.load()
    return img

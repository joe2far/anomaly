"""Deterministic placeholder imagery.

Until real Tailte/GSI/OSi endpoints are wired up, sources return a procedurally
generated PNG with a watermark that says exactly what it is. This keeps the rest
of the pipeline (tiling, prefilter, analyser, UI) runnable end-to-end.

The image is seeded by bbox + source name so the same tile fetched twice gives
the same bytes — which exercises the cache the way a real endpoint would.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from anomaly.geo import BBox
from anomaly.settings import settings


def _seed_for(source: str, bbox: BBox) -> int:
    raw = f"{source}|{bbox.minx:.1f}|{bbox.miny:.1f}|{bbox.maxx:.1f}|{bbox.maxy:.1f}"
    return int(hashlib.sha256(raw.encode()).hexdigest()[:8], 16)


def make_stub_image(
    source: str, bbox: BBox, target_px: int, palette: str = "rgb"
) -> Path:
    """Render a deterministic placeholder image and cache it on disk."""
    cache_key = hashlib.sha256(
        f"{source}|{bbox.minx:.2f}|{bbox.miny:.2f}|{bbox.maxx:.2f}|{bbox.maxy:.2f}|{target_px}|{palette}".encode()
    ).hexdigest()[:16]
    out = settings.cache_dir / f"{source}-{cache_key}.png"
    if out.exists():
        return out

    rng = np.random.default_rng(_seed_for(source, bbox))
    h = w = target_px

    if palette == "rgb":
        # Vaguely Irish-pasture coloured noise with some smooth low-freq structure.
        base = rng.integers(60, 110, size=(h, w, 3), dtype=np.uint8)
        # Add a sinusoidal "field" pattern so prefilter edge detection has something to find.
        yy, xx = np.mgrid[0:h, 0:w]
        field = (np.sin(xx / 30.0) * np.cos(yy / 35.0) * 25).astype(np.int16)
        base[..., 1] = np.clip(base[..., 1] + field, 30, 200)
        img = Image.fromarray(base, mode="RGB")
    elif palette == "hillshade":
        # Greyscale with a diagonal ridge.
        yy, xx = np.mgrid[0:h, 0:w]
        ridge = (np.sin((xx + yy) / 40.0) * 80 + 128).astype(np.uint8)
        noise = rng.integers(-15, 15, size=(h, w), dtype=np.int16)
        arr = np.clip(ridge.astype(np.int16) + noise, 0, 255).astype(np.uint8)
        img = Image.fromarray(arr, mode="L").convert("RGB")
    elif palette == "lrm":
        # Centred residual; positive=red, negative=blue.
        yy, xx = np.mgrid[0:h, 0:w]
        residual = np.sin(xx / 25.0) * np.sin(yy / 25.0)
        r = np.clip(128 + residual * 80, 0, 255).astype(np.uint8)
        b = np.clip(128 - residual * 80, 0, 255).astype(np.uint8)
        g = np.full_like(r, 128)
        img = Image.fromarray(np.stack([r, g, b], axis=-1), mode="RGB")
    else:
        img = Image.new("RGB", (w, h), color=(120, 120, 120))

    # Watermark — important so we never confuse stub data with real data.
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.load_default()
    except Exception:
        font = None
    label = f"STUB · {source}\nbbox: {bbox.minx:.0f},{bbox.miny:.0f} → {bbox.maxx:.0f},{bbox.maxy:.0f}"
    draw.rectangle([(0, 0), (w, 32)], fill=(0, 0, 0))
    draw.text((6, 4), label, fill=(255, 255, 255), font=font)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "PNG", optimize=True)
    return out

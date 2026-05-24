"""Cheap heuristics to score and drop uninteresting tile-stacks before LLM analysis.

We deliberately keep this fast and cheap — it's the first defence against the
analyser burning subscription minutes on water tiles and uniform forestry.

Per the spec:
- Colour variance on RGB (drop open water, uniform forest)
- Edge density (Canny) on RGB and on hillshade
- Hough circle counts on hillshade — circular features bonus (ringforts)
- LRM standard deviation — high local relief variation is interesting
- Skip urban tiles unless user opts in

Scores compose multiplicatively-ish; we return a [0..1] score plus the list of
reason strings the UI can show in the prefilter chip.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np


@dataclass(frozen=True)
class PrefilterResult:
    score: float           # [0..1]; higher = more interesting
    reasons: list[str]
    skip: bool             # if True, do not analyse
    skip_reason: str | None


def _load(path: Path | None) -> np.ndarray | None:
    if path is None or not path.exists():
        return None
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    return img


def prefilter_tile(
    rgb_path: Path | None,
    hillshade_path: Path | None,
    lrm_path: Path | None,
    *,
    allow_urban: bool = False,
) -> PrefilterResult:
    reasons: list[str] = []
    score_components: list[float] = []

    rgb = _load(rgb_path)
    hs = _load(hillshade_path)
    lrm = _load(lrm_path)

    if rgb is None and hs is None and lrm is None:
        return PrefilterResult(0.0, ["no_imagery"], skip=True, skip_reason="no imagery")

    # --- RGB colour variance & edge density ---
    if rgb is not None:
        std = float(rgb.std())
        # Open water / uniform forestry will have very low std (~5-15); good rural
        # scenes ~40-60.
        score_components.append(_clamp((std - 10) / 40))
        reasons.append(f"rgb_std={std:.1f}")

        gray = cv2.cvtColor(rgb, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 60, 150)
        edge_density = float(edges.mean()) / 255.0
        score_components.append(_clamp(edge_density * 5))
        reasons.append(f"rgb_edges={edge_density:.3f}")

    # --- Hillshade edges & circular features ---
    if hs is not None:
        hgray = cv2.cvtColor(hs, cv2.COLOR_BGR2GRAY)
        hs_edges = cv2.Canny(hgray, 50, 130)
        hs_edge_density = float(hs_edges.mean()) / 255.0
        score_components.append(_clamp(hs_edge_density * 5))
        reasons.append(f"hs_edges={hs_edge_density:.3f}")

        circles = cv2.HoughCircles(
            hgray, cv2.HOUGH_GRADIENT, dp=1.5, minDist=40,
            param1=120, param2=35, minRadius=10, maxRadius=120,
        )
        n_circles = 0 if circles is None else int(circles.shape[1])
        if n_circles > 0:
            # Big bonus — circular features in hillshade are *exactly* what ringforts look like.
            score_components.append(min(1.0, 0.3 + 0.2 * n_circles))
            reasons.append(f"hs_circles={n_circles} (ringfort-like)")

    # --- LRM standard deviation: subtle relief is interesting ---
    if lrm is not None:
        lgray = cv2.cvtColor(lrm, cv2.COLOR_BGR2GRAY).astype(np.float32)
        # An LRM image is centred at 128 so we subtract that before stddev.
        lrm_std = float(np.std(lgray - 128.0))
        score_components.append(_clamp(lrm_std / 60))
        reasons.append(f"lrm_std={lrm_std:.1f}")

    # Compose: average of components, with a small floor.
    if score_components:
        score = sum(score_components) / len(score_components)
    else:
        score = 0.0

    # Urban skip is intentionally NOT done from RGB heuristics — colour balance
    # is too noisy a signal. The proper implementation queries OSi built-up area
    # polygons; that ships once we load OSi townland data into the SMR source
    # registry. Until then we leave urban tiles in (the analyser is good at
    # ignoring obviously-urban content).

    skip = score < 0.1
    return PrefilterResult(
        score=round(score, 3),
        reasons=reasons,
        skip=skip,
        skip_reason="low_signal" if skip else None,
    )


def _clamp(x: float) -> float:
    if x < 0:
        return 0.0
    if x > 1:
        return 1.0
    return float(x)

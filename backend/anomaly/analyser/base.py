"""Analyser protocol — the vision step is pluggable behind this.

Three concrete analysers, all producing the same `TileAnalysis` JSON contract:
1. `ClaudeCodeAnalyser` — writes task files, Claude Code subscription pays
2. `AnthropicAPIAnalyser` — direct API call with structured output
3. `LocalVLMAnalyser` — local Ollama for offline / private operation

The protocol intentionally takes paths (not bytes) for the three image layers so
the analysers don't all have to redo image loading; the Claude Code analyser
needs the path on disk, the API analyser base64-encodes it, the local analyser
posts it to Ollama.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, runtime_checkable

from pydantic import BaseModel, Field

# ---------- IO contract ----------


class TileContext(BaseModel):
    """Everything the analyser needs to know about the tile beyond the images themselves."""

    tile_stack_id: str
    run_id: str
    bbox_itm: list[float]  # [minx, miny, maxx, maxy] in EPSG:2157
    tile_px: int           # square tile size
    jurisdiction: str      # 'ROI' | 'NI' | 'all_ireland'
    # Soft hints for the prompt: what's known about this place already.
    nearby_smr: list[dict] = Field(default_factory=list)


class TileFinding(BaseModel):
    bbox_in_tile: list[int]  # [x1, y1, x2, y2] in tile pixel coords
    category: str
    confidence: float
    description: str
    reasoning: str = ""
    best_evidence: str = "rgb"  # rgb | hillshade | lrm | combined


class TileAnalysis(BaseModel):
    """The unified JSON contract every analyser writes."""

    tile_stack_id: str
    analyser: str
    anomalies: list[TileFinding] = Field(default_factory=list)
    tile_summary: str = ""
    # If the analyser refused (e.g. requested category is out-of-scope) it
    # writes a non-null refusal and an empty anomalies list.
    refusal: str | None = None


# ---------- Protocol ----------


@runtime_checkable
class Analyser(Protocol):
    name: str

    async def analyse_tile(
        self,
        rgb_path: Path | None,
        hillshade_path: Path | None,
        lrm_path: Path | None,
        context: TileContext,
    ) -> TileAnalysis:
        """Run the analyser. Implementations may return immediately (sync analysers
        like the API and local ones) or schedule work and return a stub (the Claude
        Code analyser, which writes a task file and lets the worker fill it in)."""
        ...

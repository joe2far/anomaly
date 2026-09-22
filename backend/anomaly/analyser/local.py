"""LocalVLMAnalyser — Ollama at localhost.

Posts to `/api/chat` with `format=json` so we get a JSON string back, which we
then parse against the same `TileAnalysis` schema. Default model qwen2-vl:7b is
small enough to run on a workstation GPU and supports image inputs.
"""

from __future__ import annotations

import base64
import json
from pathlib import Path

import httpx

from anomaly.analyser.base import TileAnalysis, TileContext, TileFinding
from anomaly.settings import settings


def _load_prompt() -> str:
    prompt_path = Path("claude_code/prompts/tile_analysis.md")
    if prompt_path.exists():
        return prompt_path.read_text()
    return "Identify anomalies in the supplied Irish landscape imagery and respond with JSON."


class LocalVLMAnalyser:
    name = "local"

    async def analyse_tile(
        self,
        rgb_path: Path | None,
        hillshade_path: Path | None,
        lrm_path: Path | None,
        context: TileContext,
    ) -> TileAnalysis:
        images: list[str] = []
        for path in (rgb_path, hillshade_path, lrm_path):
            if path is None:
                continue
            images.append(base64.b64encode(Path(path).read_bytes()).decode())

        prompt = _load_prompt()
        user_text = (
            "Three layers attached: RGB orthophoto, multi-azimuth hillshade, LRM. "
            f"ITM bbox {context.bbox_itm}, jurisdiction {context.jurisdiction}. "
            "Reply with JSON: { anomalies: [...], tile_summary: '...' } per the schema in the system prompt."
        )

        body = {
            "model": settings.ollama_model,
            "stream": False,
            "format": "json",
            "messages": [
                {"role": "system", "content": prompt},
                {"role": "user", "content": user_text, "images": images},
            ],
        }

        url = f"{settings.ollama_url.rstrip('/')}/api/chat"
        async with httpx.AsyncClient(timeout=120) as client:
            r = await client.post(url, json=body)
            r.raise_for_status()
            response = r.json()

        raw = response.get("message", {}).get("content", "{}")
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return TileAnalysis(
                tile_stack_id=context.tile_stack_id,
                analyser=self.name,
                anomalies=[],
                tile_summary="",
                refusal=f"Local VLM returned non-JSON: {raw[:200]}",
            )

        return TileAnalysis(
            tile_stack_id=context.tile_stack_id,
            analyser=self.name,
            anomalies=[TileFinding(**a) for a in data.get("anomalies", []) if isinstance(a, dict)],
            tile_summary=data.get("tile_summary", ""),
        )

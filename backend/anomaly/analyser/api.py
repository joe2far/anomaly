"""AnthropicAPIAnalyser — uses the Anthropic SDK directly.

Reads `ANOMALY_ANTHROPIC_API_KEY` from env. Sends the three images via the
multimodal content API and requests structured output via tool use so the model
returns the same JSON schema the Claude Code worker writes.

This file is only imported when the analyser is actually selected (see
`get_analyser`), so the runtime cost of importing `anthropic` is paid only by
users of that mode.
"""

from __future__ import annotations

import base64
import json
from pathlib import Path

from anomaly.analyser.base import TileAnalysis, TileContext, TileFinding
from anomaly.settings import settings

_TOOL = {
    "name": "report_tile_analysis",
    "description": "Report anomalies found in the supplied tile imagery.",
    "input_schema": {
        "type": "object",
        "properties": {
            "anomalies": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "bbox_in_tile": {"type": "array", "items": {"type": "integer"}, "minItems": 4, "maxItems": 4},
                        "category": {"type": "string"},
                        "confidence": {"type": "number"},
                        "description": {"type": "string"},
                        "reasoning": {"type": "string"},
                        "best_evidence": {"type": "string", "enum": ["rgb", "hillshade", "lrm", "combined"]},
                    },
                    "required": ["bbox_in_tile", "category", "confidence", "description"],
                },
            },
            "tile_summary": {"type": "string"},
        },
        "required": ["anomalies", "tile_summary"],
    },
}


def _load_prompt() -> str:
    prompt_path = Path("claude_code/prompts/tile_analysis.md")
    if prompt_path.exists():
        return prompt_path.read_text()
    return "Identify any anomalies in the supplied Irish landscape imagery."


class AnthropicAPIAnalyser:
    name = "api"

    def __init__(self) -> None:
        try:
            import anthropic  # noqa: F401
        except ImportError as e:
            raise RuntimeError(
                "anthropic SDK is not installed. Add the 'anthropic' dependency or "
                "pick a different analyser (ANOMALY_ANALYSER=claude_code|local)."
            ) from e
        if not settings.anthropic_api_key:
            raise RuntimeError(
                "ANOMALY_ANTHROPIC_API_KEY is not set. Add it to .env or pick another analyser."
            )

    async def analyse_tile(
        self,
        rgb_path: Path | None,
        hillshade_path: Path | None,
        lrm_path: Path | None,
        context: TileContext,
    ) -> TileAnalysis:
        import anthropic

        client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
        prompt = _load_prompt()

        content: list[dict] = []
        for label, path in (("RGB orthophoto", rgb_path), ("Hillshade", hillshade_path), ("LRM", lrm_path)):
            if path is None:
                continue
            content.append({"type": "text", "text": f"Layer: {label}"})
            content.append(
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": base64.b64encode(Path(path).read_bytes()).decode(),
                    },
                }
            )
        content.append(
            {
                "type": "text",
                "text": (
                    f"Context (ITM bbox {context.bbox_itm}, jurisdiction {context.jurisdiction}). "
                    f"Nearby SMR records: {json.dumps(context.nearby_smr)}. "
                    "Call the report_tile_analysis tool with your findings."
                ),
            }
        )

        msg = await client.messages.create(
            model=settings.anthropic_model,
            max_tokens=2048,
            system=prompt,
            messages=[{"role": "user", "content": content}],
            tools=[_TOOL],
            tool_choice={"type": "tool", "name": "report_tile_analysis"},
        )

        for block in msg.content:
            if getattr(block, "type", None) == "tool_use" and block.name == "report_tile_analysis":
                data = block.input
                return TileAnalysis(
                    tile_stack_id=context.tile_stack_id,
                    analyser=self.name,
                    anomalies=[TileFinding(**a) for a in data.get("anomalies", [])],
                    tile_summary=data.get("tile_summary", ""),
                )

        # If the model returned text instead of a tool call, surface that as a refusal.
        return TileAnalysis(
            tile_stack_id=context.tile_stack_id,
            analyser=self.name,
            anomalies=[],
            tile_summary="",
            refusal="Model did not return a tool call",
        )

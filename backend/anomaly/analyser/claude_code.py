"""ClaudeCodeAnalyser — task-file dance.

This is the novel runtime. The backend doesn't call any API. Instead, for each
tile-stack:

1. The backend writes `./data/runs/<run_id>/pending/<task_id>.json` describing
   the task (paths to the three layer images, bbox, prompt reference).
2. The user — in a separate Claude Code window — runs `/analyse`. That slash
   command (defined in `.claude/commands/analyse.md`) reads pending tasks, looks
   at the three images, and writes results to
   `./data/runs/<run_id>/completed/<task_id>.json`, then moves the source task
   from `pending/` to `processed/`.
3. The pipeline's ingester picks up files appearing in `completed/` and updates
   the DB live.

The contract is the JSON shape in `analyser.base.TileAnalysis`. Anything that
writes a valid result file is a valid worker — Claude Code is one of them, but
you could write a CLI worker, a service, or a different model behind the same
contract.

`analyse_tile` returns a stub `TileAnalysis` with refusal=None and no anomalies
to mean "I've scheduled it; check back later". The ingester replaces the row
when results land.
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path

from anomaly.analyser.base import TileAnalysis, TileContext


def _run_dirs(run_id: str) -> tuple[Path, Path, Path]:
    # Resolve settings lazily so tests that reload the settings module see the
    # patched value. Module-level capture would freeze the original.
    from anomaly.settings import settings
    base = settings.runs_dir / run_id
    pending = base / "pending"
    completed = base / "completed"
    processed = base / "processed"
    for d in (pending, completed, processed):
        d.mkdir(parents=True, exist_ok=True)
    return pending, completed, processed


def task_dirs_for(run_id: str) -> dict[str, Path]:
    pending, completed, processed = _run_dirs(run_id)
    return {"pending": pending, "completed": completed, "processed": processed}


class ClaudeCodeAnalyser:
    """Schedules tile analysis as task files on disk for a Claude Code worker.

    No network calls. No API keys. The user's Claude Code subscription is what
    runs the inference, picked up by the `/analyse` slash command in this repo.
    """

    name = "claude_code"

    PROMPT_REL = "claude_code/prompts/tile_analysis.md"

    async def analyse_tile(
        self,
        rgb_path: Path | None,
        hillshade_path: Path | None,
        lrm_path: Path | None,
        context: TileContext,
    ) -> TileAnalysis:
        pending, _, _ = _run_dirs(context.run_id)
        task_id = uuid.uuid4().hex[:12]
        task_path = pending / f"{task_id}.json"

        # Paths in the task file are relative to the project root so the worker
        # (Claude Code running in the same repo) can resolve them without env vars.
        task_payload = {
            "task_id": task_id,
            "tile_stack_id": context.tile_stack_id,
            "run_id": context.run_id,
            "prompt_path": self.PROMPT_REL,
            "images": {
                "rgb": _rel(rgb_path) if rgb_path else None,
                "hillshade": _rel(hillshade_path) if hillshade_path else None,
                "lrm": _rel(lrm_path) if lrm_path else None,
            },
            "context": {
                "bbox_itm": context.bbox_itm,
                "tile_px": context.tile_px,
                "jurisdiction": context.jurisdiction,
                "nearby_smr": context.nearby_smr,
            },
            "output_schema": {
                "tile_stack_id": "string — echo back the value from context",
                "analyser": "string — must be 'claude_code'",
                "anomalies": [
                    {
                        "bbox_in_tile": "[x1,y1,x2,y2] integers, 0..tile_px",
                        "category": "ringfort | fulacht_fiadh | enclosure | barrow | "
                        "earthwork | field_system | vegetation_mark | "
                        "geometric_anomaly | structure | dumping | geological | "
                        "ground_impression | other",
                        "confidence": "float 0..1",
                        "description": "short factual summary",
                        "reasoning": "longer reasoning across layers",
                        "best_evidence": "rgb | hillshade | lrm | combined",
                    }
                ],
                "tile_summary": "one-line natural-language summary of the tile",
            },
        }
        task_path.write_text(json.dumps(task_payload, indent=2))

        return TileAnalysis(
            tile_stack_id=context.tile_stack_id,
            analyser=self.name,
            anomalies=[],
            tile_summary="scheduled — awaiting Claude Code worker",
        )


def _rel(p: Path) -> str:
    """Project-root-relative string so task files survive being read from any cwd."""
    try:
        return str(p.resolve().relative_to(Path.cwd().resolve()))
    except ValueError:
        return str(p)

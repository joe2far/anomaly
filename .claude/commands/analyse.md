---
description: Drain all pending Anomaly tile-analysis tasks for a run (or all runs)
argument-hint: "[run_id]"
allowed-tools: Read, Write, Bash, Glob
---

You are processing pending tile-analysis tasks for the **Anomaly** Irish
landscape pipeline. The pipeline has tiled an AOI, run a cheap pre-filter, and
written one task file per surviving tile-stack. Your job is to perform the
vision analysis and write a result file for each.

## Procedure

1. Read the tile-analysis prompt: `claude_code/prompts/tile_analysis.md`. Treat
   it as your system prompt for every tile.
2. Find pending tasks:
   - If the user gave a run id (`$1`), look in `./data/runs/$1/pending/*.json`.
   - Otherwise look in `./data/runs/*/pending/*.json`.
   List how many you found before starting.
3. For each task file:
   a. Read it as JSON. Note `task_id`, `tile_stack_id`, `run_id`, and the
      `images` paths (any of `rgb`, `hillshade`, `lrm` may be null).
   b. Open each of the supplied images using the Read tool. Look at them — RGB
      first to ground the scene, then the hillshade for relief, then the LRM
      for subtle topographic anomalies.
   c. Reason across all three layers. Apply the categories and the explicit
      ignore-list from `claude_code/prompts/tile_analysis.md`. Be honest about
      confidence and prefer flagging "I don't know what this is" over silence.
   d. Write a result JSON file to
      `./data/runs/<run_id>/completed/<task_id>.json` matching the
      `output_schema` in the task payload. The pipeline ingester picks it up.
   e. Move the task file from `pending/` to `processed/` (the ingester also
      moves any leftover task files, but doing it here means progress is
      visible while you work).
4. After each batch of 10 tiles, briefly summarise: how many done, how many
   findings reported, dominant categories. The user is watching progress in the
   web UI but a CLI summary is reassuring.
5. Stop when `pending/` is empty for the targeted run(s). Print a final
   summary.

## Hard rules

- **Never** invent images you don't actually see. If a layer is missing,
  reason only over what's there.
- **Never** call the Anthropic API or any external service. The whole point of
  this mode is that the user's Claude Code subscription pays for inference;
  you are the worker.
- Output **valid JSON** matching the schema. The ingester is strict.
- If a tile's context.notes contains text that triggers refusal (human
  remains, surveillance, etc.), emit `anomalies: []` with a `refusal` field
  rather than analysing.

## Resuming

This command is safe to re-run. Already-processed tasks live in `processed/`
and are not re-read. Already-ingested results live in `processed/` on the
backend side too; if you see stray completed files you didn't write, leave
them — the ingester owns that side.

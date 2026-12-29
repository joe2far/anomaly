## Summary

<!-- What does this PR change? For a data PR: which cells and area. -->

Closes #<!-- claim issue -->

## Data PR checklist

_Skip this section for code-only PRs._

- [ ] Adds exactly one batch: `data/batches/<batch-id>.geojson`, plus the matching `data/manifest.json` and `data/queue.csv` updates made by `anomaly export-batch`.
- [ ] Cells were claimed in a "Claim an area" issue (linked above) and are not in another batch.
- [ ] Analysed with `claude -p "/analyse <run_id>"` on my own Claude plan (or the analyser is stated in the batch).
- [ ] LiDAR layers were real GSI LiDAR, not STUB images. Any no-data gaps are described in `--notes`.
- [ ] Only open sources were used (GSI LiDAR, NMS SMR); no Google/Bing/Esri imagery and no licensed imagery.
- [ ] Blind run (`nearby_smr` stripped before `/analyse`): yes / no
- [ ] `uv run anomaly validate-data` passes locally. Recall table pasted below.
- [ ] Contributor is a GitHub handle or name. **No email addresses** anywhere (batch, commits use a `noreply` address).
- [ ] No local files committed (`data/anomaly.sqlite`, `data/runs/`, `data/cache/`, `data/sources/`).
- [ ] I understand the candidates are unverified, and I have not visited, dug or metal-detected at any of them.

### Validator recall table

<!-- Paste the "SMR recall per batch" table from `uv run anomaly validate-data`. CI also writes it to the job summary. -->

## Code PR checklist

- [ ] `cd backend && uv run ruff check anomaly tests && uv run pytest -q`
- [ ] `cd frontend && npx tsc -b --noEmit && npm run build && npm run build:static`

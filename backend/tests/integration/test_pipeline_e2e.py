"""End-to-end pipeline test on stub data.

Verifies the entire flow (create run → write task files → simulate Claude Code
worker by hand-writing a result file → ingest → aggregate → rank) without any
network calls and without depending on the real Claude Code worker.

The tests reach for `engine` / `settings` via accessor helpers because conftest
reloads those modules per-test to point at a tmp dir; capturing them at module
top level would give the unpatched originals.
"""

import json

import pytest
from sqlmodel import Session, select

from anomaly.db.models import Finding, Run, RunStatus, TileStack
from anomaly.pipeline.aggregator import aggregate_run
from anomaly.pipeline.ingest import apply_smr_matches, ingest_completed_results
from anomaly.pipeline.runner import RunSpec, start_run


def _current_engine():
    import anomaly.db.session as sess
    return sess.engine


def _current_settings():
    import anomaly.settings as ms
    return ms.settings


def _init_db():
    import anomaly.db.session as sess
    sess.init_db()


def _square_aoi_near_rathcroghan() -> dict:
    """Small ~400m square AOI in Co. Roscommon, near Rathcroghan."""
    return {
        "type": "Polygon",
        "coordinates": [[
            [-8.294, 53.773],
            [-8.290, 53.773],
            [-8.290, 53.776],
            [-8.294, 53.776],
            [-8.294, 53.773],
        ]],
    }


def _make_session():
    """SQLModel session with expire_on_commit=False so test assertions can
    read attributes after a commit without re-querying."""
    return Session(_current_engine(), expire_on_commit=False)


@pytest.mark.asyncio
async def test_full_pipeline_with_simulated_worker():
    _init_db()
    with _make_session() as session:
        spec = RunSpec(label="rathcroghan-test", aoi_geojson=_square_aoi_near_rathcroghan())
        run = await start_run(session, spec)
        run_id = run.id
        assert run.status == RunStatus.PENDING
        assert run.tile_count >= 1

    s = _current_settings()
    pending_dir = s.runs_dir / run_id / "pending"
    completed_dir = s.runs_dir / run_id / "completed"
    task_files = list(pending_dir.glob("*.json"))
    assert task_files, "pipeline should have written at least one task file"

    # Pick a surviving tile-stack and pretend a worker analysed it.
    with _make_session() as session:
        tile_stacks = list(
            session.exec(
                select(TileStack).where(TileStack.run_id == run_id, TileStack.skipped == False)  # noqa: E712
            ).all()
        )
    assert tile_stacks, "expected at least one un-skipped tile stack"
    target = tile_stacks[0]

    payload = {
        "task_id": target.id,
        "tile_stack_id": target.id,
        "analyser": "claude_code",
        "anomalies": [
            {
                "bbox_in_tile": [200, 200, 320, 320],
                "category": "ringfort",
                "confidence": 0.8,
                "description": "Circular bank ~35m diameter, single ring",
                "reasoning": "Visible in hillshade; soft cropmark in RGB",
                "best_evidence": "combined",
            }
        ],
        "tile_summary": "One notable circular feature near tile centre",
    }
    (completed_dir / f"{target.id}.json").write_text(json.dumps(payload))

    with _make_session() as session:
        ingest_result = await ingest_completed_results(session, run_id)
        assert ingest_result.new_findings == 1
        await apply_smr_matches(session, run_id)
        survivors = aggregate_run(session, run_id)
        assert survivors == 1

        findings = list(session.exec(select(Finding).where(Finding.run_id == run_id)).all())
        assert len(findings) == 1
        f = findings[0]
        # Rathcroghan fixture point is ~150m from the AOI centre, so this finding
        # may or may not match depending on geometry — we only assert score>0 here.
        assert f.score > 0


@pytest.mark.asyncio
async def test_refused_aoi_returns_refused_status():
    _init_db()
    with _make_session() as session:
        spec = RunSpec(
            label="bad request",
            aoi_geojson=_square_aoi_near_rathcroghan(),
            notes="I want to metal-detect on this site",
        )
        run = await start_run(session, spec)
        assert run.status == RunStatus.REFUSED
        assert run.refusal_reason is not None


@pytest.mark.asyncio
async def test_aoi_outside_ireland_rejected():
    _init_db()
    london = {
        "type": "Polygon",
        "coordinates": [[
            [-0.15, 51.50],
            [-0.12, 51.50],
            [-0.12, 51.52],
            [-0.15, 51.52],
            [-0.15, 51.50],
        ]],
    }
    with _make_session() as session:
        with pytest.raises(ValueError):
            await start_run(session, RunSpec(label="london", aoi_geojson=london))

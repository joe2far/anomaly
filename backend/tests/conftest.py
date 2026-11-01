"""Shared test fixtures.

The singleton `settings` object is created at first import; reloading the whole
`anomaly` package between tests would also re-register SQLModel tables and
trigger 'Table already defined' errors. So instead we:

1. Set ANOMALY_* env vars on the process.
2. Patch the live `settings` object's `data_dir` and `db_path` attributes so
   anything that already captured `settings` sees the right paths.
3. Rebuild the SQLAlchemy engine to point at the new DB path.

This keeps the module graph stable while still isolating each test."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest


@pytest.fixture(autouse=True)
def _isolated_data_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_path = tmp_path / "anomaly.sqlite"
    monkeypatch.setenv("ANOMALY_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("ANOMALY_DB_PATH", str(db_path))
    monkeypatch.setenv("ANOMALY_ANALYSER", "claude_code")

    # Import lazily so the first import picks up the env vars.
    import anomaly.settings as settings_module
    # Patch the live singleton — every module that captured `settings` sees the change.
    monkeypatch.setattr(settings_module.settings, "data_dir", tmp_path)
    monkeypatch.setattr(settings_module.settings, "db_path", db_path)
    # Network-free by default: every real source degrades to its stub. Tests of
    # the real clients flip this off and install an httpx.MockTransport instead.
    monkeypatch.setattr(settings_module.settings, "offline", True)
    for name in ("tailte_ortho_url", "tailte_ortho_token", "tailte_ortho_username",
                 "tailte_ortho_password"):
        monkeypatch.setattr(settings_module.settings, name, None)

    import anomaly.datasources._http as http_mod
    import anomaly.datasources.gsi_lidar as gsi_mod
    import anomaly.datasources.tailte_orthophoto as tailte_mod

    def _no_network(request):
        raise httpx.ConnectError(f"network disabled in tests: {request.url}", request=request)

    # Belt and braces: even with offline=False nothing reaches the real network
    # unless a test installs its own MockTransport.
    monkeypatch.setattr(http_mod, "_transport", httpx.MockTransport(_no_network))
    # Per-process memo state must not leak between tests.
    monkeypatch.setattr(gsi_mod, "_coverage_memo", {})
    monkeypatch.setattr(gsi_mod, "_tile_locks", {})
    monkeypatch.setattr(gsi_mod, "_failed_tiles", {})
    monkeypatch.setattr(tailte_mod, "_warned_unconfigured", False)

    # Rebuild the SQLAlchemy engine to point at the new DB. SQLModel metadata is
    # global and re-using it is fine; only the engine connection string changes.
    from sqlmodel import create_engine

    import anomaly.db.session as sess
    new_engine = create_engine(
        f"sqlite:///{db_path}",
        echo=False,
        connect_args={"check_same_thread": False},
    )
    monkeypatch.setattr(sess, "engine", new_engine)
    # `anomaly.db.__init__` re-exports engine; patch that too so `from anomaly.db import engine` works.
    import anomaly.db as db_pkg
    monkeypatch.setattr(db_pkg, "engine", new_engine, raising=False)

    yield

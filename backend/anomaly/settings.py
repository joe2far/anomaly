"""Centralised runtime config.

All env-tunable knobs land here so the rest of the codebase imports `settings`
rather than reading `os.environ` directly.

The default `data_dir` is anchored to the **repo root** (two levels above this
file), not the current working directory. That matters because the backend
typically runs with cwd=`backend/` (uvicorn) while the Claude Code worker runs
from the project root via `/analyse`. Without anchoring, the two processes
would write to and read from different `./data/` directories — a foot-gun.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

AnalyserName = Literal["claude_code", "api", "local"]

# Anchor: <repo>/backend/anomaly/settings.py → repo root is .parents[2]
_REPO_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_DATA_DIR = _REPO_ROOT / "data"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="ANOMALY_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Storage — anchored to the repo root, not cwd. Override via ANOMALY_DATA_DIR.
    data_dir: Path = Field(default=_DEFAULT_DATA_DIR)
    db_path: Path = Field(default=_DEFAULT_DATA_DIR / "anomaly.sqlite")

    # Pipeline limits
    max_aoi_km2: float = 25.0
    rgb_tile_px: int = 512
    rgb_target_m_per_px: float = 0.25
    lidar_target_m_per_px: float = 1.0
    dedup_radius_m: float = 20.0
    smr_match_radius_m: float = 50.0

    # Analyser selection
    analyser: AnalyserName = "claude_code"

    # Direct-API analyser (only consulted when ANALYSER=api)
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-sonnet-4-5"

    # Local VLM (Ollama) analyser (only consulted when ANALYSER=local)
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2-vl:7b"

    # Geocoder
    nominatim_url: str = "https://nominatim.openstreetmap.org"
    nominatim_user_agent: str = "Anomaly/0.1 (https://github.com/local/anomaly)"

    @property
    def runs_dir(self) -> Path:
        return self.data_dir / "runs"

    @property
    def cache_dir(self) -> Path:
        return self.data_dir / "cache"

    @property
    def sources_dir(self) -> Path:
        return self.data_dir / "sources"

    def ensure_dirs(self) -> None:
        for p in (self.data_dir, self.runs_dir, self.cache_dir, self.sources_dir):
            p.mkdir(parents=True, exist_ok=True)


settings = Settings()

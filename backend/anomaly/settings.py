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

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

AnalyserName = Literal["claude_code", "api", "local"]
OrthoProtocol = Literal["wms", "arcgis"]
HillshadeFrom = Literal["dtm", "service"]

_GSI_SERVER = "https://gsi.geodata.gov.ie/server/rest/services/Lidar"
_GSI_IMAGEHOST = "https://gsi.geodata.gov.ie/imagehost/rest/services/Lidar"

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

    # --- Data sources (M2) ---------------------------------------------------
    # Every network source falls back to the watermarked STUB image (with a logged
    # warning) when it is disabled, unconfigured, offline or outside coverage.
    # ANOMALY_OFFLINE=true forces stubs everywhere; the test suite sets it.
    offline: bool = False
    http_timeout_s: float = 60.0
    http_user_agent: str = "Anomaly/0.1 (local research tool)"

    # GSI LiDAR (open, CC BY 4.0). Raw DTM tiles are found via the coverage
    # FeatureServer layers below (field DATA_URL -> zip with an ASCII-grid DTM),
    # downloaded once into data/cache/gsi_lidar_tiles/, and hillshade/LRM are
    # computed locally. List values are JSON in env, e.g.
    # ANOMALY_GSI_LIDAR_COVERAGE_LAYERS='["https://.../FeatureServer/0"]'
    gsi_lidar_enabled: bool = True
    gsi_lidar_coverage_layers: list[str] = Field(default_factory=lambda: [
        f"{_GSI_SERVER}/IE_GSI_LiDAR_Coverage_GSI_DCHG_DP_IE26_ITM/FeatureServer/0",
        f"{_GSI_SERVER}/IE_GSI_LiDAR_Coverage_OPW_IE26_ITM/FeatureServer/3",
        f"{_GSI_SERVER}/IE_GSI_LiDAR_Coverage_TII_IE26_ITM/FeatureServer/0",
        f"{_GSI_SERVER}/IE_GSI_LiDAR_Coverage_WH_CoCo_IE26_ITM/FeatureServer/0",
    ])
    # Pre-rendered GSI hillshade ImageServers, tried in order. Used for the
    # hillshade layer where no raw DTM tile is downloadable (e.g. GSI Phase 2,
    # whose coverage index needs a token but whose hillshade service is open).
    gsi_lidar_hillshade_services: list[str] = Field(default_factory=lambda: [
        f"{_GSI_IMAGEHOST}/IE_GSI_LiDAR_DTM_HS_GSI_DCHG_DP_MS_IE26_ITM_MH_TIFF/ImageServer",
        f"{_GSI_IMAGEHOST}/IE_GSI_LiDAR_DTM_HS_GSI_Phase2_1m_IE26_ITM_MH_TIFF/ImageServer",
        f"{_GSI_IMAGEHOST}/IE_GSI_LiDAR_DTM_HS_OPW_2m_IE26_ITM_MH_TIFF/ImageServer",
        f"{_GSI_IMAGEHOST}/IE_GSI_LiDAR_DTM_HS_TII_2m_IE26_ITM_MH_TIFF/ImageServer",
        f"{_GSI_IMAGEHOST}/IE_GSI_LiDAR_DTM_HS_WMCoCo_25cm_Westmeath_ITM_MH_TIFF/ImageServer",
    ])
    gsi_lidar_hillshade_from: HillshadeFrom = "dtm"   # try raw DTM first, then services
    gsi_lidar_min_coverage: float = 0.25   # below this valid-pixel share -> stub
    gsi_lidar_max_tile_mb: float = 300.0   # refuse bigger zip downloads
    gsi_lidar_download_hosts: list[str] = Field(default_factory=lambda: ["gsi.geodata.gov.ie"])
    lrm_sigma_m: float = 10.0              # Gaussian low-pass for the local relief model

    # NMS SMR (open, CC BY 4.0) — source for `anomaly fetch-smr`.
    smr_feature_url: str = (
        "https://services-eu1.arcgis.com/HyjXgkV6KGMSF3jt/arcgis/rest/services/"
        "SMROpenData/FeatureServer/0"
    )

    # Tailte Éireann orthophoto. LICENSED, not open: OFF (stub) until a URL is set.
    # protocol=wms -> WMS 1.3.0 GetMap; protocol=arcgis -> MapServer/ImageServer export.
    tailte_ortho_url: str | None = None
    tailte_ortho_protocol: OrthoProtocol = "wms"
    tailte_ortho_layer: str | None = None
    tailte_ortho_crs: str = "EPSG:2157"
    tailte_ortho_format: str = "image/png"
    tailte_ortho_username: str | None = None
    tailte_ortho_password: SecretStr | None = None
    tailte_ortho_token: SecretStr | None = None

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

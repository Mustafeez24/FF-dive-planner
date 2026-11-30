import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _origins() -> list[str]:
    raw = os.environ.get("FF_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000,https://ff-dive-planner-frontend.onrender.com")
    return [o.strip() for o in raw.split(",") if o.strip()]


@dataclass(frozen=True)
class Settings:
    data_dir: Path = field(default_factory=lambda: Path(os.environ.get("FF_APP_DATA_DIR", ROOT / "output" / "app")))
    sample_bookings: Path = ROOT / "data" / "sample_bookings.csv"
    rules_path: Path = ROOT / "config" / "rules.toml"
    max_upload_bytes: int = 2 * 1024 * 1024
    cors_origins: list[str] = field(default_factory=_origins)

"""Application settings, read from environment variables or backend/.env.

A tiny built-in .env loader is used so no extra dependency is required yet.
"""
import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]


def _load_env_file(path: Path) -> None:
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env_file(BACKEND_DIR / ".env")


class Settings:
    app_name: str = "Spenit API"
    app_version: str = "0.1.0"
    api_prefix: str = "/api/v1"
    database_url: str = os.getenv("DATABASE_URL", f"sqlite:///{BACKEND_DIR / 'spenit.db'}")
    cors_origins: list[str] = [
        o.strip()
        for o in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if o.strip()
    ]
    # Used later for auth tokens. Must be overridden outside local development.
    secret_key: str = os.getenv("SECRET_KEY", "change-me-in-local-env")


settings = Settings()

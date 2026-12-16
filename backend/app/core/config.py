"""Application settings, read from environment variables or backend/.env.

A tiny built-in .env loader is used so no extra dependency is required.
"""
import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]

# Values that must never be used as a JWT signing secret.
_PLACEHOLDER_SECRETS = {
    "",
    "change-me",
    "change-me-in-local-env",
    "changeme",
    "secret",
    "your-secret-key",
    "replace-with-a-long-random-string",
}
MIN_SECRET_LENGTH = 32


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


class SettingsError(RuntimeError):
    """Raised when required configuration is missing or unsafe."""


class Settings:
    app_name: str = "Spenit API"
    app_version: str = "0.2.0"
    api_prefix: str = "/api/v1"
    database_url: str = os.getenv("DATABASE_URL", f"sqlite:///{BACKEND_DIR / 'spenit.db'}")
    cors_origins: list[str] = [
        o.strip()
        for o in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if o.strip()
    ]
    # JWT signing secret: no default on purpose. Set SECRET_KEY in backend/.env.
    secret_key: str = os.getenv("SECRET_KEY", "")
    jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    access_token_expire_minutes: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

    def validate(self) -> None:
        """Fail fast on missing, placeholder or weak secrets."""
        key = self.secret_key.strip()
        if key.lower() in _PLACEHOLDER_SECRETS or key.lower().startswith("replace-with"):
            raise SettingsError(
                "SECRET_KEY is missing or a placeholder. Generate one with "
                '`python -c "import secrets; print(secrets.token_urlsafe(48))"` '
                "and put it in backend/.env"
            )
        if len(key) < MIN_SECRET_LENGTH:
            raise SettingsError(f"SECRET_KEY must be at least {MIN_SECRET_LENGTH} characters long")
        if self.jwt_algorithm not in {"HS256", "HS384", "HS512"}:
            raise SettingsError("JWT_ALGORITHM must be HS256, HS384 or HS512")
        if self.access_token_expire_minutes <= 0:
            raise SettingsError("ACCESS_TOKEN_EXPIRE_MINUTES must be positive")


settings = Settings()

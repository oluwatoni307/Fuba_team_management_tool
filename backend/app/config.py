import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

DEV_SECRET = "dev-only-secret-change-me"
DEFAULT_FRONTEND = str(Path(__file__).resolve().parents[2] / "frontend" / "dist")
MB = 1024 * 1024


def clean_database_url(url: str) -> str:
    """Hosts hand out postgres:// or postgresql://; SQLAlchemy needs to be told to use psycopg."""
    for old in ("postgres://", "postgresql://"):
        if url.startswith(old):
            return "postgresql+psycopg://" + url[len(old):]
    return url


@dataclass(frozen=True)
class Settings:
    env: str
    database_url: str
    secret_key: str
    cookie_secure: bool
    storage_backend: str
    storage_dir: str
    s3_bucket: str
    s3_endpoint: str
    s3_region: str
    serverless: bool
    cron_secret: str
    lazy_schedule: bool
    max_upload_bytes: int
    scheduler_enabled: bool
    scheduler_interval: int
    frontend_dir: str


def _flag(name: str, default: str) -> bool:
    return os.environ.get(name, default).lower() in ("1", "true", "yes")


@lru_cache
def get_settings() -> Settings:
    e = os.environ.get
    env = e("APP_ENV", "development")
    serverless = bool(e("VERCEL"))  # Vercel sets this on every deployment
    s = Settings(
        env=env,
        database_url=clean_database_url(e(
            "DATABASE_URL",
            "postgresql+psycopg://postgres@/teamtasks?host=/tmp&port=5433",
        )),
        secret_key=e("SECRET_KEY", DEV_SECRET),
        cookie_secure=_flag("COOKIE_SECURE", "1" if env == "production" else "0"),
        storage_backend=e("STORAGE_BACKEND", "local"),
        storage_dir=e("STORAGE_DIR", "./storage"),
        s3_bucket=e("S3_BUCKET", ""),
        s3_endpoint=e("S3_ENDPOINT", ""),
        s3_region=e("S3_REGION", "us-east-1"),
        serverless=serverless,
        cron_secret=e("CRON_SECRET", ""),
        lazy_schedule=_flag("LAZY_SCHEDULE", "1" if serverless else "0"),
        max_upload_bytes=int(e("MAX_UPLOAD_BYTES", str(25 * MB))),
        scheduler_enabled=_flag("SCHEDULER_ENABLED", "0" if serverless else "1"),
        scheduler_interval=int(e("SCHEDULER_INTERVAL", "600")),
        frontend_dir=e("FRONTEND_DIR", DEFAULT_FRONTEND),
    )
    if s.env == "production" and s.secret_key == DEV_SECRET:
        raise RuntimeError("Set SECRET_KEY in production")
    return s

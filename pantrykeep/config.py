"""Runtime configuration for Pantrykeep.

Every value here resolves to a working default so the app boots on a fresh
clone with no ``.env`` file and no environment variables at all.
"""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DEFAULT_DB_PATH = "./pantrykeep.db"

# Clearly marked development-only signing key. ``install.sh`` writes a random
# PANTRYKEEP_SECRET_KEY into .env on a fresh checkout; this fallback exists so
# that a bare `uvicorn main:app` (no .env, no env vars) still boots.
DEV_SESSION_SECRET = "cenius-dev-4b7d1e9c2a85f360"
DEV_SECRET_IN_USE = False


def _load_env_file(path: Path) -> None:
    """Load simple KEY=VALUE lines without overriding the real environment."""
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_env_file(BASE_DIR / ".env")


def _build_database_url() -> str:
    explicit = os.environ.get("DATABASE_URL", "").strip()
    if explicit:
        return explicit
    raw_path = os.environ.get("PANTRYKEEP_DB_PATH", "").strip() or DEFAULT_DB_PATH
    return f"sqlite:///{raw_path}"


def _build_secret_key() -> str:
    global DEV_SECRET_IN_USE
    for variable in ("PANTRYKEEP_SECRET_KEY", "SESSION_SECRET", "SECRET_KEY"):
        value = os.environ.get(variable, "").strip()
        if value:
            return value
    DEV_SECRET_IN_USE = True
    return DEV_SESSION_SECRET


DATABASE_URL = _build_database_url()
SECRET_KEY = _build_secret_key()
SESSION_COOKIE_NAME = "pantrykeep_session"
SESSION_MAX_AGE_SECONDS = 14 * 24 * 3600

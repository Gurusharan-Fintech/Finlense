"""Configuration and secret lookup for FinLens AI."""

from __future__ import annotations

import os
from pathlib import Path

try:
    from dotenv import load_dotenv as _load_dotenv
except ImportError:  # pragma: no cover - fallback when python-dotenv is absent
    _load_dotenv = None

BASE_DIR: Path = Path(__file__).resolve().parent.parent
DATA_DIR: Path = BASE_DIR / "data"


def load_dotenv() -> None:
    """Load .env from the repo root if present, silently otherwise."""
    env_path = BASE_DIR / ".env"
    if _load_dotenv is not None:
        try:
            _load_dotenv(env_path, override=False)
            return
        except Exception:
            pass
    try:
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key, value = key.strip(), value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
    except Exception:
        pass


load_dotenv()


def get_secret(name: str, default: str = "") -> str:
    """Return a secret from os.environ or streamlit.secrets, without logging it."""
    value = os.environ.get(name)
    if value:
        return value
    try:
        import streamlit as st

        value = st.secrets.get(name)
        if value:
            return str(value)
    except Exception:
        pass
    return default


def get_gemini_api_key() -> str:
    return get_secret("GEMINI_API_KEY")


def get_supabase_url() -> str:
    return get_secret("SUPABASE_URL")


def get_supabase_publishable_key() -> str:
    return get_secret("SUPABASE_PUBLISHABLE_KEY")

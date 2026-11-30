"""Configuration and secrets management for BioTwin AI."""

from __future__ import annotations

import os
from functools import lru_cache
from dotenv import load_dotenv

load_dotenv()

APP_NAME = "BioTwin AI"
APP_TAGLINE = "Preventive Wellness & Biological Digital Twin Intelligence"
CONSENT_VERSION = "2026.1"
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB

NON_DIAGNOSTIC_DISCLAIMER = (
    "BioTwin AI is a preventive wellness and health-information platform, "
    "NOT a medical diagnosis, treatment, or clinical decision-support system. "
    "Consult a qualified healthcare professional before making medical decisions."
)

ORGAN_HIGHLIGHT_DISCLAIMER = (
    "Organ region highlighting maps your structured wellness and lab categories "
    "for educational exploration only. It does NOT represent detected organ disease."
)


def _get_secret(key: str, default: str = "") -> str:
    """Safely read a secret from Streamlit secrets or environment variables."""
    try:
        import streamlit as st

        if key in st.secrets:
            val = st.secrets[key]
            if val is not None:
                return str(val).strip()
    except Exception:
        # Running outside Streamlit runtime or secrets.toml not present
        pass
    return os.getenv(key, default).strip()


def get_gemini_api_key() -> str:
    """Return Gemini API key from st.secrets or env; empty string if missing."""
    return _get_secret("GEMINI_API_KEY", "")


def get_gemini_model() -> str:
    """Return configured Gemini model name."""
    return _get_secret("GEMINI_MODEL", "gemini-2.5-flash") or "gemini-2.5-flash"


@lru_cache(maxsize=1)
def get_database_url() -> str:
    """Return SQLAlchemy database URL (SQLite default for MVP, PostgreSQL-compatible)."""
    url = _get_secret("DATABASE_URL", "sqlite:///biotwin.db")
    if url.startswith("postgres://"):
        # Normalize Heroku/managed-postgres scheme for SQLAlchemy 2.0
        url = url.replace("postgres://", "postgresql+psycopg2://", 1)
    return url

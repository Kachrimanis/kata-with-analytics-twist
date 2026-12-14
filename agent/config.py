"""Configuration for the AI agent. Reads from .env, never from code."""

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# Load .env if present (stdlib only, no python-dotenv)
_env_path = REPO_ROOT / ".env"
if _env_path.exists():
    for line in _env_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip()
        if key and _ == "=":
            os.environ.setdefault(key, value)

API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-haiku-5-5")

# On Streamlit Cloud the key lives in st.secrets, not .env.
if not API_KEY:
    try:
        import streamlit as st
        API_KEY = st.secrets.get("ANTHROPIC_API_KEY", "")
        if not MODEL or MODEL == "claude-haiku-5-5":
            MODEL = st.secrets.get("ANTHROPIC_MODEL", MODEL)
    except Exception:
        pass
API_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2023-06-01"

MAX_TOOL_CALLS = 10
SQL_ROW_LIMIT = 200
SQL_TIMEOUT_S = 5
MAX_TOKENS = 1024

DATA_DIR = str(REPO_ROOT / "data_corrected")

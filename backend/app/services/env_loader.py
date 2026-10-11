"""
VeristasOS Environment Configuration Loader
Loads environment variables from .env file directly into os.environ
using Python standard library with zero external dependencies.
"""

from __future__ import annotations

import os
from pathlib import Path


def load_project_env() -> dict[str, str]:
    """Find and parse .env file from project root into os.environ."""
    loaded: dict[str, str] = {}

    current_path = Path(__file__).resolve()
    # Check parent directories for .env
    candidates = [
        current_path.parents[2] / ".env",  # VeristasOS/.env
        current_path.parents[1] / ".env",  # backend/.env
        Path.cwd() / ".env",
    ]

    env_file = None
    for cand in candidates:
        if cand.exists() and cand.is_file():
            env_file = cand
            break

    if not env_file:
        return loaded

    # Pure Python parser (no external packages required, zero linter errors)
    try:
        with open(env_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                # Ignore empty lines and comments
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, val = line.split("=", 1)
                    key = key.strip()
                    val = val.strip()
                    # Strip wrapping quotes if present
                    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
                        val = val[1:-1]
                    if key and key not in os.environ:
                        os.environ[key] = val
                    if key:
                        loaded[key] = os.environ.get(key, val)
    except Exception:
        pass

    return loaded


# Run immediately on import
load_project_env()

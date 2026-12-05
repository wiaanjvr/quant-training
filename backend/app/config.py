"""Paths and tunables. Everything is overridable through environment variables for tests."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = BACKEND_DIR.parent

CONTENT_DIR = Path(os.environ.get("QUANTUM_CONTENT_DIR", REPO_DIR / "content"))
DATA_DIR = Path(os.environ.get("QUANTUM_DATA_DIR", BACKEND_DIR / "data"))
DATABASE_URL = os.environ.get("QUANTUM_DATABASE_URL", f"sqlite:///{DATA_DIR / 'quantum.db'}")

SANDBOX_DIR = BACKEND_DIR / "sandbox"
SANDBOX_PYTHON = Path(os.environ.get("QUANTUM_SANDBOX_PYTHON", SANDBOX_DIR / ".venv" / "bin" / "python"))
SANDBOX_RUNNER = SANDBOX_DIR / "runner.py"
# Run workspaces live outside the repository, so that tools the player runs (pytest) never pick up the
# backend's own configuration files from a parent directory.
WORKSPACE_ROOT = Path(os.environ.get("QUANTUM_WORKSPACE_ROOT", Path(tempfile.gettempdir()) / "quantum-workspaces"))
MPL_CACHE_DIR = DATA_DIR / "mplcache"

FRONTEND_DIST = REPO_DIR / "frontend" / "dist"

# Debug affordances (clock travel for testing spaced repetition). Off unless asked for.
DEBUG = os.environ.get("QUANTUM_DEBUG", "0") == "1"

# The libraries player code may import, by the module that unlocks them. The sandbox
# environment only has what is listed in sandbox/requirements.txt installed.
SANDBOX_LIBRARIES = [
    "numpy",
    "pandas",
    "scipy",
    "matplotlib",
    "seaborn",
    "plotly",
    "polars",
    "pyarrow",
    "pydantic",
    "pytest",
    "cvxpy",
    "sklearn",
    "statsmodels",
    "xgboost",
    "lightgbm",
    "catboost",
    "torch",
    "pydantic_ai",
    "strands",
]

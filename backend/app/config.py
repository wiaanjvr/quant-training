"""Paths and tunables. Everything is overridable through environment variables for tests."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

IS_WINDOWS = sys.platform == "win32"

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = BACKEND_DIR.parent

CONTENT_DIR = Path(os.environ.get("QUANTUM_CONTENT_DIR", REPO_DIR / "content"))
DATA_DIR = Path(os.environ.get("QUANTUM_DATA_DIR", BACKEND_DIR / "data"))
DATABASE_URL = os.environ.get("QUANTUM_DATABASE_URL", f"sqlite:///{DATA_DIR / 'quantum.db'}")

SANDBOX_DIR = BACKEND_DIR / "sandbox"
# A virtual environment keeps its interpreter in bin/ on macOS and Linux and in Scripts/ on Windows.
_SANDBOX_VENV_PYTHON = SANDBOX_DIR / ".venv" / ("Scripts" if IS_WINDOWS else "bin") / ("python.exe" if IS_WINDOWS else "python")
SANDBOX_PYTHON = Path(os.environ.get("QUANTUM_SANDBOX_PYTHON", _SANDBOX_VENV_PYTHON))
SANDBOX_RUNNER = SANDBOX_DIR / "runner.py"
# Run workspaces live outside the repository, so that tools the player runs (pytest) never pick up the
# backend's own configuration files from a parent directory.
WORKSPACE_ROOT = Path(os.environ.get("QUANTUM_WORKSPACE_ROOT", Path(tempfile.gettempdir()) / "quantum-workspaces"))
MPL_CACHE_DIR = DATA_DIR / "mplcache"

FRONTEND_DIST = REPO_DIR / "frontend" / "dist"

# Time limits (run, check, CPU and wall clock) are calibrated on a fast Mac, where the scientific libraries load
# in a second or two. Windows loads them, and starts processes, several times slower, and managed laptops with
# antivirus scanning slower still. Every limit is multiplied by this, so that a correct answer is not stopped
# for the machine's sake. Set QUANTUM_TIME_SCALE to change it (the limits shown to the player scale with it).
TIME_SCALE = float(os.environ.get("QUANTUM_TIME_SCALE", "3" if IS_WINDOWS else "1"))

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

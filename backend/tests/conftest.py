"""Shared fixtures. Tests use the real sandbox interpreter and the real curriculum content,
with a throwaway database."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

_tmp = tempfile.mkdtemp(prefix="quantum-test-")
os.environ["QUANTUM_DATABASE_URL"] = f"sqlite:///{Path(_tmp) / 'test.db'}"
os.environ["QUANTUM_DEBUG"] = "1"

import pytest  # noqa: E402

from app.content.loader import get_store  # noqa: E402
from app.engine.executor import get_executor  # noqa: E402


@pytest.fixture(scope="session")
def store():
    return get_store()


@pytest.fixture(scope="session")
def executor():
    executor = get_executor()
    executor.warm()
    return executor

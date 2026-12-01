"""The shared datasets are frozen: lessons hard-code values computed from them.

If a dataset must change, regenerate it with its generator, update the manifest, and expect to
re-verify every lesson whose checks read it.
"""

from __future__ import annotations

import hashlib
import json

import pytest

from app import config

V1 = config.CONTENT_DIR / "datasets" / "v1"
MANIFEST = json.loads((V1 / "market" / "manifest.json").read_text())
FILES = sorted(MANIFEST["files"])


@pytest.mark.parametrize("name", FILES)
def test_market_file_matches_its_manifest(name):
    entry = MANIFEST["files"][name]
    digest = hashlib.sha256((V1 / "market" / name).read_bytes()).hexdigest()
    assert digest == entry["sha256"], f"{name} has changed since the manifest was written"


def test_firm_database_matches_its_manifest():
    digest = hashlib.sha256((V1 / "firm.db").read_bytes()).hexdigest()
    assert digest == MANIFEST["database"]["sha256"]

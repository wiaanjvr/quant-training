"""Alternative market histories available for ungraded workstation runs."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from app.content.loader import ContentStore
from app.content.models import Challenge

BASE_MARKET_DATASETS = {
    "v1/market/prices.csv",
    "v1/market/prices.parquet",
    "v1/market/index.csv",
    "v1/market/regimes.csv",
}


@lru_cache
def _manifest(root: str) -> dict:
    path = Path(root) / "datasets" / "v1" / "environments" / "manifest.json"
    return json.loads(path.read_text(encoding="utf-8"))


def definitions(store: ContentStore) -> list[dict]:
    environments = _manifest(str(store.root))["environments"]
    return [
        {
            "id": environment_id,
            "story": value["story"],
            "acceptance_rule": value["acceptance_rule"],
            "statistics": value["statistics"],
        }
        for environment_id, value in environments.items()
    ]


def supported(challenge: Challenge) -> bool:
    return challenge.language == "python" and bool(BASE_MARKET_DATASETS.intersection(challenge.datasets))


def available(store: ContentStore, challenge: Challenge) -> list[dict]:
    return definitions(store) if supported(challenge) else []


def source_files(store: ContentStore, environment: str) -> dict[str, Path]:
    if environment not in _manifest(str(store.root))["environments"]:
        raise ValueError(f"Unknown market environment {environment!r}.")
    root = store.root / "datasets" / "v1" / "environments"
    return {
        f".market_environment/{environment}_prices.parquet": root / f"{environment}_prices.parquet",
        f".market_environment/{environment}_market.csv": root / f"{environment}_market.csv",
    }

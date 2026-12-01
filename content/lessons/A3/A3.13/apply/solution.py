import hashlib

import numpy as np
import pandas as pd
import pytest


def sha256_of(path):
    """The SHA-256 fingerprint of a file's bytes, as 64 hexadecimal characters."""
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def read_pinned_prices(path, expected_sha256):
    """The price table at `path`, but only if its bytes are exactly the ones that were signed off.

    Raises ValueError, naming the file and both fingerprints, if the file has changed.
    """
    actual = sha256_of(path)
    if actual != expected_sha256:
        raise ValueError(f"{path} has changed since it was pinned: expected {expected_sha256}, found {actual}")
    return pd.read_csv(path, parse_dates=["date"])


def bootstrap_one_year(daily_returns, n_paths, seed, days=252):
    """Simulated one-year returns: each path compounds `days` daily returns drawn with replacement.

    The generator is made from `seed` inside the call, and the draws are one (n_paths, days) array, so
    the same arguments always give the same paths.
    """
    rng = np.random.default_rng(seed)
    draws = rng.choice(np.asarray(daily_returns, dtype=float), size=(n_paths, days), replace=True)
    return (1 + draws).prod(axis=1) - 1


# Dev signed off this morning's prices.csv with this fingerprint.
SIGNED_OFF = "a228230aa9058a0d6af5a0ea5bf2c7c283855649d12f8534ad0f1ccc95320e2a"
prices = read_pinned_prices("prices.csv", SIGNED_OFF)
weights = pd.Series({"ALD": 0.30, "NGB": 0.25, "FEL": 0.25, "KSC": 0.20})
closes = prices[prices["ticker"].isin(weights.index)].pivot(index="date", columns="ticker", values="close")
daily = (closes.loc["2025-09-30":"2026-09-30", weights.index].pct_change().iloc[1:] * weights).sum(axis=1)
outcomes = bootstrap_one_year(daily, n_paths=2_000, seed=20260930)
print("5th, 50th and 95th percentiles:", np.percentile(outcomes, [5, 50, 95]).round(4))


# ---- Tests ------------------------------------------------------------------------------------------


def test_the_same_seed_gives_the_same_paths_every_time():
    daily = [0.01, -0.02, 0.005, 0.0, 0.015, -0.007]
    first = bootstrap_one_year(daily, 50, seed=11)
    second = bootstrap_one_year(daily, 50, seed=11)
    assert np.array_equal(first, second)


def test_a_different_seed_gives_different_paths():
    daily = [0.01, -0.02, 0.005, 0.0, 0.015, -0.007]
    assert not np.array_equal(bootstrap_one_year(daily, 50, seed=11), bootstrap_one_year(daily, 50, seed=12))


def test_a_changed_file_is_refused():
    with open("pin_test.csv", "w", encoding="utf-8") as handle:
        handle.write("date,ticker,close,volume\n2026-09-30,ALD,66.43,1000\n")
    pinned = sha256_of("pin_test.csv")
    assert len(read_pinned_prices("pin_test.csv", pinned)) == 1
    with open("pin_test.csv", "w", encoding="utf-8") as handle:
        handle.write("date,ticker,close,volume\n2026-09-30,ALD,66.44,1000\n")
    with pytest.raises(ValueError):
        read_pinned_prices("pin_test.csv", pinned)

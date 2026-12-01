import hashlib
import json
import platform
from importlib.metadata import version
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

LIBRARIES = ["matplotlib", "numpy", "pandas"]
PERCENTILES = [5, 50, 95]


def sha256_of(path):
    """The SHA-256 fingerprint of a file's bytes."""
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def portfolio_daily_returns(prices, weights, start, end):
    """Daily returns from `start` to `end` of a portfolio rebalanced every day to `weights`."""
    tickers = list(weights)
    rows = prices[prices["ticker"].isin(tickers)]
    closes = rows.pivot(index="date", columns="ticker", values="close").sort_index().loc[start:end, tickers]
    return (closes.pct_change().iloc[1:] * pd.Series(weights)).sum(axis=1)


def bootstrap_one_year(daily_returns, n_paths, seed, days):
    """The committee's recipe: one generator from the seed, one (n_paths, days) draw, each row compounded."""
    rng = np.random.default_rng(seed)
    draws = rng.choice(np.asarray(daily_returns, dtype=float), size=(n_paths, days), replace=True)
    return (1 + draws).prod(axis=1) - 1


def environment():
    """The versions that produced a run: Python and the libraries the analysis imports."""
    versions = {name: version(name) for name in LIBRARIES}
    versions["python"] = platform.python_version()
    return versions


def record_run(prices_path, params, output_dir):
    """Run the analysis and write outcomes.csv, outcomes.png and manifest.json into output_dir.

    Returns the manifest: the input's fingerprint, the parameters, the versions and the outputs' fingerprints.
    """
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    prices = pd.read_csv(prices_path, parse_dates=["date"])
    daily = portfolio_daily_returns(prices, params["weights"], params["start"], params["end"])
    outcomes = bootstrap_one_year(daily, params["n_paths"], params["seed"], params["days"])
    # Six decimal places: the order in which floats are added can change the last binary digit, and the
    # weights come back from a sorted JSON manifest in a different order from the one they were typed in.
    levels = np.round(np.percentile(outcomes, PERCENTILES), 6)
    pd.DataFrame({"percentile": PERCENTILES, "one_year_return": levels}).to_csv(output / "outcomes.csv", index=False)

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.hist(outcomes, bins=40, color="#4FA89A")
    for percentile, level in zip(PERCENTILES, levels):
        ax.axvline(level, color="#C9A45C", linewidth=1)
        ax.annotate(f"{percentile}th: {level:.1%}", (level, ax.get_ylim()[1] * 0.92), fontsize=8)
    ax.set_xlabel("Simulated one-year return (decimal)")
    ax.set_ylabel("Paths")
    ax.set_title(f"Model portfolio: {params['n_paths']:,} bootstrapped years, seed {params['seed']}")
    fig.savefig(output / "outcomes.png")
    plt.close(fig)  # pyplot's current figure is hidden state too: never leave it for the next run

    manifest = {
        "inputs": {"prices": sha256_of(prices_path)},
        "parameters": params,
        "versions": environment(),
        "outputs": {name: sha256_of(output / name) for name in ["outcomes.csv", "outcomes.png"]},
    }
    with open(output / "manifest.json", "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2, sort_keys=True)
    return manifest


def reproduce(manifest_path, prices_path, output_dir):
    """Run a recorded analysis again into output_dir and list every way the new run differs from the record.

    Raises ValueError, writing nothing, if prices_path is not the file the record was made from. Returns
    an empty list when the reproduction is exact.
    """
    with open(manifest_path, encoding="utf-8") as handle:
        recorded = json.load(handle)
    pinned, found = recorded["inputs"]["prices"], sha256_of(prices_path)
    if found != pinned:
        raise ValueError(f"{prices_path} is not the recorded input: expected {pinned}, found {found}")

    rerun = record_run(prices_path, recorded["parameters"], output_dir)
    differences = []
    for name in sorted(recorded["versions"]):
        then, now = recorded["versions"][name], rerun["versions"].get(name)
        if then != now:
            differences.append(f"{name}: recorded {then}, now {now}")
    for name in sorted(recorded["outputs"]):
        if recorded["outputs"][name] != rerun["outputs"].get(name):
            differences.append(f"{name}: differs from the recorded output")
    return differences


PARAMS = {
    "weights": {"ALD": 0.30, "NGB": 0.25, "FEL": 0.25, "KSC": 0.20},
    "start": "2025-09-30",
    "end": "2026-09-30",
    "n_paths": 2000,
    "days": 252,
    "seed": 20260930,
}
manifest = record_run("prices.csv", PARAMS, "q3_committee")
print(json.dumps(manifest["versions"]), manifest["inputs"]["prices"][:12])
print(pd.read_csv("q3_committee/outcomes.csv"))
print("Reproduction differences:", reproduce("q3_committee/manifest.json", "prices.csv", "q3_check"))

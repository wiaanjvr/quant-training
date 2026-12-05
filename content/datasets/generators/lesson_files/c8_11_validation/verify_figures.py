"""Independently recompute every figure quoted by C8.11 player-facing content."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[5]
SOURCE = ROOT / "content/lessons/C8/C8.11/files/founder_variations.csv"
TABLE = pd.read_csv(SOURCE, parse_dates=["date"]).set_index("date").sort_index()
EULER = 0.5772156649015329


def annual_sharpe(series: pd.Series) -> float:
    return float(series.mean() / series.std(ddof=1) * math.sqrt(12))


def walk_forward_sharpe(table: pd.DataFrame, train: int = 24, test: int = 6) -> float:
    earned = []
    for start in range(0, len(table) - train - test + 1, test):
        block = table.iloc[start:start + train]
        scores = block.mean() / block.std(ddof=1)
        first = next(
            position
            for position, value in enumerate(scores.to_numpy())
            if np.isfinite(value) and value == scores.max()
        )
        earned.extend(table.iloc[start + train:start + train + test, first].to_numpy())
    values = np.asarray(earned)
    return float(values.mean() / values.std(ddof=1) * math.sqrt(12))


def expected_best_by_luck(n: int = 30, periods: int = 65) -> float:
    x = np.linspace(-12, 12, 240001)
    density = n * stats.t.cdf(x, periods - 1) ** (n - 1) * stats.t.pdf(x, periods - 1)
    return float(np.trapezoid(x * density, x) * math.sqrt(12 / periods))


monthly = TABLE.mean() / TABLE.std(ddof=1)
winner = monthly.idxmax()
selected = TABLE[winner].to_numpy()
threshold = monthly.std(ddof=1) * (
    (1 - EULER) * stats.norm.ppf(1 - 1 / len(monthly))
    + EULER * stats.norm.ppf(1 - 1 / (len(monthly) * math.e))
)
sr = selected.mean() / selected.std(ddof=1)
skew, kurtosis = stats.skew(selected), stats.kurtosis(selected, fisher=False)
z = (sr - threshold) * math.sqrt(len(selected) - 1) / math.sqrt(
    1 - skew * sr + (kurtosis - 1) / 4 * sr**2
)

development = TABLE.iloc[:53]
development_winner = (development.mean() / development.std(ddof=1)).idxmax()
walk = walk_forward_sharpe(TABLE)
# Reproduce the seed-locked 4,000-trial p-value independently of the lesson solutions.
rng = np.random.default_rng(20261220)
permuted = []
for _ in range(4000):
    shuffled = pd.DataFrame(TABLE.to_numpy()[rng.permutation(len(TABLE))], columns=TABLE.columns)
    permuted.append(walk_forward_sharpe(shuffled))
permuted = np.asarray(permuted)

first24 = TABLE.iloc[:24].mean() / TABLE.iloc[:24].std(ddof=1) * math.sqrt(12)
print(f"first24={first24.idxmax()} sharpe={first24.max():.8f}")
print(f"full={winner} sharpe={annual_sharpe(TABLE[winner]):.8f}")
print(f"luck={expected_best_by_luck():.8f}")
print(f"dsr={stats.norm.cdf(z):.8f}")
print(f"walk_forward={walk:.8f}")
print(f"permutation_p={(1 + np.count_nonzero(permuted >= walk)) / (1 + len(permuted)):.8f}")
print(
    f"holdout={development_winner} "
    f"sharpe={annual_sharpe(TABLE[development_winner].iloc[53:]):.8f}"
)

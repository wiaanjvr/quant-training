"""Generator for B4.B1's buy_list.csv and managers.csv: monthly records of the twenty external managers on the buy
list, each against its own benchmark, all ending in October 2026.

Halberd Active Equity is real v1 data: month-end NAVs of HAEF against month-end levels of v1/market/index.csv (the
firm's universe index), 35 months from December 2023, first month dropped. The other nineteen are constructed
fictional managers measured against one of four fictional benchmark indices, whose monthly returns are drawn once
(N(0.007, 0.045), seed 20261400 + k). A constructed manager's monthly return is a/12 + b x benchmark + e, with e an
AR(1) series (coefficient phi) scaled to a monthly residual volatility of te / sqrt(12), rounded to 4 places.

Two managers are planted: Greenshank Equity Income (240 months, a = 0.034, te = 0.03), genuine skill; and
Shearwater Global Growth (48 months, a = 0.07, te = 0.055), a short, bright record. The other seventeen have small
true alphas. For each manager the seed is the first in its own range for which the review's verdict is far from
every boundary under the pinned method (OLS intercept, Newey-West 3 lags, t on n - 2) and under nearby variants (OLS
standard errors, Newey-West 0 to 6 lags, t or normal p-values) and the sign-flip test of the mean active return:
Greenshank's p below 0.0002; Shearwater's between 0.006 and 0.03, and the highest alpha on the list; every other
manager's above 0.1. Halberd's real record is checked against the same rule."""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import signal, stats

D = Path("/Users/wiaanjvr/Documents/quant-training/content/datasets/v1")
END = pd.Period("2026-10", "M")


def pvalues(y, x):
    """p-values of the intercept under the pinned method and its variants."""
    n = len(y)
    X = np.column_stack([np.ones(n), x])
    inv = np.linalg.inv(X.T @ X)
    b = inv @ X.T @ y
    e = y - X @ b
    out = [2 * stats.t.sf(abs(b[0] / math.sqrt(e @ e / (n - 2) * inv[0, 0])), n - 2)]
    Xe = X * e[:, None]
    for L in range(0, 7):
        S = Xe.T @ Xe
        for l in range(1, L + 1):
            G = Xe[l:].T @ Xe[:-l]
            S = S + (1 - l / (L + 1)) * (G + G.T)
        t = b[0] / math.sqrt((inv @ S @ inv)[0, 0])
        out += [2 * stats.t.sf(abs(t), n - 2), 2 * stats.norm.sf(abs(t))]
    return np.array(out), 12 * b[0]


def flip_p(active, rng, n=20_000):
    signs = rng.choice([-1.0, 1.0], size=(n, len(active)))
    return (1 + np.sum(np.abs((signs * active).mean(axis=1)) >= abs(active.mean()) - 1e-12)) / (n + 1)


benchmarks = {}
for k, name in enumerate(["Wealdmoor World Equity", "Wealdmoor UK All-Share", "Wealdmoor Europe ex-UK", "Wealdmoor Emerging Markets"]):
    benchmarks[name] = np.random.default_rng(20261400 + k).normal(0.007, 0.045, 240).round(4)

# name, benchmark, months, true annual alpha, beta, residual te (annual), phi, fee
SPEC = [
    ("Greenshank Equity Income", "Wealdmoor UK All-Share", 240, 0.034, 0.90, 0.030, 0.10, 0.0085),
    ("Shearwater Global Growth", "Wealdmoor World Equity", 48, 0.070, 1.10, 0.055, 0.10, 0.0120),
    ("Avocet Global Leaders", "Wealdmoor World Equity", 120, 0.004, 1.00, 0.035, 0.15, 0.0090),
    ("Bittern European Value", "Wealdmoor Europe ex-UK", 96, -0.006, 0.95, 0.045, 0.10, 0.0100),
    ("Brambling UK Smaller Companies", "Wealdmoor UK All-Share", 84, 0.010, 1.20, 0.070, 0.20, 0.0110),
    ("Chiffchaff Emerging Opportunities", "Wealdmoor Emerging Markets", 60, 0.012, 1.05, 0.080, 0.15, 0.0140),
    ("Dotterel Income Builder", "Wealdmoor UK All-Share", 144, -0.002, 0.85, 0.030, 0.10, 0.0075),
    ("Fieldfare Sustainable Equity", "Wealdmoor World Equity", 72, 0.008, 1.00, 0.040, 0.10, 0.0095),
    ("Garganey Quality Compounders", "Wealdmoor World Equity", 108, 0.006, 0.90, 0.032, 0.10, 0.0090),
    ("Lapwing Contrarian Europe", "Wealdmoor Europe ex-UK", 60, 0.015, 1.15, 0.065, 0.20, 0.0105),
    ("Merganser Global Dividend", "Wealdmoor World Equity", 132, -0.004, 0.80, 0.028, 0.10, 0.0080),
    ("Nightjar Asia Growth", "Wealdmoor Emerging Markets", 72, 0.010, 1.10, 0.075, 0.15, 0.0130),
    ("Pintail Multi-Cap UK", "Wealdmoor UK All-Share", 120, 0.003, 1.00, 0.038, 0.10, 0.0085),
    ("Siskin Focused Equity", "Wealdmoor World Equity", 36, 0.020, 1.10, 0.060, 0.10, 0.0110),
    ("Stonechat Value Recovery", "Wealdmoor UK All-Share", 96, -0.008, 1.05, 0.050, 0.15, 0.0095),
    ("Teal Global Small Caps", "Wealdmoor World Equity", 84, 0.012, 1.15, 0.060, 0.15, 0.0115),
    ("Wheatear European Leaders", "Wealdmoor Europe ex-UK", 180, 0.002, 0.95, 0.030, 0.10, 0.0080),
    ("Wigeon Frontier Markets", "Wealdmoor Emerging Markets", 48, 0.018, 0.90, 0.090, 0.20, 0.0150),
    ("Shelduck Balanced Equity", "Wealdmoor World Equity", 156, 0.001, 0.90, 0.025, 0.10, 0.0070),
]

rows, managers, alphas = [], [], {}
for j, (name, bench, months, a, b, te, phi, fee) in enumerate(SPEC):
    x = benchmarks[bench][-months:]
    for seed in range(20261500 + 1000 * j, 20262500 + 1000 * j):
        rng = np.random.default_rng(seed)
        z = signal.lfilter([1.0], [1.0, -phi], rng.normal(size=months + 50))[50:] * math.sqrt(1 - phi**2)
        y = (a / 12 + b * x + z * te / math.sqrt(12)).round(4)
        ps, alpha = pvalues(y, x)
        fp = flip_p(y - x, np.random.default_rng(seed))
        if name.startswith("Greenshank"):
            ok = alpha > 0 and ps.max() < 0.0002 and fp < 0.001
        elif name.startswith("Shearwater"):
            ok = alpha > 0.06 and 0.006 < ps.min() and ps.max() < 0.03 and 0.006 < fp < 0.035
        else:
            ok = ps.min() > 0.1 and fp > 0.1 and alpha < 0.05
        if ok:
            break
    else:
        raise SystemExit(f"no seed for {name}")
    alphas[name] = alpha
    months_index = pd.period_range(end=END, periods=months, freq="M").strftime("%Y-%m")
    rows += [dict(manager=name, month=m, fund_return=f, benchmark_return=r) for m, f, r in zip(months_index, y, x)]
    managers.append(dict(manager=name, benchmark=bench, fee=fee))
    print(f"{name:36s} seed {seed} months {months:3d} alpha {alpha:+.4f} p {ps[0]:.4g} (range {ps.min():.3g}-{ps.max():.3g}) flip {fp:.4f}")

navs = pd.read_csv(D / "finance/fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
level = pd.read_csv(D / "market/index.csv", parse_dates=["date"]).set_index("date")["level"]
h = navs["HAEF"].resample("ME").last().pct_change().dropna().round(4)
m = level.resample("ME").last().pct_change().dropna().round(4)
ps, alpha = pvalues(h.to_numpy(), m.to_numpy())
fp = flip_p(h.to_numpy() - m.to_numpy(), np.random.default_rng(1))
assert ps.min() > 0.1 and fp > 0.1
alphas["Halberd Active Equity"] = alpha
print(f"{'Halberd Active Equity':36s} months {len(h)} alpha {alpha:+.4f} p {ps[0]:.4g} (range {ps.min():.3g}-{ps.max():.3g}) flip {fp:.4f}")
rows += [dict(manager="Halberd Active Equity", month=d.strftime("%Y-%m"), fund_return=f, benchmark_return=r) for d, f, r in zip(h.index, h, m)]
managers.append(dict(manager="Halberd Active Equity", benchmark="Vale & Harrow universe index", fee=0.0140))
assert max(alphas, key=alphas.get) == "Shearwater Global Growth"

buy = pd.DataFrame(rows).sort_values(["manager", "month"]).reset_index(drop=True)
info = pd.DataFrame(managers).sort_values("manager").reset_index(drop=True)
if "--write" in sys.argv:
    for target in sys.argv[sys.argv.index("--write") + 1:]:
        Path(target).mkdir(parents=True, exist_ok=True)
        buy.to_csv(Path(target) / "buy_list.csv", index=False, float_format="%.4f")
        info.to_csv(Path(target) / "managers.csv", index=False)
print(len(buy), "rows;", len(info), "managers")

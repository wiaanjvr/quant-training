"""B5.3 Markov chains: the rating matrix file, and every figure quoted in the lesson's prose, questions and debriefs.

    backend/sandbox/.venv/bin/python content/datasets/generators/lesson_files/b5a/b5_3_figures.py [--write]

--write saves the firm's annual rating migration matrix to the B5.3 Apply folder as files/rating_matrix.csv.
The matrix is constructed for teaching: fictional, on the firm's own rating scale, with magnitudes in the range of
published long-run corporate averages (default rates rising steeply below BBB). Rows sum to one; D is absorbing.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[5]
D = ROOT / "content/datasets/v1"
RATINGS = ["AAA", "AA", "A", "BBB", "BB", "B", "CCC", "D"]
OFF = {   # off-diagonal annual probabilities; each diagonal is one minus its row's sum
    "AAA": {"AA": 0.0880, "A": 0.0080, "BBB": 0.0030, "BB": 0.0010},
    "AA": {"AAA": 0.0060, "A": 0.0850, "BBB": 0.0060, "BB": 0.0020, "B": 0.0008, "CCC": 0.0001, "D": 0.0001},
    "A": {"AAA": 0.0005, "AA": 0.0200, "BBB": 0.0600, "BB": 0.0060, "B": 0.0025, "CCC": 0.0005, "D": 0.0005},
    "BBB": {"AAA": 0.0002, "AA": 0.0030, "A": 0.0400, "BB": 0.0500, "B": 0.0110, "CCC": 0.0028, "D": 0.0030},
    "BB": {"AAA": 0.0001, "AA": 0.0010, "A": 0.0050, "BBB": 0.0600, "B": 0.0900, "CCC": 0.0150, "D": 0.0120},
    "B": {"AA": 0.0005, "A": 0.0020, "BBB": 0.0040, "BB": 0.0650, "CCC": 0.0500, "D": 0.0450},
    "CCC": {"A": 0.0020, "BBB": 0.0030, "BB": 0.0100, "B": 0.1200, "D": 0.2700},
    "D": {},
}
P = np.zeros((8, 8))
for i, r in enumerate(RATINGS):
    for c, v in OFF[r].items():
        P[i, RATINGS.index(c)] = v
    P[i, i] = 1 - P[i].sum()
matrix = pd.DataFrame(P, index=pd.Index(RATINGS, name="rating"), columns=RATINGS).round(4)
assert np.allclose(matrix.sum(axis=1), 1.0)
if "--write" in sys.argv:
    for target in ("apply",):
        folder = ROOT / f"content/lessons/B5/B5.3/{target}/files"
        folder.mkdir(parents=True, exist_ok=True)
        matrix.to_csv(folder / "rating_matrix.csv")
print(matrix)
P = matrix.to_numpy()
P5 = np.linalg.matrix_power(P, 5)
print("5-year default:", dict(zip(RATINGS, P5[:, 7].round(4))))
print("5-year below IG at year 5 (BB, B, CCC, D):", dict(zip(RATINGS, P5[:, 4:].sum(axis=1).round(5))))
Q = P.copy()
for s in (4, 5, 6, 7):
    Q[s] = 0
    Q[s, s] = 1
ever = np.linalg.matrix_power(Q, 5)[:, 4:].sum(axis=1)
print("ever below IG within 5 years:", dict(zip(RATINGS, ever.round(4))))
T = P[:7, :7]
N = np.linalg.inv(np.eye(7) - T)
print("expected years to default:", dict(zip(RATINGS[:7], N.sum(axis=1).round(1))))
print("expected years spent as BBB starting from BBB:", round(N[3, 3], 2), "1/(1-p) =", round(1 / (1 - P[3, 3]), 2))

bonds = pd.read_csv(D / "finance/bonds.csv")
issuers = bonds[bonds["kind"].str.startswith("corporate")].drop_duplicates("ticker")[["ticker", "rating"]]
counts = issuers["rating"].value_counts().reindex(RATINGS, fill_value=0)
print("issuers by rating:", counts[counts > 0].to_dict(), "total", len(issuers))
idx = [RATINGS.index(r) for r in issuers["rating"]]
print(f"sleeve: expected defaults in 5 years {P5[idx, 7].sum():.3f} of {len(idx)} ({P5[idx, 7].mean():.4f})")
ig = [i for i in idx if i <= 3]
print(f"investment-grade issuers {len(ig)}: below IG at year 5 {P5[ig, 4:].sum(axis=1).mean():.5f}, ever below IG "
      f"within 5 years {ever[ig].mean():.5f}; expected count ever {ever[ig].sum():.3f}")
print(f"one-year default: BBB {P[3, 7]:.4f}, BB {P[4, 7]:.4f}, B {P[5, 7]:.4f}")

# The regime chain
man = json.load(open(D / "market/manifest.json"))["transition_matrix"]
order, Pr = man["order"], np.array(man["daily"])
reg = pd.read_csv(D / "market/regimes.csv")["regime"].map({s: i for i, s in enumerate(order)}).to_numpy()
C = np.zeros((4, 4), int)
np.add.at(C, (reg[:-1], reg[1:]), 1)
Ph = C / C.sum(axis=1, keepdims=True)


def stationary(M):
    A = np.vstack([M.T - np.eye(len(M)), np.ones(len(M))])
    return np.linalg.lstsq(A, np.r_[np.zeros(len(M)), 1.0], rcond=None)[0]


print("regime counts\n", pd.DataFrame(C, index=order, columns=order))
print("estimated P\n", pd.DataFrame(Ph, index=order, columns=order).round(4))
print("transitions out:", dict(zip(order, (C.sum(axis=1) - np.diag(C)))), "spells:", 1 + int((reg[1:] != reg[:-1]).sum()))
print("pi estimated", stationary(Ph).round(4), "time shares", np.bincount(reg, minlength=4) / len(reg))
print("pi true", stationary(Pr).round(4))
print("spells estimated", (1 / (1 - np.diag(Ph))).round(1), "true", (1 / (1 - np.diag(Pr))).round(1))
n_bull = C[0].sum()
p_exit = 1 - Ph[0, 0]
print(f"bull exit probability {p_exit:.4f} se {math.sqrt(p_exit * (1 - p_exit) / n_bull):.4f} from {n_bull} days")
print("eigenvalues of true P:", np.sort(np.linalg.eigvals(Pr).real).round(5))

# Master: what one 783-day path from the model looks like (start calm, the path's first regime)
k, days, start = 4, len(reg), int(reg[0])
u = np.zeros(k)
u[start] = 1.0
E = np.zeros((k, k))
bull_days = 0.0
for t in range(days):
    bull_days += u[0]
    if t < days - 1:
        E += u[:, None] * Pr
        u = u @ Pr
print("expected counts from calm\n", E.round(3))


def prob_never(i, j):
    A = np.zeros((k + 1, k + 1))
    A[:k, :k] = Pr
    A[i, j] = 0.0
    A[i, k] = Pr[i, j]
    A[k, k] = 1.0
    v = np.zeros(k + 1)
    v[start] = 1.0
    return 1 - (v @ np.linalg.matrix_power(A, days - 1))[k]


print(f"bear->high_vol: expected {E[1, 2]:.4f}, P(none) {prob_never(1, 2):.4f}; expected bull share {bull_days / days:.4f}")
rng = np.random.default_rng(20261240)
n = 4000
cum = np.cumsum(Pr, axis=1)
paths = np.empty((n, days), dtype=int)
paths[:, 0] = start
for t in range(1, days):
    paths[:, t] = (rng.random(n)[:, None] > cum[paths[:, t - 1]]).sum(axis=1)
none, incomplete, spells, shares = 0, 0, [], (paths == 0).mean(axis=1)
for p in paths:
    Cp = np.zeros((k, k))
    np.add.at(Cp, (p[:-1], p[1:]), 1)
    none += Cp[1, 2] == 0
    incomplete += (Cp.sum(axis=1) == 0).any()
    if Cp[0].sum() > Cp[0, 0]:
        spells.append(Cp[0].sum() / (Cp[0].sum() - Cp[0, 0]))
path_share = float((reg == 0).mean())
print(f"simulated: none {none / n:.4f}, incomplete {incomplete / n:.4f}, bull share rank {(shares <= path_share).mean():.4f} "
      f"(path {path_share:.4f}), bull share 5-95% {np.quantile(shares, [0.05, 0.95]).round(3)}, "
      f"bull spell 5% {np.quantile(spells, 0.05):.1f} 95% {np.quantile(spells, 0.95):.1f} (n {len(spells)})")

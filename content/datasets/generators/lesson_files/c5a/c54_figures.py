"""C5.4 (Position, sector and factor constraints): every figure the lesson quotes. The Kloofwater Foundation, a new
rand client: the 12 rand-listed shares of v1/market, base ZAR (local closes, no conversion), vendor betas and sectors
from securities.csv, daily simple returns 2023-11-02 to 2026-10-30, covariance x252. Feasibility, ranges and
relaxations by scipy's linprog (HiGHS); the conflicting set by enumerating every subset of constraint groups;
minimum variance by the exact active-set method; shadow prices by central differences of the exact optimum."""
import itertools

import numpy as np
import pandas as pd

from c5_common import D, linprog, min_variance

sec = pd.read_csv(D / "market/securities.csv").set_index("ticker")
zar = sec[sec.currency == "ZAR"].sort_index()
T = list(zar.index)
beta = zar["beta"].to_numpy()
sectors = sorted(zar["sector"].unique())
M = np.array([(zar["sector"] == k).to_numpy(float) for k in sectors])
print(zar[["name", "sector", "beta"]])
MANDATE = {"max_position": 0.15, "exclude": ["AVP", "CDG"], "max_sector": 0.25, "beta": (0.95, 1.05)}
GROUPS = ["budget", "long_only", "max_position", "exclude", "max_sector", "beta_floor", "beta_ceiling"]


def system(groups, mandate=MANDATE, extra=None):
    n = len(T)
    A_ub, b_ub, A_eq, b_eq, lo, hi = [], [], [], [], np.full(n, -np.inf), np.full(n, np.inf)
    if "budget" in groups:
        A_eq.append(np.ones(n)); b_eq.append(1.0)
    if "long_only" in groups:
        lo = np.maximum(lo, 0.0)
    if "max_position" in groups:
        hi = np.minimum(hi, mandate["max_position"])
    if "exclude" in groups:
        for t in mandate["exclude"]:
            i = T.index(t); A_eq.append(np.eye(n)[i]); b_eq.append(0.0)
    if "max_sector" in groups:
        for row in M:
            A_ub.append(row); b_ub.append(mandate["max_sector"])
    if "beta_floor" in groups:
        A_ub.append(-beta); b_ub.append(-mandate["beta"][0])
    if "beta_ceiling" in groups:
        A_ub.append(beta); b_ub.append(mandate["beta"][1])
    return (np.array(A_ub) if A_ub else None, np.array(b_ub) if b_ub else None,
            np.array(A_eq) if A_eq else None, np.array(b_eq) if b_eq else None, list(zip(lo, hi)))


def feasible(groups, mandate=MANDATE, c=None):
    A_ub, b_ub, A_eq, b_eq, bounds = system(groups, mandate)
    r = linprog(np.zeros(len(T)) if c is None else c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, bounds=bounds, method="highs")
    return r


print("feasible:", feasible(GROUPS).status == 0)
others = [g for g in GROUPS if g not in ("beta_floor", "beta_ceiling")]
print("beta range without the band:", feasible(others, c=beta).fun, -feasible(others, c=-beta).fun)
infeasible = [set(s) for k in range(len(GROUPS) + 1) for s in itertools.combinations(GROUPS, k) if feasible(list(s)).status == 2]
minimal = [s for s in infeasible if not any(t < s for t in infeasible)]
print("irreducible infeasible sets:", minimal)

# smallest relaxations: LPs with the limit as a variable (last variable)
n = len(T)


def relax(rule):
    base = [g for g in GROUPS]
    if rule == "beta_floor":
        r = feasible([g for g in GROUPS if g not in ("beta_floor", "beta_ceiling")] + ["beta_ceiling"], c=-beta)
        return -r.fun
    groups = [g for g in GROUPS if g != rule]
    A_ub, b_ub, A_eq, b_eq, bounds = system(groups)
    A_ub = np.hstack([A_ub, np.zeros((len(A_ub), 1))])
    A_eq = np.hstack([A_eq, np.zeros((len(A_eq), 1))])
    if rule == "max_sector":
        A_ub = np.vstack([A_ub, np.hstack([M, -np.ones((len(M), 1))])]); b_ub = np.r_[b_ub, np.zeros(len(M))]
    if rule == "max_position":
        A_ub = np.vstack([A_ub, np.hstack([np.eye(n), -np.ones((n, 1))])]); b_ub = np.r_[b_ub, np.zeros(n)]
    c = np.r_[np.zeros(n), 1.0]
    r = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, bounds=bounds + [(None, None)], method="highs")
    return r.fun


for rule in ("beta_floor", "max_sector", "max_position"):
    print("smallest relaxation", rule, relax(rule))

# the minimum-variance portfolio once the committee lowers the beta floor to 0.90
px = pd.read_csv(D / "market/prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")[T]
ret = px.pct_change().iloc[1:]
S = ret.cov().to_numpy() * 252
print("vols", dict(zip(T, np.sqrt(np.diag(S)).round(3))))


def solve(mandate):
    A_ub, b_ub, A_eq, b_eq, bounds = system(GROUPS, mandate)
    G = [A_ub, -np.eye(n), np.eye(n)]
    h = [b_ub, np.zeros(n), np.full(n, mandate["max_position"])]
    w = min_variance(S, A_eq, b_eq, np.vstack(G), np.concatenate(h))
    return w


final = dict(MANDATE, beta=(0.90, 1.05))
w = solve(final)
V = w @ S @ w
print("weights", {t: round(x, 4) for t, x in zip(T, w) if x > 1e-9}, "vol", np.sqrt(V), "beta", w @ beta)
print("sector sums", dict(zip(sectors, (M @ w).round(4))))
h = 1e-6
for rule in ("max_position", "max_sector", "beta_floor", "beta_ceiling"):
    up, down = dict(final), dict(final)
    if rule == "beta_floor":
        up["beta"], down["beta"] = (0.90 + h, 1.05), (0.90 - h, 1.05)
        sign = 1
    elif rule == "beta_ceiling":
        up["beta"], down["beta"] = (0.90, 1.05 + h), (0.90, 1.05 - h)
        sign = -1
    else:
        up[rule], down[rule] = final[rule] + h, final[rule] - h
        sign = -1
    wu, wd = solve(up), solve(down)
    print("price", rule, sign * (wu @ S @ wu - wd @ S @ wd) / (2 * h))
# what the unconstrained-by-beta minimum variance portfolio would have
nob = dict(final, beta=(0.0, 5.0))
w0 = solve(nob)
print("without the beta band: vol", np.sqrt(w0 @ S @ w0), "beta", w0 @ beta)

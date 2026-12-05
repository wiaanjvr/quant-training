import cvxpy as cp
import numpy as np
import pandas as pd


def _solve(mu, sigma, cap, target=None, objective="variance"):
    """One long-only, capped, fully invested problem; None if infeasible."""
    w = cp.Variable(len(mu))
    constraints = [cp.sum(w) == 1, w >= 0, w <= cap]
    if target is not None:
        constraints.append(mu @ w == target)
    goal = {"variance": cp.Minimize(cp.quad_form(w, cp.psd_wrap(sigma))),
            "lowest": cp.Minimize(mu @ w), "highest": cp.Maximize(mu @ w)}[objective]
    problem = cp.Problem(goal, constraints)
    problem.solve(solver=cp.CLARABEL)
    return None if problem.status != cp.OPTIMAL else np.asarray(w.value, dtype=float)


def constrained_frontier(mu, cov, targets, cap):
    """Minimum-variance long-only, capped weights for each target return; NaN where the target is unreachable."""
    sigma = cov.loc[mu.index, mu.index].to_numpy(dtype=float)
    means = mu.to_numpy(dtype=float)
    lowest = means @ _solve(means, sigma, cap, objective="lowest")
    highest = means @ _solve(means, sigma, cap, objective="highest")
    rows = []
    for target in targets:
        weights = None
        if lowest - 1e-12 <= target <= highest + 1e-12:
            weights = _solve(means, sigma, cap, target=min(max(target, lowest), highest))
        rows.append(np.full(len(means), np.nan) if weights is None else np.clip(weights, 0.0, cap))
    return pd.DataFrame(rows, index=list(targets), columns=mu.index)


nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
returns = nav[["MWEI", "HAEF", "SGBE", "KGLD"]].pct_change().iloc[1:]
usd_3m = curves[(curves["currency"] == "USD") & (curves["tenor"] == "3M")].set_index("date")["yield"]
mu, cov, rf = returns.mean() * 252, returns.cov() * 252, float(usd_3m.reindex(returns.index).mean())
sigma = cov.to_numpy()

capped = _solve(mu.to_numpy(), sigma, 0.6)
flagship = pd.Series({"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10}).reindex(mu.index).to_numpy()
on_frontier = constrained_frontier(mu, cov, [float(flagship @ mu.to_numpy())], 0.6).iloc[0].to_numpy()


def gmv_return(means, matrix):
    inv_ones = np.linalg.solve(matrix, np.ones(len(means)))
    return float(means @ inv_ones / inv_ones.sum())


tangency = np.linalg.solve(sigma, mu.to_numpy() - rf)
standard_error = np.sqrt(np.diag(sigma)) / np.sqrt(len(returns) / 252)
nudged = mu.to_numpy().copy()
nudged[list(mu.index).index("SGBE")] -= standard_error[list(mu.index).index("SGBE")]

rng = np.random.default_rng(20270105)
data, n, exists = returns.to_numpy(), len(returns), 0
for _ in range(1000):
    starts = rng.integers(0, n, -(-n // 21))
    sample = data[((starts[:, None] + np.arange(21)) % n).ravel()[:n]]
    exists += gmv_return(sample.mean(axis=0) * 252, np.cov(sample, rowvar=False) * 252) > rf

FINDINGS = {
    "capped_min_volatility": float(np.sqrt(capped @ sigma @ capped)),
    "flagship_gap": float(np.sqrt(flagship @ sigma @ flagship) - np.sqrt(on_frontier @ sigma @ on_frontier)),
    "tangency_sgbe": float(tangency[list(mu.index).index("SGBE")] / tangency.sum()),
    "tangency_after_nudge": bool(gmv_return(nudged, sigma) > rf),
    "tangency_share": exists / 1000,
    "advice": "On three years of estimates the models look inefficient, but the frontier is pinned to means whose errors "
              "exceed their differences: one standard error on SGBE removes the tangency portfolio, and resampling finds "
              "one only about six times in ten. Use the capped frontier to compare risk, not to choose weights.",
}
print({k: round(v, 4) if isinstance(v, float) else v for k, v in FINDINGS.items()})

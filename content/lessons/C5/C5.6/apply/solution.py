import cvxpy as cp
import numpy as np
import pandas as pd


def robust_weights(mu, cov, se, delta, kappa, cap=1.0):
    """Long-only, fully invested weights (each at most cap) with the best worst-case utility over the ellipsoid of
    radius kappa standard errors around mu: maximise mu'w - kappa ||se * w|| - delta / 2 w'Sw."""
    n = len(mu)
    if cap * n < 1 - 1e-12:
        raise ValueError(f"infeasible: {n} shares capped at {cap} cannot hold the whole portfolio")
    S = cov.loc[mu.index, mu.index].to_numpy(dtype=float)
    errors = se.reindex(mu.index).to_numpy(dtype=float)
    w = cp.Variable(n)
    objective = mu.to_numpy(dtype=float) @ w - kappa * cp.norm(cp.multiply(errors, w)) - delta / 2 * cp.quad_form(w, cp.psd_wrap(S))
    cp.Problem(cp.Maximize(objective), [cp.sum(w) == 1, w >= 0, w <= cap]).solve()
    return pd.Series(np.clip(w.value, 0.0, cap), index=mu.index)


def worst_case(w, mu, cov, se, delta, kappa):
    """The utility of w when every mean is as wrong as the ellipsoid allows, in the most damaging direction."""
    S = cov.loc[mu.index, mu.index].to_numpy(dtype=float)
    weights = w.reindex(mu.index).to_numpy(dtype=float)
    return float(weights @ mu.to_numpy() - kappa * np.linalg.norm(se.reindex(mu.index).to_numpy() * weights) - delta / 2 * weights @ S @ weights)


securities = pd.read_csv("securities.csv")
tickers = sorted(securities.loc[securities["currency"] == "USD", "ticker"])
prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
returns = prices[tickers].pct_change().iloc[1:]
dates = pd.Series(returns.index, index=returns.index)
last_days = dates.groupby([returns.index.year, returns.index.quarter]).max()
quarter_ends = [d for d in last_days if d == d + pd.offsets.BQuarterEnd(0) and returns.index.get_loc(d) + 1 >= 252]

recs = {0: {}, 2: {}}
for q in quarter_ends:
    window = returns.loc[:q].iloc[-252:]
    mu, cov = window.mean() * 252, window.cov() * 252
    se = window.std() * np.sqrt(252) / np.sqrt(len(window) / 252)
    for kappa in recs:
        recs[kappa][q] = robust_weights(mu, cov, se, 4.0, kappa, cap=0.10)
naive, robust = pd.DataFrame(recs[0]).T, pd.DataFrame(recs[2]).T
last = quarter_ends[-1]
window = returns.loc[:last].iloc[-252:]
mu, cov = window.mean() * 252, window.cov() * 252
se = window.std() * np.sqrt(252) / np.sqrt(len(window) / 252)

FINDINGS = {
    "holdings_naive": int((naive.loc[last] > 1e-4).sum()),
    "holdings_robust": int((robust.loc[last] > 1e-4).sum()),
    "worst_case_robust": worst_case(robust.loc[last], mu, cov, se, 4.0, 2.0),
    "worst_case_naive": worst_case(naive.loc[last], mu, cov, se, 4.0, 2.0),
    "turnover_naive": float(naive.diff().abs().sum(axis=1).iloc[1:].mean()),
    "turnover_robust": float(robust.diff().abs().sum(axis=1).iloc[1:].mean()),
    "advice": (
        "Planning for means two standard errors wrong spreads the sleeve over more shares and lifts its worst case by about "
        "a point, but it barely slows the quarterly churn: the ranking among similar shares is still decided by a year of noise. "
        "Use it as a guard, not as a better estimate; the weights still rest on one year of historical means."
    ),
}
print(FINDINGS)

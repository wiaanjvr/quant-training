import cvxpy as cp
import numpy as np
import pandas as pd


def efficient_table(mu, cov, rf, vols, cap=1.0):
    """For each volatility ceiling: the most rewarding long-only, capped portfolio with cash (no borrowing)."""
    n = len(mu)
    m = np.r_[mu.to_numpy(dtype=float), rf]
    S = np.zeros((n + 1, n + 1))
    S[:n, :n] = cov.loc[mu.index, mu.index].to_numpy(dtype=float)
    upper = np.r_[np.full(n, cap), 1.0]
    rows = []
    for vol in vols:
        w = cp.Variable(n + 1)
        ceiling = cp.quad_form(w, cp.psd_wrap(S)) <= vol ** 2
        problem = cp.Problem(cp.Maximize(m @ w), [cp.sum(w) == 1, w >= 0, w <= upper, ceiling])
        problem.solve()
        weights = np.clip(w.value, 0.0, upper)
        rows.append(np.r_[weights, weights @ m, 2 * float(np.ravel(ceiling.dual_value)[0])])
    columns = list(mu.index) + ["CASH", "expected_return", "risk_aversion"]
    return pd.DataFrame(rows, index=list(vols), columns=columns)


funds = ["MWEI", "HAEF", "SGBE", "KGLD"]
models = {"cautious": {"MWEI": 0.30, "SGBE": 0.60, "KGLD": 0.10}, "income": {"MWEI": 0.40, "SGBE": 0.55, "KGLD": 0.05},
          "balanced": {"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10}, "growth": {"MWEI": 0.85, "SGBE": 0.10, "KGLD": 0.05},
          "flagship": {"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10}}
mu = pd.read_csv("capital_market_assumptions.csv").set_index("fund")["expected_return"].reindex(funds)
nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
cov = nav[funds].pct_change().iloc[1:].cov() * 252
rf = 0.03303

weights = {name: pd.Series(w).reindex(funds).fillna(0.0) for name, w in models.items()}
vol = {name: float(np.sqrt(w @ cov @ w)) for name, w in weights.items()}
table = efficient_table(mu, cov, rf, [vol[name] for name in models], cap=0.6)
table.index = list(models)
print(table.round(4))

FINDINGS = {
    "cautious_cash": float(table.loc["cautious", "CASH"]),
    "balanced_gap": float(table.loc["balanced", "expected_return"] - weights["balanced"] @ mu),
    "growth_gap": float(table.loc["growth", "expected_return"] - weights["growth"] @ mu),
    "growth_allowed": bool(weights["growth"].max() <= 0.6),
    "flagship_risk_aversion": float(table.loc["flagship", "risk_aversion"]),
    "advice": "On the committee's assumptions each model gives up a few tenths of a point against the efficient "
              "portfolio at its own volatility, and growth only looks better because it breaks the 60% cap. The "
              "efficient rows depend on return assumptions that could be a point out and on three years of "
              "covariance, so the gaps are a prompt to examine the assumptions, not a case for trading.",
}
print({k: round(v, 5) if isinstance(v, float) else v for k, v in FINDINGS.items()})

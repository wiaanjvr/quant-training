import numpy as np
import pandas as pd


def risk_budget_weights(cov, budgets):
    """Long-only weights whose risk shares equal the budgets: Newton's method on 1/2 y'Sy - sum(b log y)."""
    b = budgets.reindex(cov.index)
    if b.isna().any() or (b <= 0).any() or abs(b.sum() - 1) > 1e-9:
        raise ValueError("budgets must be positive, cover every asset and sum to one")
    b = b.to_numpy(dtype=float)
    S = cov.to_numpy(dtype=float)
    y = 1 / np.sqrt(np.diag(S))
    for _ in range(200):
        step = np.linalg.solve(S + np.diag(b / y ** 2), S @ y - b / y)
        t = 1.0
        while np.any(y - t * step <= 0):
            t /= 2
        y = y - t * step
        if np.abs(step).max() < 1e-15:
            break
    return pd.Series(y / y.sum(), index=cov.index)


def shares(w, S):
    return w * (S @ w) / (w @ S @ w)


funds = ["MWEI", "SGBE", "KGLD"]
nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
returns = nav[funds].pct_change().iloc[1:]
regimes = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
stress_days = regimes.reindex(returns.index).isin(["bear", "high_volatility"])
cov = returns.cov() * 252
stress = returns[stress_days].cov() * 252

budget = risk_budget_weights(cov, pd.Series({"MWEI": 0.5, "SGBE": 0.3, "KGLD": 0.2}))
equal = pd.Series(1 / 3, index=funds)
erc = risk_budget_weights(cov, equal)
erc_stress = risk_budget_weights(stress, equal)
sixty_forty = np.array([0.6, 0.4, 0.0])
print(budget.round(4).to_dict(), erc.round(4).to_dict(), erc_stress.round(4).to_dict())

FINDINGS = {
    "budget_mwei": float(budget["MWEI"]),
    "erc_equity_stress": float(shares(erc.to_numpy(), stress.to_numpy())[0]),
    "stress_erc_mwei": float(erc_stress["MWEI"]),
    "sixty_forty_stress_vol": float(np.sqrt(sixty_forty @ stress.to_numpy() @ sixty_forty)),
    "advice": "A risk budget fixes how volatility divides under the covariance we estimated, not how much volatility "
              "there is, nor any return. On the bad days in this sample the equal-risk portfolio took half its risk "
              "from equities, so the committee should see risk shares under both the ordinary and the stress matrix.",
}
print({k: round(v, 5) if isinstance(v, float) else v for k, v in FINDINGS.items()})

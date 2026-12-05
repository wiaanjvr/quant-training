import cvxpy as cp
import numpy as np
import pandas as pd


def _solve(m, S, max_vol, cap):
    w = cp.Variable(len(m))
    ceiling = cp.quad_form(w, cp.psd_wrap(S)) <= max_vol ** 2
    problem = cp.Problem(cp.Maximize(m @ w), [cp.sum(w) == 1, w >= 0, w <= cap, ceiling])
    problem.solve()
    return problem, w, ceiling


def least_volatility(mu, cov, cap=1.0):
    """Volatility of the calmest fully invested, long-only, capped portfolio."""
    S = cov.loc[mu.index, mu.index].to_numpy(dtype=float)
    w = cp.Variable(len(S))
    problem = cp.Problem(cp.Minimize(cp.quad_form(w, cp.psd_wrap(S))), [cp.sum(w) == 1, w >= 0, w <= cap])
    problem.solve()
    return float(np.sqrt(max(problem.value, 0.0)))


def max_return_portfolio(mu, cov, max_vol, cap=1.0):
    """Most expected return with volatility at most max_vol, fully invested, long-only, capped."""
    S = cov.loc[mu.index, mu.index].to_numpy(dtype=float)
    m = mu.to_numpy(dtype=float)
    least = least_volatility(mu, cov, cap)
    if least > max_vol:
        raise ValueError(f"infeasible: the calmest allowed portfolio has volatility {least:.6f}, above {max_vol}")
    problem, w, _ = _solve(m, S, max_vol, cap)
    if problem.status != cp.OPTIMAL:
        raise ValueError(f"infeasible or unsolved: {problem.status}")
    return pd.Series(np.clip(w.value, 0.0, cap), index=mu.index)


funds = ["MWEI", "HAEF", "SGBE", "KGLD"]
mu = pd.read_csv("capital_market_assumptions.csv").set_index("fund")["expected_return"].reindex(funds)
nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
cov = nav[funds].pct_change().iloc[1:].cov() * 252
S = cov.to_numpy()

haddad = max_return_portfolio(mu, cov, 0.08, cap=0.6)
problem, _, ceiling = _solve(mu.to_numpy(), S, 0.08, 0.6)
delta = 2 * float(np.ravel(ceiling.dual_value)[0])
up = max_return_portfolio(mu, cov, 0.081, cap=0.6) @ mu
down = max_return_portfolio(mu, cov, 0.079, cap=0.6) @ mu
print(haddad.round(4).to_dict(), f"delta {delta:.4f}", f"central difference {(up - down) / 0.002 * 0.01:.6f}")

FINDINGS = {
    "expected_return": float(haddad @ mu),
    "ceiling_binds": bool(np.sqrt(haddad @ S @ haddad) > 0.08 - 1e-6),
    "risk_aversion": delta,
    "return_per_point": delta * 0.08 * 0.01,
    "least_volatility": least_volatility(mu, cov, 0.6),
    "advice": "On the committee's assumptions the family's eight per cent buys about 53% world equity and 47% "
              "Treasuries, expecting about 6.1% a year; each further point of volatility would add about a quarter of "
              "a point. The weights follow the return assumptions and three years of covariance, so they will move "
              "when those do; the ceiling is the part we can promise.",
}
print({k: round(v, 5) if isinstance(v, float) else v for k, v in FINDINGS.items()})

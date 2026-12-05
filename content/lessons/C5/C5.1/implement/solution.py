import cvxpy as cp
import numpy as np
import pandas as pd


def _aligned(mu, cov):
    return mu.to_numpy(dtype=float), cov.loc[mu.index, mu.index].to_numpy(dtype=float)


def utility(weights, mu, cov, delta):
    """Mean-variance utility mu'w - delta/2 w'Sigma w, for one portfolio (Series) or one per row (DataFrame)."""
    m, S = _aligned(mu, cov)
    if isinstance(weights, pd.DataFrame):
        W = weights[mu.index].to_numpy(dtype=float)
        return pd.Series(W @ m - delta / 2 * ((W @ S) * W).sum(axis=1), index=weights.index)
    w = weights[mu.index].to_numpy(dtype=float)
    return float(w @ m - delta / 2 * w @ S @ w)


def utility_weights(mu, cov, delta):
    """Fully invested utility optimum with no other constraint: the bordered (Lagrange) system."""
    m, S = _aligned(mu, cov)
    n = len(m)
    K = np.block([[delta * S, np.ones((n, 1))], [np.ones((1, n)), np.zeros((1, 1))]])
    return pd.Series(np.linalg.solve(K, np.r_[m, 1.0])[:n], index=mu.index)


def implied_risk_aversion(mu, cov, target_return):
    """The delta whose budget-only optimum has the target expected return: D / (A (m - B/A))."""
    m, S = _aligned(mu, cov)
    a, b = np.linalg.solve(S, np.ones(len(m))), np.linalg.solve(S, m)
    A, B, C = a.sum(), b.sum(), m @ b
    if target_return <= B / A:
        raise ValueError(f"no positive risk aversion reaches {target_return}: the minimum-variance return is {B / A:.6f}")
    return float((A * C - B * B) / (A * (target_return - B / A)))


def long_only_utility(mu, cov, delta, cap=1.0):
    """Utility optimum with no short positions and no weight above cap, solved as a QP."""
    m, S = _aligned(mu, cov)
    w = cp.Variable(len(m))
    problem = cp.Problem(cp.Maximize(m @ w - delta / 2 * cp.quad_form(w, cp.psd_wrap(S))),
                         [cp.sum(w) == 1, w >= 0, w <= cap])
    problem.solve()
    if problem.status != cp.OPTIMAL:
        raise ValueError(f"infeasible or unsolved: {problem.status}")
    return pd.Series(np.clip(w.value, 0.0, cap), index=mu.index)


def test_two_assets_by_hand():
    mu = pd.Series([0.08, 0.04], index=["A", "B"])
    cov = pd.DataFrame([[0.04, 0.0], [0.0, 0.01]], index=["A", "B"], columns=["A", "B"])
    w = utility_weights(mu, cov, 4.0)
    assert np.allclose(w.to_numpy(), [0.4, 0.6], atol=1e-12)


def test_fully_invested_and_on_the_frontier():
    mu = pd.Series([0.07, 0.05, 0.03], index=["X", "Y", "Z"])
    cov = pd.DataFrame([[0.04, 0.01, 0.0], [0.01, 0.02, 0.0], [0.0, 0.0, 0.005]], index=mu.index, columns=mu.index)
    S = cov.to_numpy()
    a, b = np.linalg.solve(S, np.ones(3)), np.linalg.solve(S, mu.to_numpy())
    A, B, C = a.sum(), b.sum(), mu.to_numpy() @ b
    for delta in (2.0, 5.0):
        w = utility_weights(mu, cov, delta)
        assert abs(w.sum() - 1) < 1e-12
        assert abs(w @ mu - (B / A + (A * C - B * B) / (A * delta))) < 1e-12


funds = ["MWEI", "HAEF", "SGBE", "KGLD"]
expected = pd.read_csv("capital_market_assumptions.csv").set_index("fund")["expected_return"].reindex(funds)
nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
covariance = nav[funds].pct_change().iloc[1:].cov() * 252
for d in (2, 4, 8):
    print(f"delta {d}:", long_only_utility(expected, covariance, d, cap=0.6).round(4).to_dict())

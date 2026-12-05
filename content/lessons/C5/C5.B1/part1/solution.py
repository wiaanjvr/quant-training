import json

import cvxpy as cp
import numpy as np
import pandas as pd


def nearest_psd(cov, floor=1e-10):
    """Repair a covariance by eigenvalue clipping in correlation space."""
    tickers = list(cov.index)
    S = cov.loc[tickers, tickers].to_numpy(dtype=float)
    sd = np.sqrt(np.maximum(np.diag(S), 0.0))
    usable = sd > 0
    corr = np.eye(len(S))
    corr[np.ix_(usable, usable)] = S[np.ix_(usable, usable)] / np.outer(sd[usable], sd[usable])
    eig, V = np.linalg.eigh((corr + corr.T) / 2)
    fixed = V @ np.diag(np.maximum(eig, floor)) @ V.T
    root = np.sqrt(np.diag(fixed))
    fixed = fixed / np.outer(root, root)
    repaired = fixed * np.outer(sd, sd)
    return pd.DataFrame((repaired + repaired.T) / 2, index=tickers, columns=tickers)


def bl_inputs(cov, universe, views, erp=0.05, tau=0.05):
    """Reverse-optimised prior and Black-Litterman posterior in the universe's order."""
    tickers = list(universe.index)
    S = nearest_psd(cov.loc[tickers, tickers]).to_numpy(float)
    market = universe["market_weight"].astype(float).reindex(tickers)
    market /= market.sum()
    variance = float(market.to_numpy() @ S @ market.to_numpy())
    delta = erp / variance
    prior = delta * S @ market.to_numpy()
    posterior = prior.copy()
    if len(views):
        P = np.array([
            [1.0 if ticker == row.long else -1.0 if isinstance(row.short, str) and ticker == row.short else 0.0
             for ticker in tickers]
            for row in views.itertuples()
        ])
        confidence = views["confidence"].to_numpy(float)
        omega = np.diag(
            (1 - confidence) / confidence
            * np.einsum("ij,jk,ik->i", P, tau * S, P)
        )
        posterior += tau * S @ P.T @ np.linalg.solve(
            P @ (tau * S) @ P.T + omega,
            views["q"].to_numpy(float) - P @ prior,
        )
    unconstrained = np.linalg.solve(delta * S, posterior)
    return {
        "delta": float(delta),
        "prior": pd.Series(prior, index=tickers),
        "posterior": pd.Series(posterior, index=tickers),
        "long_only_unconstrained": pd.Series(unconstrained, index=tickers),
    }


def risk_budget_weights(cov, budgets):
    """Strictly convex risk-budget solve, normalised to weights."""
    b = budgets.reindex(cov.index).to_numpy(float)
    S = nearest_psd(cov).to_numpy(float)
    y = 1 / np.sqrt(np.diag(S))
    for _ in range(200):
        step = np.linalg.solve(S + np.diag(b / y**2), S @ y - b / y)
        scale = 1.0
        while np.any(y - scale * step <= 0):
            scale /= 2
        y -= scale * step
        if np.max(np.abs(step)) < 1e-13:
            break
    return pd.Series(y / y.sum(), index=cov.index)


def _constraints(w, universe, mandate):
    tickers = list(universe.index)
    rules = [w >= 0, cp.sum(w) == 1, w <= mandate.get("max_position", 1.0)]
    for ticker in mandate.get("exclude", []):
        rules += [w[tickers.index(ticker)] == 0]
    if "max_sector" in mandate:
        sectors = universe["sector"].to_numpy()
        for sector in sorted(set(sectors)):
            rules += [cp.sum(w[np.where(sectors == sector)[0]]) <= mandate["max_sector"]]
    if "beta" in mandate:
        beta = universe["beta"].to_numpy(float)
        rules += [beta @ w >= mandate["beta"][0], beta @ w <= mandate["beta"][1]]
    if "min_income" in mandate:
        rules += [universe["income_yield"].to_numpy(float) @ w >= mandate["min_income"]]
    return rules


def construction_comparison(cov, universe, views, mandate, erp=0.05, tau=0.05):
    """The simple capital/risk benchmarks and the mandate-constrained view portfolio."""
    tickers = list(universe.index)
    S = nearest_psd(cov.loc[tickers, tickers])
    allowed = [ticker not in set(mandate.get("exclude", [])) for ticker in tickers]
    equal = pd.Series(0.0, index=tickers)
    equal.loc[allowed] = 1 / sum(allowed)
    rc = risk_budget_weights(
        S.loc[allowed, allowed],
        pd.Series(1 / sum(allowed), index=np.asarray(tickers)[allowed]),
    )
    risk_parity = pd.Series(0.0, index=tickers).add(rc, fill_value=0.0)
    inputs = bl_inputs(S, universe, views, erp, tau)
    w = cp.Variable(len(tickers))
    rules = _constraints(w, universe, mandate)
    if "volatility_ceiling" in mandate:
        rules += [cp.quad_form(w, cp.psd_wrap(S.to_numpy(float))) <= mandate["volatility_ceiling"] ** 2]
    problem = cp.Problem(
        cp.Maximize(
            inputs["posterior"].to_numpy(float) @ w
            - inputs["delta"] / 2 * cp.quad_form(w, cp.psd_wrap(S.to_numpy(float)))
        ),
        rules,
    )
    problem.solve(solver=cp.CLARABEL)
    if problem.status in {"infeasible", "infeasible_inaccurate"}:
        raise ValueError("infeasible: no target meets the Bellweather mandate")
    return {
        "equal_weight": equal,
        "risk_parity": risk_parity,
        "black_litterman": pd.Series(w.value, index=tickers),
    }


def resampled_target(returns, universe, views, mandate, rng, n_resamples=40):
    """Average mandate portfolios over whole-row resamples of the daily returns."""
    output = []
    values = returns.loc[:, universe.index].to_numpy(float)
    for _ in range(n_resamples):
        rows = rng.integers(0, len(values), len(values))
        sample = pd.DataFrame(values[rows], columns=universe.index)
        cov = nearest_psd(sample.cov() * 252)
        output.append(construction_comparison(cov, universe, views, mandate)["black_litterman"].to_numpy())
    draws = np.asarray(output)
    return pd.DataFrame(
        {
            "weight": draws.mean(axis=0),
            "standard_error": draws.std(axis=0, ddof=1) / np.sqrt(n_resamples),
        },
        index=universe.index,
    )


def risk_contributions(weights, cov):
    marginal = cov.to_numpy(float) @ weights.reindex(cov.index).to_numpy(float)
    contribution = weights.reindex(cov.index).to_numpy(float) * marginal
    share = contribution / (weights.reindex(cov.index).to_numpy(float) @ marginal)
    return pd.DataFrame(
        {"weight": weights.reindex(cov.index), "marginal": marginal, "contribution": contribution, "share": share},
        index=cov.index,
    )


def test_resampling_keeps_days_together():
    rng = np.random.default_rng(4)
    raw = rng.normal(size=(120, 3)) * [0.01, 0.015, 0.02]
    returns_toy = pd.DataFrame(raw, columns=["A", "B", "C"])
    universe_toy = pd.DataFrame(
        {
            "sector": ["One", "Two", "Three"],
            "beta": [0.8, 1.0, 1.2],
            "market_weight": [0.3, 0.4, 0.3],
            "income_yield": [0.02, 0.02, 0.02],
        },
        index=returns_toy.columns,
    )
    views_toy = pd.DataFrame(columns=["view", "long", "short", "q", "confidence"])

    class EveryRow:
        def integers(self, low, high, size):
            return np.arange(size) % high

    got = resampled_target(returns_toy, universe_toy, views_toy, {}, EveryRow(), n_resamples=1)
    expected = construction_comparison(returns_toy.cov() * 252, universe_toy, views_toy, {})["black_litterman"]
    assert np.allclose(got["weight"], expected, atol=2e-5)


def test_psd_repair_keeps_variances():
    bad = pd.DataFrame([[0.04, 0.03], [0.03, 0.01]], index=["A", "B"], columns=["A", "B"])
    repaired = nearest_psd(bad)
    assert np.allclose(np.diag(repaired), np.diag(bad), atol=1e-12)
    assert np.linalg.eigvalsh(repaired.to_numpy())[-1] > 0


universe = pd.read_csv("family_universe.csv").set_index("ticker")
views = pd.read_csv("views.csv")
with open("mandate.json", encoding="utf-8") as handle:
    mandate = json.load(handle)
prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
returns = prices[universe.index].pct_change().iloc[1:]
covariance = returns.cov() * 252
current_lots = pd.read_csv("legacy_lots.csv")
today = prices.iloc[-1]
lot_values = current_lots["quantity"] * today[current_lots["ticker"]].to_numpy()
current = lot_values.groupby(current_lots["ticker"]).sum() / lot_values.sum()
comparison = construction_comparison(covariance, universe, views, mandate)
target = comparison["black_litterman"].clip(lower=0)
target /= target.sum()
resampled = resampled_target(returns, universe, views, mandate, np.random.default_rng(20261205), 40)
contribution = risk_contributions(target, covariance)
FINDINGS = {
    "method": "black_litterman",
    "target_volatility": float(np.sqrt(target @ covariance @ target)),
    "target_income": float(target @ universe["income_yield"]),
    "target_beta": float(target @ universe["beta"]),
    "largest_risk_contribution": contribution["share"].idxmax(),
    "transition_turnover": float(target.sub(current, fill_value=0).abs().sum()),
    "resampled_turnover": float(resampled["weight"].sub(target).abs().sum()),
    "advice": (
        "Use the Black-Litterman portfolio with the mandate and volatility ceiling, not the unconstrained view tilts. "
        "Its weights depend on Eleanor's confidence settings, the renormalised market prior, the three-year covariance "
        "and the caps that bind. Equal weight and risk parity are useful input-light challengers, while resampling "
        "measures sensitivity to the historical rows without proving the target's future return."
    ),
}
print(pd.concat(
    [pd.Series(comparison[key], name=key) for key in ("equal_weight", "risk_parity", "black_litterman")], axis=1
).round(4).to_string())
print(resampled.round(4).to_string())
print(FINDINGS)

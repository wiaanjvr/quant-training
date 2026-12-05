"""CAP04 reference through part 3, carried into part 4."""

import json

import cvxpy as cp
import numpy as np
import pandas as pd


KNOWN_KEYS = {
    "base_currency", "max_position", "max_sector", "exclude", "beta",
    "max_currency", "max_turnover",
}


def build_constraints(universe, mandate):
    """Validated linear constraints in the universe's ticker order."""
    unknown = set(mandate) - KNOWN_KEYS
    if unknown or not universe.index.is_unique or not universe.index.name:
        raise ValueError("invalid mandate or universe")
    required = {"sector", "currency", "vendor_beta"}
    if not required <= set(universe.columns):
        raise ValueError(f"invalid universe: missing {sorted(required - set(universe.columns))}")
    for key in ("max_position", "max_sector"):
        if key in mandate and (not np.isfinite(mandate[key]) or mandate[key] <= 0):
            raise ValueError(f"invalid {key}")
    if "beta" in mandate and mandate["beta"][0] > mandate["beta"][1]:
        raise ValueError("invalid beta")
    tickers = list(universe.index)
    n = len(tickers)
    rows, limits, names = [], [], []
    if "max_sector" in mandate:
        for sector in sorted(set(universe["sector"])):
            rows.append((universe["sector"] == sector).to_numpy(float))
            limits.append(float(mandate["max_sector"]))
            names.append(f"max_sector:{sector}")
    if "beta" in mandate:
        beta = universe["vendor_beta"].to_numpy(float)
        rows += [-beta, beta]
        limits += [-float(mandate["beta"][0]), float(mandate["beta"][1])]
        names += ["beta_floor", "beta_ceiling"]
    for code in sorted(mandate.get("max_currency", {})):
        cap = mandate["max_currency"][code]
        if not np.isfinite(cap) or cap <= 0:
            raise ValueError("invalid max_currency")
        rows.append((universe["currency"] == code).to_numpy(float))
        limits.append(float(cap))
        names.append(f"max_currency:{code}")
    bounds = [
        (0.0, 0.0 if ticker in set(mandate.get("exclude", []))
         else float(mandate.get("max_position", 1.0)))
        for ticker in tickers
    ]
    return {
        "A_eq": np.ones((1, n)),
        "b_eq": np.ones(1),
        "A_ub": np.asarray(rows, float).reshape(len(rows), n),
        "b_ub": np.asarray(limits, float),
        "bounds": bounds,
        "names": names,
        "tickers": tickers,
    }

METHODS = ("minimum_variance", "utility", "robust_utility")


def bl_inputs(covariance, universe, views, erp=0.05, tau=0.05):
    """Reverse-optimised prior and C5 Black-Litterman posterior."""
    tickers = list(universe.index)
    sigma = covariance.loc[tickers, tickers].to_numpy(float)
    market = universe["market_weight"].reindex(tickers).astype(float).to_numpy()
    if market.sum() <= 0 or np.any(market < 0):
        raise ValueError("invalid market weights")
    market /= market.sum()
    market_variance = float(market @ sigma @ market)
    if market_variance <= 0:
        raise ValueError("invalid covariance")
    delta = float(erp / market_variance)
    prior = delta * sigma @ market
    posterior = prior.copy()
    posterior_variance = tau * sigma
    if len(views):
        rows = []
        for row in views.itertuples():
            vector = np.zeros(len(tickers))
            vector[tickers.index(row.long)] += 1.0
            if isinstance(row.short, str) and row.short:
                vector[tickers.index(row.short)] -= 1.0
            rows.append(vector)
        P = np.asarray(rows)
        q = views["q"].to_numpy(float)
        confidence = views["confidence"].to_numpy(float)
        if np.any((confidence <= 0) | (confidence > 1)):
            raise ValueError("invalid view confidence")
        prior_cov = tau * sigma
        omega = np.diag((1 - confidence) / confidence * np.einsum("ij,jk,ik->i", P, prior_cov, P))
        system = P @ prior_cov @ P.T + omega
        innovation = np.linalg.solve(system, q - P @ prior)
        posterior += prior_cov @ P.T @ innovation
        posterior_variance = prior_cov - prior_cov @ P.T @ np.linalg.solve(system, P @ prior_cov)
    return {
        "delta": delta,
        "prior": pd.Series(prior, index=tickers),
        "posterior": pd.Series(posterior, index=tickers),
        "posterior_variance": pd.DataFrame(posterior_variance, index=tickers, columns=tickers),
    }


def construct_portfolio(
    expected_returns,
    covariance,
    universe,
    mandate,
    standard_errors=None,
    method="robust_utility",
    delta=8.0,
    kappa=1.0,
):
    """Solve a mandate-constrained construction problem with one stated method."""
    if method not in METHODS:
        raise ValueError(f"invalid method {method!r}: choose one of {METHODS}")
    tickers = list(universe.index)
    mu = (
        expected_returns.reindex(tickers).to_numpy(float)
        if isinstance(expected_returns, pd.Series)
        else np.asarray(expected_returns, dtype=float)
    )
    sigma = covariance.loc[tickers, tickers].to_numpy(float)
    if not np.isfinite(mu).all() or not np.isfinite(sigma).all():
        raise ValueError("invalid optimiser inputs: returns and covariance must be finite")
    if delta <= 0:
        raise ValueError("invalid delta: expected a positive risk aversion")
    rules = build_constraints(universe, mandate)
    w = cp.Variable(len(tickers))
    constraints = [rules["A_eq"] @ w == rules["b_eq"]]
    if len(rules["A_ub"]):
        constraints += [rules["A_ub"] @ w <= rules["b_ub"]]
    constraints += [w >= np.array([bound[0] for bound in rules["bounds"]])]
    finite = [bound[1] for bound in rules["bounds"] if bound[1] is not None]
    if finite:
        upper = np.array([1.0 if bound[1] is None else bound[1] for bound in rules["bounds"]])
        constraints += [w <= upper]

    variance = cp.quad_form(w, cp.psd_wrap((sigma + sigma.T) / 2))
    if method == "minimum_variance":
        objective = cp.Minimize(variance)
    else:
        objective_value = mu @ w - delta / 2 * variance
        if method == "robust_utility":
            if standard_errors is None:
                raise ValueError("invalid robust_utility: standard_errors are required")
            errors = (
                standard_errors.reindex(tickers).to_numpy(float)
                if isinstance(standard_errors, pd.Series)
                else np.asarray(standard_errors, dtype=float)
            )
            if not np.isfinite(errors).all() or np.any(errors < 0) or kappa < 0:
                raise ValueError("invalid robust_utility: finite non-negative errors and kappa are required")
            objective_value -= kappa * cp.norm(cp.multiply(errors, w))
        objective = cp.Maximize(objective_value)
    problem = cp.Problem(objective, constraints)
    try:
        problem.solve(solver=cp.CLARABEL, tol_gap_abs=1e-10, tol_feas=1e-10)
    except cp.SolverError as exc:
        raise ValueError(f"invalid optimisation: {exc}") from None
    if problem.status in {"infeasible", "infeasible_inaccurate"}:
        raise ValueError("infeasible: no portfolio meets the mandate")
    if w.value is None:
        raise ValueError(f"invalid optimisation status {problem.status}")
    answer = pd.Series(np.asarray(w.value, float), index=tickers, name=method)
    if np.max(rules["A_ub"] @ answer.to_numpy() - rules["b_ub"], initial=0.0) > 2e-4:
        raise ValueError("infeasible: solver result does not meet the mandate")
    return answer


def portfolio_menu(covariance, universe, views, mandate, erp=0.05, tau=0.05, delta=8.0, kappa=1.0):
    """Compute the committee inputs and three mandate portfolios."""
    inputs = bl_inputs(covariance, universe, views, erp, tau)
    mu = inputs["posterior"]
    errors = universe["standard_error"].astype(float)
    return {
        "minimum_variance": construct_portfolio(
            mu, covariance, universe, mandate, method="minimum_variance", delta=delta
        ),
        "utility": construct_portfolio(mu, covariance, universe, mandate, method="utility", delta=delta),
        "robust_utility": construct_portfolio(
            mu, covariance, universe, mandate, errors, method="robust_utility", delta=delta, kappa=kappa
        ),
        "default": "robust_utility",
    }


def risk_contributions(weights, covariance):
    """Euler marginal, total and share risk contributions."""
    tickers = list(covariance.index)
    w = weights.reindex(tickers).to_numpy(float)
    sigma = covariance.loc[tickers, tickers].to_numpy(float)
    marginal = sigma @ w
    contribution = w * marginal
    variance = float(w @ sigma @ w)
    return pd.DataFrame(
        {
            "weight": w,
            "marginal": marginal / np.sqrt(variance),
            "contribution": contribution / np.sqrt(variance),
            "share": contribution / variance,
        },
        index=tickers,
    )



def scenario_inputs(expected_returns, covariance, standard_errors, shrinkages=(0.25, 0.50, 0.75)):
    """One base, one-standard-error and correlation-shrink scenarios."""
    tickers = list(expected_returns.index)
    mu = expected_returns.reindex(tickers).astype(float)
    errors = standard_errors.reindex(tickers).astype(float)
    sigma = covariance.loc[tickers, tickers].astype(float).copy()
    if not np.isfinite(mu).all() or not np.isfinite(errors).all() or np.any(errors < 0):
        raise ValueError("invalid standard errors or expected returns")
    if not np.isfinite(sigma.to_numpy()).all() or np.linalg.eigvalsh(sigma.to_numpy()).min() < -1e-10:
        raise ValueError("invalid covariance: expected positive semidefinite")
    sd = np.sqrt(np.diag(sigma.to_numpy()))
    if np.any(sd <= 0):
        raise ValueError("invalid covariance: zero variance")
    corr = sigma.to_numpy() / np.outer(sd, sd)
    off = corr[~np.eye(len(corr), dtype=bool)]
    average = float(off.mean())
    scenarios = [{"name": "base", "expected_returns": mu.copy(), "covariance": sigma.copy()}]
    for ticker in tickers:
        for direction, sign in (("plus", 1.0), ("minus", -1.0)):
            changed = mu.copy()
            changed.loc[ticker] += sign * errors.loc[ticker]
            scenarios.append({
                "name": f"{ticker}_{direction}",
                "expected_returns": changed,
                "covariance": sigma.copy(),
            })
    for shrinkage in shrinkages:
        intensity = float(shrinkage)
        if not 0 <= intensity <= 1:
            raise ValueError("invalid shrinkage: expected a value from zero to one")
        target = np.full_like(corr, average)
        np.fill_diagonal(target, 1.0)
        changed = np.outer(sd, sd) * ((1 - intensity) * corr + intensity * target)
        scenarios.append({
            "name": f"corr_shrink_{intensity:g}",
            "expected_returns": mu.copy(),
            "covariance": pd.DataFrame(changed, index=tickers, columns=tickers),
        })
    return scenarios


def _binding_rules(weights, universe, mandate, tolerance=2e-4):
    w = weights.reindex(universe.index).to_numpy(float)
    found = set()
    for i, ticker in enumerate(universe.index):
        if ticker in set(mandate.get("exclude", [])) and abs(w[i]) <= tolerance:
            found.add("exclude")
        elif "max_position" in mandate and w[i] >= mandate["max_position"] - tolerance:
            found.add("max_position")
    if "max_sector" in mandate:
        for sector in set(universe["sector"]):
            if w[(universe["sector"] == sector).to_numpy()].sum() >= mandate["max_sector"] - tolerance:
                found.add("max_sector")
    if "beta" in mandate:
        beta = float(w @ universe["vendor_beta"].to_numpy(float))
        if beta <= mandate["beta"][0] + tolerance:
            found.add("beta_floor")
        if beta >= mandate["beta"][1] - tolerance:
            found.add("beta_ceiling")
    for code, cap in sorted(mandate.get("max_currency", {}).items()):
        if w[(universe["currency"] == code).to_numpy()].sum() >= cap - tolerance:
            found.add(f"max_currency:{code}")
    return found


def robustness_analysis(
    expected_returns,
    covariance,
    universe,
    mandate,
    standard_errors,
    method="utility",
):
    """Solve one method under each deterministic input-error scenario."""
    scenarios = scenario_inputs(expected_returns, covariance, standard_errors)
    solved = {}
    bindings = {}
    for scenario in scenarios:
        weights = construct_portfolio(
            scenario["expected_returns"],
            scenario["covariance"],
            universe,
            mandate,
            standard_errors,
            method=method,
            delta=8.0,
        )
        solved[scenario["name"]] = weights.reindex(universe.index)
        bindings[scenario["name"]] = _binding_rules(weights, universe, mandate)
    weights = pd.DataFrame(solved).T
    weights.index.name = "scenario"
    base = weights.loc["base"]
    distance = weights.sub(base).abs()
    summary = pd.DataFrame(
        {
            "base_weight": base,
            "min_weight": weights.min(),
            "max_weight": weights.max(),
            "weight_range": weights.max() - weights.min(),
            "mean_absolute_change": distance.mean(),
        },
        index=universe.index,
    )
    rules = sorted({
        *({"max_position"} if "max_position" in mandate else set()),
        *({"exclude"} if mandate.get("exclude") else set()),
        *({"max_sector"} if "max_sector" in mandate else set()),
        *({"beta_floor", "beta_ceiling"} if "beta" in mandate else set()),
        *(f"max_currency:{code}" for code in mandate.get("max_currency", {})),
    })
    counts = pd.DataFrame(index=rules)
    counts["scenarios"] = [sum(rule in bindings[name] for name in weights.index) for rule in rules]
    counts["share"] = counts["scenarios"] / len(weights)
    return {
        "weights": weights,
        "summary": summary,
        "rule_counts": counts,
        "largest_turnover": float(distance.sum(axis=1).max()),
    }


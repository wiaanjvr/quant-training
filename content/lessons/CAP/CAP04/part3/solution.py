import json

import numpy as np
import pandas as pd

from cap04_foundation import bl_inputs, construct_portfolio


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


universe = pd.read_csv("cap04_universe.csv").set_index("ticker")
covariance = pd.read_csv("cap04_covariance.csv", index_col=0)
views = pd.read_csv("cap04_views.csv")
with open("cap04_mandate.json", encoding="utf-8") as handle:
    mandate = json.load(handle)
posterior = bl_inputs(covariance, universe, views)["posterior"]
analysis = robustness_analysis(posterior, covariance, universe, mandate, universe["standard_error"])
FINDINGS = {
    "scenarios": len(analysis["weights"]),
    "largest_turnover": analysis["largest_turnover"],
    "most_sensitive": analysis["summary"]["weight_range"].idxmax(),
    "most_frequent_rule": analysis["rule_counts"].sort_values(["share", "scenarios"], ascending=False).index[0],
    "limitations": (
        "These deterministic scenarios show how one construction responds to the error set that was supplied. "
        "They do not cover omitted variables, a different covariance regime, a misspecified mandate, or errors "
        "outside one standard error. A small weight change is conditional on the same assumptions and is not "
        "evidence of future portfolio return, just as repeated binding caps are policy rather than alpha."
    ),
}
print(analysis["summary"].round(5).to_string())
print(analysis["rule_counts"].to_string())
print(FINDINGS)

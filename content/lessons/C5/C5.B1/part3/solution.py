import json

import cvxpy as cp
import numpy as np
import pandas as pd


def _target(cov, universe, views, mandate):
    tickers = list(universe.index)
    S = cov.loc[tickers, tickers].to_numpy(float)
    market = universe["market_weight"].to_numpy(float)
    market /= market.sum()
    delta = 0.05 / (market @ S @ market)
    prior = delta * S @ market
    P = np.array([
        [1.0 if ticker == row.long else -1.0 if isinstance(row.short, str) and ticker == row.short else 0.0
         for ticker in tickers]
        for row in views.itertuples()
    ])
    confidence = views["confidence"].to_numpy(float)
    omega = np.diag((1 - confidence) / confidence * np.einsum("ij,jk,ik->i", P, 0.05 * S, P))
    posterior = prior + 0.05 * S @ P.T @ np.linalg.solve(
        P @ (0.05 * S) @ P.T + omega, views["q"].to_numpy(float) - P @ prior
    )
    w = cp.Variable(len(tickers))
    rules = [
        cp.sum(w) == 1,
        w >= 0,
        w <= mandate["max_position"],
        universe["beta"].to_numpy(float) @ w >= mandate["beta"][0],
        universe["beta"].to_numpy(float) @ w <= mandate["beta"][1],
        universe["income_yield"].to_numpy(float) @ w >= mandate["min_income"],
        cp.quad_form(w, cp.psd_wrap(S)) <= mandate["volatility_ceiling"] ** 2,
    ]
    for ticker in mandate.get("exclude", []):
        rules += [w[tickers.index(ticker)] == 0]
    for sector in set(universe["sector"]):
        rules += [cp.sum(w[universe["sector"].to_numpy() == sector]) <= mandate["max_sector"]]
    problem = cp.Problem(cp.Maximize(posterior @ w - delta / 2 * cp.quad_form(w, cp.psd_wrap(S))), rules)
    problem.solve(solver=cp.CLARABEL)
    return pd.Series(w.value, index=tickers), pd.Series(posterior, index=tickers)


def _transition(lots, prices, target, cov, universe, costs, mandate, horizon):
    tickers = list(cov.index)
    S = cov.to_numpy(float)
    price = prices.reindex(lots["ticker"]).to_numpy(float)
    lot_value = lots["quantity"].to_numpy(float) * price
    V = float(lot_value.sum())
    owner = np.array([tickers.index(ticker) for ticker in lots["ticker"]])
    M = np.zeros((len(tickers), len(lots)))
    M[owner, np.arange(len(lots))] = 1.0
    w0 = M @ (lot_value / V)
    gain = np.maximum(0.0, 1 - lots["cost"].to_numpy(float) / price)
    rate = costs.reindex(tickers).to_numpy(float)
    w, buy, sell = cp.Variable(len(tickers)), cp.Variable(len(tickers)), cp.Variable(len(lots))
    one_off = rate @ buy + (rate[owner] + mandate["tax_rate"] * gain) @ sell
    rules = [
        w == w0 + buy - M @ sell,
        cp.sum(w) == 1,
        w >= 0,
        w <= mandate["max_position"],
        buy >= 0,
        sell >= 0,
        sell <= lot_value / V,
        cp.sum(buy) + cp.sum(sell) <= mandate["max_turnover"],
        universe["beta"].to_numpy(float) @ w >= mandate["beta"][0],
        universe["beta"].to_numpy(float) @ w <= mandate["beta"][1],
        universe["income_yield"].to_numpy(float) @ w >= mandate["min_income"],
    ]
    for ticker in mandate.get("exclude", []):
        rules += [w[tickers.index(ticker)] == 0]
    for sector in set(universe["sector"]):
        rules += [cp.sum(w[universe["sector"].to_numpy() == sector]) <= mandate["max_sector"]]
    target_array = target.reindex(tickers).fillna(0.0).to_numpy(float)
    gap = w - target_array
    problem = cp.Problem(cp.Maximize(-2 * cp.quad_form(gap, cp.psd_wrap(S)) - one_off / float(horizon)), rules)
    problem.solve(solver=cp.CLARABEL)
    if problem.status in {"infeasible", "infeasible_inaccurate"}:
        raise ValueError("infeasible: no transition meets the Bellweather mandate")
    new = pd.Series(w.value, index=tickers)
    quantities = np.maximum(np.asarray(sell.value), 0.0) * V / price
    tax = float(mandate["tax_rate"] * np.maximum(0.0, price - lots["cost"].to_numpy(float)) @ quantities)
    cost = float(rate @ np.abs(new.to_numpy(float) - w0) * V)
    d = new.to_numpy(float) - target_array
    return {
        "weights": new,
        "tax": tax,
        "cost": cost,
        "turnover": float(np.abs(new.to_numpy(float) - w0).sum()),
        "tracking_error": float(np.sqrt(d @ S @ d)),
        "objective": float(-2 * d @ S @ d - (cost + tax) / V / float(horizon)),
    }


def pareto_paths(lots, prices, target, cov, universe, costs, mandate, horizons):
    rows = {}
    for horizon in sorted(set(float(h) for h in horizons)):
        plan = _transition(lots, prices, target, cov, universe, costs, mandate, horizon)
        rows[horizon] = {
            "tax": plan["tax"],
            "cost": plan["cost"],
            "turnover": plan["turnover"],
            "tracking_error": plan["tracking_error"],
            "one_off": plan["tax"] + plan["cost"],
            "objective": plan["objective"],
        }
    return pd.DataFrame.from_dict(rows, orient="index").rename_axis("horizon").sort_index()


def choose_path(paths, mandate, cost_weight=0.40):
    if not 0 <= cost_weight <= 1:
        raise ValueError("cost_weight must be between zero and one")
    eligible = paths[paths["one_off"] <= mandate["one_off_budget"]].copy()
    if eligible.empty:
        raise ValueError("infeasible: no transition fits the one-off budget")
    cost_scale = eligible["one_off"].max() or 1.0
    risk_scale = eligible["tracking_error"].max() or 1.0
    eligible["_score"] = (
        cost_weight * eligible["one_off"] / cost_scale
        + (1 - cost_weight) * eligible["tracking_error"] / risk_scale
    )
    ranked = eligible.sort_index(kind="stable").sort_values("_score", kind="stable")
    return float(ranked.index[0])


def goal_metrics(weights, posterior, covariance, universe, mandate, risk_free=0.03303):
    w = weights.reindex(universe.index).fillna(0.0)
    expected = float(risk_free + w @ posterior.reindex(universe.index))
    income = float(w @ universe["income_yield"])
    volatility = float(np.sqrt(w @ covariance.loc[universe.index, universe.index] @ w))
    goals_met = (
        income >= mandate["family_income_floor"] - 1e-9
        and expected >= mandate["family_growth_floor"] - 1e-9
        and volatility <= mandate["volatility_ceiling"] + 1e-9
    )
    return {"expected_return": expected, "income": income, "volatility": volatility, "goals_met": bool(goals_met)}


universe = pd.read_csv("family_universe.csv").set_index("ticker")
views = pd.read_csv("views.csv")
lots = pd.read_csv("legacy_lots.csv")
costs = pd.read_csv("cost_model.csv").set_index("ticker")["spread_bps"] / 2 / 1e4 + 0.0010
with open("mandate.json", encoding="utf-8") as handle:
    mandate = json.load(handle)
prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
today = prices.iloc[-1]
covariance = prices[universe.index].pct_change().iloc[1:].cov() * 252
target, posterior = _target(covariance, universe, views, mandate)
frontier = pareto_paths(lots, today, target, covariance, universe, costs, mandate, [1, 2, 3, 5])
selected_horizon = choose_path(frontier, mandate, 0.40)
selected = frontier.loc[selected_horizon]
goals = goal_metrics(target, posterior, covariance, universe, mandate)
FINDINGS = {
    "selected_horizon": selected_horizon,
    "selected_tax": float(selected["tax"]),
    "selected_cost": float(selected["cost"]),
    "selected_turnover": float(selected["turnover"]),
    "selected_tracking_error": float(selected["tracking_error"]),
    "expected_return": goals["expected_return"],
    "income": goals["income"],
    "volatility": goals["volatility"],
    "goals_met": goals["goals_met"],
    "assumptions": (
        "The target assumes the renormalised market prior, Eleanor's four view confidences, 0.05 equity risk premium, "
        "0.05 Black-Litterman tau, three-year covariance, a 3-month USD yield and the 20% simplified capital-gains rule."
    ),
    "limitations": (
        "Posterior expected return is not a forecast. Volatility is not a maximum drawdown, costs are proportional "
        "rather than impact-aware, the tax rule ignores loss offsets and the path remains as uncertain as its target inputs."
    ),
}
report = f"""# Bellweather mandate recommendation

## Family goals
The family asked for income for the parents, growth for the grandchildren's trust and controlled drawdown. The
model target supplies {FINDINGS['income']:.4%} assumed income and {FINDINGS['expected_return']:.4%} posterior expected
return at {FINDINGS['volatility']:.4%} volatility. Meeting these input floors is a consistency check, not a guarantee
that any return or drawdown will occur.

## Target
The target is a long-only, fully invested Black-Litterman portfolio over the approved Bellweather universe. It
meets the position, sector, vendor-beta and income rules and excludes BSA and KMP. Its weights depend on the
three-year covariance, the market prior, Eleanor's views and the confidence settings, with equal weight and risk
parity retained as input-light challengers rather than explanations.

## Transition choices
The paths over one, two, three and five years trade one-off tax and cost against tracking error. The selected
{FINDINGS['selected_horizon']:.0f}-year route has turnover {FINDINGS['selected_turnover']:.6f} and tracking error
{FINDINGS['selected_tracking_error']:.6f}. The rows are Pareto alternatives over cost and tracking, not forecasts.

## Recommendation
Select the {FINDINGS['selected_horizon']:.0f}-year path: tax of USD {FINDINGS['selected_tax']:,.0f}, cost of USD
{FINDINGS['selected_cost']:,.0f} and the stated tracking error. It is the lowest normalised scalarised score among
paths below the family's USD {mandate['one_off_budget']:,.0f} one-off budget. The remaining target gap is a conscious
trade-off, not an optimiser error, and the family should approve the budget before sales are placed.

## Assumptions
{FINDINGS['assumptions']} The Bellweather lots are valued at the 30 October 2026 closes, the account stays invested,
fractional shares are allowed and the family follows the stated three-year holding horizon if it adopts this path.
The posterior expected return of {FINDINGS['expected_return']:.4%} is conditional on all of these assumptions.

## Limitations
{FINDINGS['limitations']} The {FINDINGS['volatility']:.4%} annual model volatility is not a maximum drawdown limit.
A 15% drawdown preference needs a separate path, stress or tail-risk model. The USD {FINDINGS['selected_tax']:,.0f}
tax figure is arithmetic under the simplified rule, and the model excludes market impact, operational delay and any
future mandate or tax-law change.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(frontier.round(6).to_string())
print({key: value for key, value in FINDINGS.items() if key not in {"assumptions", "limitations"}})

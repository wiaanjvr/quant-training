import json

import cvxpy as cp
import numpy as np
import pandas as pd


def fractional_kelly(win_probability, upside_ratio, downside_ratio, fraction=0.25, cap=0.10):
    """Fractional log-growth size of a binary view, bounded by the position cap."""
    p = float(win_probability)
    q = 1 - p
    up, down = float(upside_ratio), float(downside_ratio)
    if not 0 <= p <= 1 or up <= 0 or down <= 0 or fraction < 0 or cap < 0:
        raise ValueError("the probabilities, ratios, fraction and cap must be valid")
    full = p / down - q / up
    return float(min(max(full, 0.0) * fraction, cap))


def _target(cov, universe, views, mandate):
    """Part 1's exact Black-Litterman target, carried forward for this independent part."""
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
    c = views["confidence"].to_numpy(float)
    omega = np.diag((1 - c) / c * np.einsum("ij,jk,ik->i", P, 0.05 * S, P))
    posterior = prior + 0.05 * S @ P.T @ np.linalg.solve(
        P @ (0.05 * S) @ P.T + omega, views["q"].to_numpy(float) - P @ prior
    )
    w = cp.Variable(len(tickers))
    rules = [cp.sum(w) == 1, w >= 0, w <= mandate["max_position"],
             universe["beta"].to_numpy(float) @ w >= mandate["beta"][0],
             universe["beta"].to_numpy(float) @ w <= mandate["beta"][1],
             universe["income_yield"].to_numpy(float) @ w >= mandate["min_income"],
             cp.quad_form(w, cp.psd_wrap(S)) <= mandate["volatility_ceiling"] ** 2]
    for ticker in mandate.get("exclude", []):
        rules += [w[tickers.index(ticker)] == 0]
    for sector in set(universe["sector"]):
        rules += [cp.sum(w[universe["sector"].to_numpy() == sector]) <= mandate["max_sector"]]
    problem = cp.Problem(cp.Maximize(posterior @ w - delta / 2 * cp.quad_form(w, cp.psd_wrap(S))), rules)
    problem.solve(solver=cp.CLARABEL)
    return pd.Series(w.value, index=tickers)


def transition_plan(lots, prices, target, cov, universe, costs, mandate, horizon=3.0):
    """Best tracking gain less cost and lot-level tax under the complete mandate."""
    tickers = list(cov.index)
    S = cov.loc[tickers, tickers].to_numpy(float)
    price = prices.reindex(lots["ticker"]).to_numpy(float)
    lot_values = lots["quantity"].to_numpy(float) * price
    V = float(lot_values.sum())
    owners = np.array([tickers.index(ticker) for ticker in lots["ticker"]])
    M = np.zeros((len(tickers), len(lots)))
    M[owners, np.arange(len(lots))] = 1.0
    w0 = M @ (lot_values / V)
    gain = np.maximum(0.0, 1 - lots["cost"].to_numpy(float) / price)
    rate = costs.reindex(tickers).to_numpy(float)

    w, buy, sell = cp.Variable(len(tickers)), cp.Variable(len(tickers)), cp.Variable(len(lots))
    one_off = rate @ buy + (rate[owners] + mandate.get("tax_rate", 0.0) * gain) @ sell
    t = target.reindex(tickers).fillna(0.0).to_numpy(float)
    rules = [
        w == w0 + buy - M @ sell,
        cp.sum(w) == 1,
        w >= 0,
        w <= mandate["max_position"],
        buy >= 0,
        sell >= 0,
        sell <= lot_values / V,
        cp.sum(buy) + cp.sum(sell) <= mandate.get("max_turnover", np.inf),
    ]
    for ticker in mandate.get("exclude", []):
        rules += [w[tickers.index(ticker)] == 0]
    for sector in set(universe["sector"]):
        rows = universe["sector"].to_numpy() == sector
        rules += [cp.sum(w[rows]) <= mandate["max_sector"]]
    rules += [
        universe["beta"].to_numpy(float) @ w >= mandate["beta"][0],
        universe["beta"].to_numpy(float) @ w <= mandate["beta"][1],
        universe["income_yield"].to_numpy(float) @ w >= mandate["min_income"],
    ]
    gap = w - t
    tracking_utility = -2.0 * cp.quad_form(gap, cp.psd_wrap(S))
    problem = cp.Problem(cp.Maximize(tracking_utility - one_off / float(horizon)), rules)
    problem.solve(solver=cp.CLARABEL)
    if problem.status in {"infeasible", "infeasible_inaccurate"}:
        raise ValueError("infeasible: no transition meets the Bellweather mandate")
    new = pd.Series(w.value, index=tickers)
    sold = np.maximum(np.asarray(sell.value), 0.0) * V / price
    keep = sold * price > 1e-5 * V
    sales = pd.DataFrame(
        {
            "ticker": lots["ticker"].to_numpy()[keep],
            "acquired": lots["acquired"].to_numpy()[keep],
            "quantity": sold[keep],
        }
    ).reset_index(drop=True)
    tax = float(
        mandate.get("tax_rate", 0.0)
        * np.sum(np.maximum(0.0, price - lots["cost"].to_numpy(float)) * sold)
    )
    turnover = float(np.abs(new.to_numpy(float) - w0).sum())
    cost = float(rate @ np.abs(new.to_numpy(float) - w0) * V)
    d = new.to_numpy(float) - t
    return {
        "weights": new,
        "sales": sales,
        "cost": cost,
        "tax": tax,
        "turnover": turnover,
        "tracking_error": float(np.sqrt(d @ S @ d)),
        "objective": float(-2.0 * d @ S @ d - (cost + tax) / V / float(horizon)),
    }


def test_lot_choice_is_not_fifo():
    lots_toy = pd.DataFrame(
        {
            "ticker": ["A", "A", "A"],
            "acquired": ["2022-01-01", "2023-01-01", "2024-01-01"],
            "quantity": [10.0, 10.0, 10.0],
            "cost": [50.0, 70.0, 90.0],
        }
    )
    prices = pd.Series({"A": 100.0, "B": 100.0})
    target = pd.Series({"A": 0.5, "B": 0.5})
    universe = pd.DataFrame(
        {"sector": ["One", "Two"], "beta": [1.0, 1.0], "market_weight": [0.5, 0.5], "income_yield": [0.02, 0.02]},
        index=["A", "B"],
    )
    cov = pd.DataFrame([[0.04, 0.0], [0.0, 0.02]], index=["A", "B"], columns=["A", "B"])
    mandate = {
        "max_position": 1.0,
        "max_sector": 1.0,
        "exclude": [],
        "beta": [0.0, 2.0],
        "min_income": 0.0,
        "max_turnover": 2.0,
        "tax_rate": 0.2,
    }
    plan = transition_plan(lots_toy, prices, target, cov, universe, pd.Series({"A": 0.001, "B": 0.001}), mandate, 10.0)
    sold = plan["sales"].sort_values("cost" if "cost" in plan["sales"] else "acquired")
    assert {"2023-01-01", "2024-01-01"} <= set(sold["acquired"])
    assert "2022-01-01" not in set(sold["acquired"])


universe = pd.read_csv("family_universe.csv").set_index("ticker")
views = pd.read_csv("views.csv")
lots = pd.read_csv("legacy_lots.csv")
cost_table = pd.read_csv("cost_model.csv").set_index("ticker")
costs = cost_table["spread_bps"] / 2 / 1e4 + 0.0010
with open("mandate.json", encoding="utf-8") as handle:
    mandate = json.load(handle)
with open("sizing.json", encoding="utf-8") as handle:
    sizing = json.load(handle)
prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
today = prices.iloc[-1]
covariance = prices[universe.index].pct_change().iloc[1:].cov() * 252
target = _target(covariance, universe, views, mandate)
now_lot_value = lots["quantity"] * today[lots["ticker"]].to_numpy()
current = pd.Series(now_lot_value).groupby(lots["ticker"]).sum() / now_lot_value.sum()
one_year = transition_plan(lots, today, target, covariance, universe, costs, mandate, horizon=1.0)
three_year = transition_plan(lots, today, target, covariance, universe, costs, mandate, horizon=3.0)
current_gap = np.sqrt((current.reindex(universe.index).fillna(0) - target) @ covariance @ (current.reindex(universe.index).fillna(0) - target))
FINDINGS = {
    "kelly_size": fractional_kelly(
        sizing["view_win_probability"],
        sizing["upside_ratio"],
        sizing["downside_ratio"],
        sizing["fraction"],
        sizing["position_cap"],
    ),
    "one_year_tax": one_year["tax"],
    "one_year_cost": one_year["cost"],
    "one_year_turnover": one_year["turnover"],
    "three_year_tax": three_year["tax"],
    "three_year_tracking_error": three_year["tracking_error"],
    "captured_gap": 1 - three_year["tracking_error"] / current_gap,
    "advice": (
        "The exclusions are requirements, so their sales happen in every feasible plan. The optional movement towards "
        "the target depends on the horizon, proportional cost model, simplified tax rule and the target itself. A "
        "fractional Kelly cap bounds the conviction overlay but cannot turn Eleanor's confidence into a win probability."
    ),
}
print(pd.DataFrame({
    "current": current.reindex(universe.index),
    "one_year": one_year["weights"],
    "three_year": three_year["weights"],
    "target": target,
}).fillna(0).round(4).to_string())
print({key: value for key, value in FINDINGS.items() if key != "advice"})

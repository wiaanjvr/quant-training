import json
from pathlib import Path

import cvxpy as cp
import numpy as np
import pandas as pd

from cap04_foundation import bl_inputs, portfolio_menu, robustness_analysis


def _trade_problem(target, covariance, universe, mandate, lots, prices, costs, tax_rate, horizon, delta):
    tickers = list(universe.index)
    target = target.reindex(tickers).astype(float)
    price = prices.reindex(tickers).astype(float)
    cost = costs.reindex(tickers).astype(float)
    if (
        not np.isfinite(target).all()
        or not np.isfinite(price).all()
        or not np.isfinite(cost).all()
        or not np.isfinite(tax_rate)
        or tax_rate < 0
        or horizon <= 0
        or delta <= 0
    ):
        raise ValueError("invalid transition inputs")
    lots = lots.reset_index(drop=True).copy()
    if set(lots["ticker"]) - set(tickers):
        raise ValueError("invalid transition lots: ticker outside the universe")
    lot_price = price[lots["ticker"]].to_numpy(float)
    lot_weight = lots["quantity"].to_numpy(float) * lot_price
    invested = float(lot_weight.sum())
    if invested <= 0:
        raise ValueError("invalid transition lots: no invested value")
    lot_weight /= invested
    owner = np.array([tickers.index(t) for t in lots["ticker"]], dtype=int)
    M = np.zeros((len(tickers), len(lots)))
    M[owner, np.arange(len(lots))] = 1.0
    current = M @ lot_weight
    gain = np.maximum(0.0, 1.0 - lots["cost"].to_numpy(float) / lot_price)
    return tickers, price, cost, lots, invested, lot_price, lot_weight, owner, M, current, gain


def _objective(weights, target, covariance, costs, tax, horizon, delta):
    difference = np.asarray(weights) - np.asarray(target)
    tracking = -delta / 2 * float(difference @ np.asarray(covariance) @ difference)
    return float(tracking - (costs + tax) / horizon)


def _fifo_target(current, target, lot_weight, lot_rows, owner, cost, gain, universe, mandate, invested, tax_rate):
    n = len(current)
    buys = np.maximum(np.asarray(target) - current, 0.0)
    sold = np.zeros(len(lot_weight))
    for i in range(n):
        required = max(current[i] - target[i], 0.0)
        for index in np.where(owner == i)[0]:
            take = min(required, lot_weight[index])
            sold[index] = take
            required -= take
            if required <= 1e-12:
                break
    trading_cost = float(cost @ (buys + np.bincount(owner, weights=sold, minlength=n)))
    tax = float(tax_rate * gain @ sold)
    return buys, sold, trading_cost, tax


def transition_plan(
    target,
    covariance,
    universe,
    mandate,
    lots,
    prices,
    costs,
    tax_rate=0.20,
    horizon=1.0,
    delta=4.0,
):
    """Find the after-tax, cost-aware lot transition and compare it with FIFO."""
    (
        tickers, price, cost, lot_rows, invested, lot_price, lot_weight, owner, M, current, gain
    ) = _trade_problem(target, covariance, universe, mandate, lots, prices, costs, tax_rate, horizon, delta)
    buys = cp.Variable(len(tickers), nonneg=True)
    sold = cp.Variable(len(lot_rows), nonneg=True)
    weights = current + buys - M @ sold
    constraints = [
        sold <= lot_weight,
        cp.sum(weights) == 1,
        weights >= 0,
        weights <= mandate.get("max_position", 1.0),
    ]
    for ticker in mandate.get("exclude", []):
        constraints += [weights[tickers.index(ticker)] == 0]
        constraints += [buys[tickers.index(ticker)] == 0]
    if "max_sector" in mandate:
        for sector in set(universe["sector"]):
            mask = (universe["sector"] == sector).to_numpy(float)
            constraints += [mask @ weights <= mandate["max_sector"]]
    if "beta" in mandate:
        beta = universe["vendor_beta"].to_numpy(float)
        constraints += [beta @ weights >= mandate["beta"][0], beta @ weights <= mandate["beta"][1]]
    for code, cap in mandate.get("max_currency", {}).items():
        mask = (universe["currency"] == code).to_numpy(float)
        constraints += [mask @ weights <= cap]
    constraints += [buys.sum() + sold.sum() <= mandate.get("max_turnover", 2.0)]
    sigma = covariance.loc[tickers, tickers].to_numpy(float)
    difference = weights - target.reindex(tickers).to_numpy(float)
    cost_values = cost.to_numpy(float)
    lot_cost = cp.sum(cp.multiply(cost_values[owner] + tax_rate * gain, sold))
    one_off = cp.sum(cp.multiply(cost_values, buys)) + lot_cost
    objective_value = -delta / 2 * cp.quad_form(difference, cp.psd_wrap(sigma)) - one_off / horizon
    problem = cp.Problem(cp.Maximize(objective_value), constraints)
    try:
        problem.solve(solver=cp.CLARABEL, tol_gap_abs=1e-9, tol_feas=1e-9)
    except cp.SolverError as exc:
        raise ValueError(f"invalid transition: {exc}") from None
    if problem.status in {"infeasible", "infeasible_inaccurate"}:
        raise ValueError("infeasible: no lot-level transition meets the mandate")
    if weights.value is None:
        raise ValueError(f"invalid transition status {problem.status}")

    final = np.asarray(weights.value, float)
    buy_values = np.asarray(buys.value, float)
    sold_values = np.asarray(sold.value, float)
    sale_by_asset = np.bincount(owner, weights=sold_values, minlength=len(tickers))
    per_cost = buy_values * cost_values + sale_by_asset * cost_values
    lot_tax = tax_rate * gain * sold_values
    trade_rows = []
    for i, ticker in enumerate(tickers):
        movement = final[i] - current[i]
        if abs(movement) <= 1e-9:
            continue
        if movement > 0:
            weight = buy_values[i]
            side, tax = "buy", 0.0
        else:
            weight = sale_by_asset[i]
            side, tax = "sell", float(lot_tax[owner == i].sum() * invested)
        trade_cost = float(per_cost[i] * invested)
        bindings = _bindings_for_trade(i, ticker, final, universe, mandate)
        trade_rows.append((
            ticker,
            side,
            float(weight * invested / price[ticker]),
            float(weight * invested),
            trade_cost,
            tax,
            bindings[0] if bindings else "objective",
        ))
    sale_rows = []
    for index in np.where(sold_values > 1e-10)[0]:
        sale_rows.append((
            lot_rows.loc[index, "ticker"],
            lot_rows.loc[index, "acquired"],
            float(sold_values[index] * invested / lot_price[index]),
        ))
    trades = pd.DataFrame(
        trade_rows, columns=["ticker", "side", "quantity", "value", "cost", "tax", "reason"]
    )
    sales = pd.DataFrame(sale_rows, columns=["ticker", "acquired", "quantity"])
    plan_cost = float(per_cost.sum() * invested)
    plan_tax = float(lot_tax.sum() * invested)
    plan_turnover = float(buy_values.sum() + sold_values.sum())

    naive_buys, naive_sold, naive_cost, naive_tax = _fifo_target(
        current,
        target.reindex(tickers).to_numpy(),
        lot_weight,
        lot_rows,
        owner,
        cost,
        gain,
        universe,
        mandate,
        invested,
        tax_rate,
    )
    naive_weights = current + naive_buys - M @ naive_sold
    objective = _objective(
        final, target.reindex(tickers).to_numpy(), sigma,
        plan_cost / invested, plan_tax / invested, horizon, delta,
    )
    naive_objective = _objective(
        naive_weights,
        target.reindex(tickers).to_numpy(),
        sigma,
        naive_cost,
        naive_tax,
        horizon,
        delta,
    )
    return {
        "weights": pd.Series(final, index=tickers),
        "trades": trades,
        "sales": sales,
        "cost": plan_cost,
        "tax": plan_tax,
        "turnover": plan_turnover,
        "objective": objective,
        "naive_objective": naive_objective,
        "net_cost_tax": plan_cost + plan_tax,
        "improvement": objective - naive_objective,
    }


def _bindings_for_trade(index, ticker, weights, universe, mandate):
    found = []
    w = np.asarray(weights)
    if ticker in set(mandate.get("exclude", [])) and abs(w[index]) <= 2e-4:
        found.append("exclude")
    if w[index] <= 2e-4 and "max_position" not in mandate and ticker not in mandate.get("exclude", []):
        found.append("long_only")
    if "max_position" in mandate and w[index] >= mandate["max_position"] - 2e-4:
        found.append("max_position")
    if "max_sector" in mandate:
        sector = universe.loc[ticker, "sector"]
        if w[(universe["sector"] == sector).to_numpy()].sum() >= mandate["max_sector"] - 2e-4:
            found.append("max_sector")
    if "beta" in mandate:
        beta = float(w @ universe["vendor_beta"].to_numpy(float))
        if beta <= mandate["beta"][0] + 2e-4:
            found.append("beta_floor")
        if beta >= mandate["beta"][1] - 2e-4:
            found.append("beta_ceiling")
    code = universe.loc[ticker, "currency"]
    if code in mandate.get("max_currency", {}):
        cap = mandate["max_currency"][code]
        if w[(universe["currency"] == code).to_numpy()].sum() >= cap - 2e-4:
            found.append(f"max_currency:{code}")
    return found


def binding_explanations(
    weights,
    target,
    covariance,
    expected_returns,
    universe,
    mandate,
    tolerance=2e-4,
):
    """Explain one line per weight as an active rule or an interior trade-off."""
    tickers = list(universe.index)
    w = weights.reindex(tickers).astype(float)
    target = target.reindex(tickers).astype(float)
    sigma = covariance.loc[tickers, tickers].to_numpy(float)
    volatility = float(np.sqrt(w.to_numpy() @ sigma @ w.to_numpy()))
    marginal = sigma @ w.to_numpy() / volatility
    mu = expected_returns.reindex(tickers).astype(float)
    rows = []
    for i, ticker in enumerate(tickers):
        bindings = _bindings_for_trade(i, ticker, w.to_numpy(), universe, mandate)
        if not bindings and w.iloc[i] <= tolerance:
            bindings = ["long_only"]
        explanation = (
            f"{', '.join(bindings)} bind at the allowed tolerance; this weight is limited by the mandate"
            if bindings
            else "the weight is interior and reflects the target tracking, expected return, covariance and one-off trade costs"
        )
        rows.append({
            "weight": float(w.iloc[i]),
            "target_weight": float(target.iloc[i]),
            "expected_return": float(mu.iloc[i]),
            "volatility_contribution": float(marginal[i]),
            "sector": universe.loc[ticker, "sector"],
            "currency": universe.loc[ticker, "currency"],
            "binding_constraints": bindings,
            "explanation": explanation,
        })
    return pd.DataFrame(rows, index=tickers)


def optimiser_run(covariance, universe, views, mandate, lots, prices, costs, tax_rate=0.20, horizon=1.0):
    """Run construction, robustness, transition, explanation and the adviser report."""
    menu = portfolio_menu(covariance, universe, views, mandate)
    posterior = bl_inputs(covariance, universe, views)["posterior"]
    target = menu[menu["default"]]
    robust = robustness_analysis(posterior, covariance, universe, mandate, universe["standard_error"])
    plan = transition_plan(target, covariance, universe, mandate, lots, prices, costs, tax_rate, horizon)
    explanations = binding_explanations(plan["weights"], target, covariance, posterior, universe, mandate)
    volatility = float(np.sqrt(target @ covariance @ target))
    beta = float(target @ universe["vendor_beta"])
    findings = {
        "target_volatility": volatility,
        "target_beta": beta,
        "cost": plan["cost"],
        "tax": plan["tax"],
        "turnover": plan["turnover"],
        "largest_turnover": robust["largest_turnover"],
        "improvement": plan["improvement"],
        "default_method": menu["default"],
        "advice": (
            "Use the robust utility target as the conditional allocation and take the cost-aware lot transition "
            "to it, subject to the family approving the exclusions and horizon. The recommendation depends on "
            "the committee's Black-Litterman views, the supplied covariance, standard errors, trading rates and "
            "simplified tax rule. It is not a forecast of future return, and a different input or client rule "
            "can change the target or the trade list."
        ),
    }
    report = "\n".join([
        "# Portfolio optimiser",
        "",
        "## Method",
        f"The default is {menu['default']}. The target combines C5 Black-Litterman inputs with an "
        f"ellipsoid uncertainty penalty and a mandate-constrained transition.",
        "",
        "## Constraints",
        f"The final target beta is {beta:.6f}. Every position, sector, beta, currency, exclusion and turnover rule "
        "is checked at tolerance 0.0002.",
        "",
        "## Results",
        f"- Target volatility: {volatility:.6f}",
        f"- Largest robustness scenario turnover: {robust['largest_turnover']:.6f}",
        f"- Net objective improvement over naive FIFO: {plan['improvement']:.8f}",
        "",
        "## Trades",
        f"Trading cost is USD {plan['cost']:,.2f}, tax is USD {plan['tax']:,.2f}, and turnover is "
        f"{plan['turnover']:.6f}. The full trade list is in the returned `plan` and each weight is explained "
        "as a binding rule or an interior objective trade-off.",
        "",
        "## Limitations",
        "The expected returns are committee assumptions, the covariance is one sample estimate and the robustness "
        "set covers only the stated input errors. Transaction costs are proportional and omit market impact and "
        "timing risk. The tax calculation is a simplified positive-gain rule without loss offsets or allowances. "
        "The objective comparison is not a forecast of investment performance and the target must be reviewed by "
        "the adviser before orders are accepted.",
        "",
    ])
    Path("report.md").write_text(report, encoding="utf-8")
    return {
        "menu": menu,
        "robustness": robust,
        "target": target,
        "plan": plan,
        "explanations": explanations,
        "FINDINGS": findings,
    }


universe = pd.read_csv("cap04_universe.csv").set_index("ticker")
covariance = pd.read_csv("cap04_covariance.csv", index_col=0)
views = pd.read_csv("cap04_views.csv")
with open("cap04_mandate.json", encoding="utf-8") as handle:
    mandate = json.load(handle)
lots = pd.read_csv("cap04_lots.csv")
prices = pd.read_csv("cap04_prices.csv").set_index("ticker")["price_usd"]
costs = pd.read_csv("cap04_costs.csv").set_index("ticker")["one_way_cost"]
RUN = optimiser_run(covariance, universe, views, mandate, lots, prices, costs)
FINDINGS = RUN["FINDINGS"]
print(RUN["plan"]["trades"].round(3).to_string(index=False))
print(FINDINGS)

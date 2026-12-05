import json

import numpy as np
import pandas as pd

from cap04_foundation import bl_inputs, portfolio_menu
from qcheck import check, expect, short


U = pd.read_csv("cap04_universe.csv").set_index("ticker")
C = pd.read_csv("cap04_covariance.csv", index_col=0)
VIEWS = pd.read_csv("cap04_views.csv")
LOTS = pd.read_csv("cap04_lots.csv")
P = pd.read_csv("cap04_prices.csv").set_index("ticker")["price_usd"]
COSTS = pd.read_csv("cap04_costs.csv").set_index("ticker")["one_way_cost"]
M = json.load(open("cap04_mandate.json", encoding="utf-8"))
T = list(U.index)
_CACHE = {}


def run(s):
    if "run" not in _CACHE:
        _CACHE["run"] = s.call("optimiser_run", C, U, VIEWS, M, LOTS, P, COSTS)
    return _CACHE["run"]


def current_book():
    lot_value = LOTS["quantity"] * P[LOTS["ticker"]].to_numpy()
    weights = pd.Series(0.0, index=T)
    weights.update(lot_value.groupby(LOTS["ticker"]).sum() / lot_value.sum())
    return weights, float(lot_value.sum())


def plan_feasible(weights):
    w = weights.reindex(T).to_numpy(float)
    if abs(w.sum() - 1) > 2e-4 or w.min() < -2e-4 or w.max() > M["max_position"] + 2e-4:
        return False
    for ticker in M["exclude"]:
        if abs(w[T.index(ticker)]) > 2e-4:
            return False
    for sector in set(U["sector"]):
        if w[(U["sector"] == sector).to_numpy()].sum() > M["max_sector"] + 2e-4:
            return False
    beta = w @ U["vendor_beta"].to_numpy()
    if not M["beta"][0] - 2e-4 <= beta <= M["beta"][1] + 2e-4:
        return False
    for code, cap in M["max_currency"].items():
        if w[(U["currency"] == code).to_numpy()].sum() > cap + 2e-4:
            return False
    return True


@check("The integrated result has every promised section", concept="opt.mandate_constraints",
       feedback="The run returns the menu, robustness table, default target, transition, weight explanations and one structured FINDINGS dict.")
def shape(s):
    got = run(s)
    expect.true(isinstance(got, dict) and set(got) >= {"menu", "robustness", "target", "plan", "explanations", "FINDINGS"},
                f"`optimiser_run` returned the wrong sections: {short(got)}.")
    plan = got["plan"]
    expect.true({"weights", "trades", "sales", "cost", "tax", "turnover", "objective",
                 "naive_objective", "net_cost_tax", "improvement"} <= set(plan),
                f"The transition plan is missing keys: {short(plan)}.")


@check("The default target and final transition both obey the mandate", concept="opt.mandate_constraints",
       feedback="A transition is not allowed to escape the client rules. Apply the same budget, bounds, sectors, beta, currency and exclusions to target and final weights.")
def mandate(s):
    got = run(s)
    expect.equal(got["menu"]["default"], "robust_utility", what="the optimiser's default method")
    expect.true(list(got["target"].index) == T, "The default target is not indexed in universe order.")
    plan = got["plan"]
    expect.true(isinstance(plan["weights"], pd.Series) and list(plan["weights"].index) == T,
                "The final transition weights have the wrong labels.")
    expect.true(plan_feasible(plan["weights"]), "The final transition breaks an Ashcombe mandate rule.")


@check("Trades and lot sales are internally consistent", category="numerical", concept="opt.tax_aware",
       feedback="Aggregate sales from the selected lots by ticker, turn every weight change into shares, and reconcile both cost and tax from the supplied tables.")
def trades(s):
    got = run(s)
    plan = got["plan"]
    current, value = current_book()
    trades = plan["trades"]
    sales = plan["sales"]
    expect.true(isinstance(trades, pd.DataFrame) and list(trades.columns) ==
                ["ticker", "side", "quantity", "value", "cost", "tax", "reason"],
                f"The trades table has the wrong columns: {short(trades)}.")
    expect.true(isinstance(sales, pd.DataFrame) and list(sales.columns) == ["ticker", "acquired", "quantity"],
                f"The sales table has the wrong columns: {short(sales)}.")
    sold = pd.Series(0.0, index=range(len(LOTS)))
    key = {(row.ticker, row.acquired): i for i, row in enumerate(LOTS.itertuples())}
    for row in sales.itertuples():
        index = key[(row.ticker, row.acquired)]
        sold[index] += row.quantity
    expect.true(np.all(sold.to_numpy() >= -1e-7) and np.all(sold.to_numpy() <= LOTS["quantity"].to_numpy() + 1e-4),
                "The transition sells more shares than an open lot holds.")
    sale_quantity = sold.groupby(LOTS["ticker"]).sum()
    for ticker, row in trades.set_index("ticker").iterrows():
        movement = float(plan["weights"][ticker] - current[ticker])
        expected_value = abs(movement) * value
        expect.close(float(row["value"]), expected_value, rel=1e-4, tol=.02,
                     what=f"{ticker} trade value")
        expect.close(float(row["quantity"]), expected_value / P[ticker], rel=1e-4, tol=1e-4,
                     what=f"{ticker} share quantity")
        if row["side"] == "sell":
            expect.close(float(sale_quantity.get(ticker, 0)), float(row["quantity"]), rel=1e-4, tol=1e-4,
                         what=f"{ticker} sold from tax lots")
    tax = 0.0
    for i, quantity in sold.items():
        tax += quantity * max(0.0, P[LOTS.loc[i, "ticker"]] - LOTS.loc[i, "cost"]) * .20
    cost = float((trades["cost"]).sum())
    expect.close(plan["tax"], tax, rel=1e-5, tol=.02, what="transition tax")
    expect.close(plan["cost"], cost, rel=1e-8, tol=.01, what="transition cost")
    expect.close(plan["turnover"], float(trades["value"].sum() / value), rel=1e-4, tol=2e-4,
                 what="transition turnover")


@check("Cost and tax are no worse than a naive FIFO rebalance", category="numerical",
       concept="opt.cost_aware_objective",
       feedback="Evaluate both transitions with exactly the same tracking utility, covariance, horizon, costs and positive-gain tax. The difference is the integrated objective, not a historical return.")
def objective(s):
    got = run(s)
    plan = got["plan"]
    expect.true(plan["objective"] >= plan["naive_objective"] - 1e-7,
                f"The cost-aware objective {plan['objective']:.8f} is below naive FIFO {plan['naive_objective']:.8f}.")
    expect.close(plan["improvement"], plan["objective"] - plan["naive_objective"], rel=1e-10, tol=1e-12,
                 what="objective improvement")
    expect.close(plan["net_cost_tax"], plan["cost"] + plan["tax"], rel=1e-12, tol=.01,
                 what="net cost and tax")


@check("Weight explanations distinguish binding rules from objective choices", concept="opt.mandate_constraints",
       feedback="For each ticker list the active constraint groups within tolerance. Interior rows should say the move is an objective trade-off, not invent a binding rule.")
def explanations(s):
    got = run(s)
    table = got["explanations"]
    columns = ["weight", "target_weight", "expected_return", "volatility_contribution",
               "sector", "currency", "binding_constraints", "explanation"]
    expect.true(isinstance(table, pd.DataFrame) and list(table.index) == T and list(table.columns) == columns,
                f"The explanations table has the wrong shape: {short(table)}.")
    for ticker in M["exclude"]:
        expect.true("exclude" in table.loc[ticker, "binding_constraints"],
                    f"{ticker} is excluded but its binding explanation omits 'exclude'.")
    expect.true(all(isinstance(x, list) for x in table["binding_constraints"]),
                "binding_constraints must be a list for every weight.")
    sigma = np.sqrt(got["plan"]["weights"] @ C @ got["plan"]["weights"])
    marginal = C.to_numpy() @ got["plan"]["weights"].to_numpy() / sigma
    expect.seq_close(table["volatility_contribution"], marginal, tol=2e-7,
                     what="marginal portfolio volatility by holding")


@check("The report has every section and the same figures as the run", concept="se.reproducibility",
       feedback="Write the requested headings and format each computed figure from the result, not from memory. Limitations must say what the assumptions and scenario model cannot establish.")
def report(s):
    got = run(s)
    s.report(["Method", "Constraints", "Results", "Trades", "Limitations"], min_words=8)
    plan = got["plan"]
    target = got["target"]
    figures = {
        "target volatility": round(float(np.sqrt(target @ C @ target)), 6),
        "largest scenario turnover": round(got["robustness"]["largest_turnover"], 6),
        "net objective improvement": round(plan["improvement"], 8),
        "trading cost": round(plan["cost"], 2),
        "tax": round(plan["tax"], 2),
    }
    s.expect_figures_reported(figures, rel=1e-5)


@check("FINDINGS reproduce from the integrated run", concept="se.reproducibility",
       feedback="Volatility and beta come from the returned target; cost, tax, turnover and improvement come from the returned plan; the advice names the conditional assumptions.")
def findings(s):
    got = run(s)
    fields = {
        "target_volatility": "number",
        "target_beta": "number",
        "cost": "number",
        "tax": "number",
        "turnover": "number",
        "largest_turnover": "number",
        "improvement": "number",
        "default_method": ("robust_utility",),
        "advice": "text",
    }
    found = s.findings(fields, variable="FINDINGS", min_words=40)
    target, plan = got["target"], got["plan"]
    expect.close(found["target_volatility"], float(np.sqrt(target @ C @ target)), kind="numerical",
                 what="FINDINGS['target_volatility']")
    expect.close(found["target_beta"], float(target @ U["vendor_beta"]), kind="numerical",
                 what="FINDINGS['target_beta']")
    for key in ("cost", "tax", "turnover", "improvement"):
        expect.close(found[key], plan[key], rel=1e-9, tol=1e-7, what=f"FINDINGS[{key!r}]")
    expect.equal(found["default_method"], "robust_utility", what="FINDINGS['default_method']")


@check("No data supplied to the run is changed", category="quality", concept="se.assertions",
       feedback="Copy mutable data and construct new outputs. A proposal for one family must not edit the mandate, lots, universe or source views.")
def no_mutation(s):
    # Calling all integrated machinery for a no-mutation check is intentionally rare; the individual transition
    # covers the lot-level mutable path while the foundation checks cover the source tables in prior parts.
    target = portfolio_menu(C, U, VIEWS, M)["robust_utility"]
    s.expect_no_mutation("transition_plan", target.copy(), C.copy(), U.copy(), dict(M), LOTS.copy(), P.copy(), COSTS.copy())


@check("Invalid horizons and missing cost labels fail clearly", category="edge", concept="opt.cost_aware_objective",
       feedback="A horizon must be positive and finite, and each holding needs a one-way cost. Invalid data is a contract error, not an approximate trade.")
def invalid(s):
    target = portfolio_menu(C, U, VIEWS, M)["robust_utility"]
    err = expect.raises(ValueError, s.fn("transition_plan"), target, C, U, M, LOTS, P, COSTS, 0.2, 0.0,
                        what="transition_plan with a zero horizon")
    expect.true(str(err).lower().startswith("invalid"), f"The horizon error is {err!r}.")


@check("Hidden check: a lot at a loss is selected before a gain lot", hidden=True, category="edge",
       concept="opt.tax_aware",
       feedback="For the same holding and required sale, positive gain per unit is a linear cost. A high-basis loss lot is cheaper than a low-basis gain lot under the firm's no-offset rule.")
def hidden_lots(s):
    u = pd.DataFrame({
        "sector": ["One", "Two"],
        "currency": ["USD", "USD"],
        "vendor_beta": [1.0, 1.0],
        "standard_error": [.02, .02],
        "market_weight": [.5, .5],
    }, index=pd.Index(["A", "B"], name="ticker"))
    sigma = pd.DataFrame([[.04, .0], [.0, .05]], index=u.index, columns=u.index)
    target = pd.Series([.2, .8], index=u.index)
    lots = pd.DataFrame([
        ("A", "2020-01-01", 3.0, 60.0),
        ("A", "2024-01-01", 4.0, 120.0),
        ("B", "2023-01-01", 3.0, 100.0),
    ], columns=["ticker", "acquired", "quantity", "cost"])
    prices = pd.Series([100.0, 100.0], index=u.index)
    costs = pd.Series([.001, .001], index=u.index)
    plan = s.call("transition_plan", target, sigma, u, {}, lots, prices, costs, .2, 1.0, 100.0)
    sales = plan["sales"].set_index("acquired")
    expect.true(sales.loc["2024-01-01", "quantity"] >= 3.999 - 1e-4,
                f"The loss lot was not fully sold first: {short(plan['sales'])}.")


@check("Hidden check: an impossible transition is not rounded into compliance", hidden=True, category="edge",
       concept="opt.infeasibility",
       feedback="A zero position cap together with exclusions or a turnover limit can make the transition infeasible. Raise ValueError beginning 'infeasible', not a nearest portfolio.")
def hidden_infeasible(s):
    target = portfolio_menu(C, U, VIEWS, M)["robust_utility"]
    mandate = dict(M)
    mandate["max_turnover"] = .001
    err = expect.raises(ValueError, s.fn("transition_plan"), target, C, U, mandate, LOTS, P, COSTS,
                        what="transition with almost no allowed turnover")
    expect.true(str(err).lower().startswith("infeasible"), f"The transition error is {err!r}.")


@check("One target-to-trade solve finishes below five seconds", category="efficiency", concept="ds.benchmarking",
       feedback="A lot-level QP is a bounded convex solve. Do not enumerate lot subsets or run the robustness grid again inside the transition.")
def performance(s):
    target = portfolio_menu(C, U, VIEWS, M)["robust_utility"]
    seconds = s.seconds("transition_plan", target, C, U, M, LOTS, P, COSTS)
    expect.true(seconds < 5.0, f"The lot transition took {seconds:.3f} seconds; the one-portfolio limit is five.")

import json

import numpy as np
import pandas as pd
from scipy.optimize import LinearConstraint, Bounds, minimize, nnls

from qcheck import check, expect, short


U = pd.read_csv("family_universe.csv").set_index("ticker")
VIEWS = pd.read_csv("views.csv")
LOTS = pd.read_csv("legacy_lots.csv")
M = json.load(open("mandate.json"))
SIZING = json.load(open("sizing.json"))
P = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
TODAY = P.iloc[-1]
COV = P[U.index].pct_change().iloc[1:].cov() * 252
COSTS = pd.read_csv("cost_model.csv").set_index("ticker")["spread_bps"] / 2 / 1e4 + 0.0010
T = list(U.index)
N, L = len(T), len(LOTS)
LOT_PRICE = TODAY[LOTS["ticker"]].to_numpy(float)
LOT_VALUE = LOTS["quantity"].to_numpy(float) * LOT_PRICE
V = float(LOT_VALUE.sum())
OWNER = np.array([T.index(ticker) for ticker in LOTS["ticker"]])
LOT_MATRIX = np.zeros((N, L))
LOT_MATRIX[OWNER, np.arange(L)] = 1.0
W0 = LOT_MATRIX @ (LOT_VALUE / V)
GAIN = np.maximum(0.0, 1 - LOTS["cost"].to_numpy(float) / LOT_PRICE)
FEAS = 2e-4
FIELDS = {
    "kelly_size": "number",
    "one_year_tax": "number",
    "one_year_cost": "number",
    "one_year_turnover": "number",
    "three_year_tax": "number",
    "three_year_tracking_error": "number",
    "captured_gap": "number",
    "advice": "text",
}


def scipy_target():
    """Independent SLSQP Black-Litterman target used only to form the account-level target."""
    S = COV.to_numpy(float)
    market = U["market_weight"].to_numpy(float)
    market /= market.sum()
    delta = 0.05 / (market @ S @ market)
    prior = delta * S @ market
    Pview = np.array([
        [1.0 if ticker == row.long else -1.0 if isinstance(row.short, str) and ticker == row.short else 0.0
         for ticker in T]
        for row in VIEWS.itertuples()
    ])
    conf = VIEWS["confidence"].to_numpy(float)
    omega = np.diag((1 - conf) / conf * np.einsum("ij,jk,ik->i", Pview, 0.05 * S, Pview))
    mu = prior + 0.05 * S @ Pview.T @ np.linalg.solve(
        Pview @ (0.05 * S) @ Pview.T + omega, VIEWS["q"].to_numpy(float) - Pview @ prior
    )
    rows, low, high = [], [], []
    rows.append(np.ones(N)); low.append(1.0); high.append(1.0)
    beta = U["beta"].to_numpy(float)
    income = U["income_yield"].to_numpy(float)
    rows += [beta, income]; low += [M["beta"][0], M["min_income"]]; high += [M["beta"][1], np.inf]
    for sector in set(U["sector"]):
        row = (U["sector"] == sector).to_numpy(float)
        rows.append(row); low.append(-np.inf); high.append(M["max_sector"])
    for ticker in M["exclude"]:
        row = np.eye(N)[T.index(ticker)]
        rows.append(row); low.append(0.0); high.append(0.0)
    def objective(w):
        return -mu @ w + delta / 2 * w @ S @ w
    def jac(w):
        return -mu + delta * S @ w
    constraint = LinearConstraint(np.vstack(rows), np.array(low), np.array(high))
    vol = {"type": "ineq", "fun": lambda w: M["volatility_ceiling"] ** 2 - w @ S @ w,
           "jac": lambda w: -2 * S @ w}
    start = np.full(N, 1 / 8)
    start[np.isin(T, M["exclude"])] = 0
    start /= start.sum()
    result = minimize(objective, start, jac=jac, bounds=Bounds(0, M["max_position"]),
                      constraints=[constraint, vol], method="SLSQP",
                      options={"ftol": 1e-13, "maxiter": 3000})
    assert result.success, result.message
    return pd.Series(result.x, index=T), mu, delta


TARGET, POSTERIOR, DELTA = scipy_target()


def plan_from(s, horizon, **kwargs):
    got = s.call("transition_plan", LOTS, TODAY, TARGET, COV, U, COSTS, M, horizon)
    expect.true(isinstance(got, dict) and {"weights", "sales", "cost", "tax", "turnover", "tracking_error", "objective"} <= set(got),
                f"`transition_plan(horizon={horizon})` returned {short(got)}.")
    return got


def reconstruct(plan):
    sold = np.zeros(L)
    key = {(ticker, str(acquired)): i for i, (ticker, acquired) in enumerate(zip(LOTS["ticker"], LOTS["acquired"]))}
    for row in plan["sales"].itertuples():
        i = key[(row.ticker, str(row.acquired))]
        sold[i] += float(row.quantity)
    s = sold * LOT_PRICE / V
    w = plan["weights"].reindex(T).to_numpy(float)
    buy = np.maximum(0.0, w - W0 + LOT_MATRIX @ s)
    return w, buy, s, sold


def mandate_constraints(x, mandate=M):
    w, buy, sell = x[:N], x[N:2 * N], x[2 * N:]
    G, h = [], []
    def add(row, limit):
        G.append(row); h.append(limit)
    add(np.hstack([-np.eye(N), np.zeros((N, N + L))]), np.zeros(N))
    add(np.hstack([np.eye(N), np.zeros((N, N + L))]), np.full(N, mandate["max_position"]))
    for sector in set(U["sector"]):
        row = np.zeros(N); row[U["sector"].to_numpy() == sector] = 1
        add(np.r_[row, np.zeros(N + L)][None, :], np.array([mandate["max_sector"]]))
    add(np.r_[U["beta"].to_numpy(float), np.zeros(N + L)][None, :], np.array([mandate["beta"][1]]))
    add(np.r_[-U["beta"].to_numpy(float), np.zeros(N + L)][None, :], np.array([-mandate["beta"][0]]))
    add(np.r_[-U["income_yield"].to_numpy(float), np.zeros(N + L)][None, :], np.array([-mandate["min_income"]]))
    add(np.hstack([np.zeros((N, N)), -np.eye(N), np.zeros((N, L))]), np.zeros(N))
    add(np.hstack([np.zeros((L, 2 * N)), -np.eye(L)]), np.zeros(L))
    add(np.hstack([np.zeros((L, 2 * N)), np.eye(L)]), LOT_VALUE / V)
    add(np.r_[np.zeros(N), np.ones(N + L)][None, :], np.array([mandate["max_turnover"]]))
    return np.vstack(G), np.concatenate(h)


def kkt_plan(plan, horizon):
    w, buy, sale_weight, _ = reconstruct(plan)
    x = np.r_[w, buy, sale_weight]
    A = np.vstack([np.hstack([np.eye(N), -np.eye(N), LOT_MATRIX]), np.r_[np.ones(N), np.zeros(N + L)][None, :]])
    for ticker in M["exclude"]:
        A = np.vstack([A, np.r_[np.eye(N)[T.index(ticker)], np.zeros(N + L)]])
    b = np.r_[W0, 1.0, np.zeros(len(M["exclude"]))]
    G, h = mandate_constraints(x)
    gradient = np.r_[4.0 * COV.to_numpy(float) @ (w - TARGET.to_numpy(float)),
                     COSTS.reindex(T).to_numpy(float) / horizon,
                     (COSTS.reindex(T).to_numpy(float)[OWNER] + M["tax_rate"] * GAIN) / horizon]
    active = G[(G @ x - h) >= -FEAS]
    columns = [A.T, -A.T]
    if len(active):
        columns.append(active.T)
    _, residual = nnls(np.hstack(columns), -gradient)
    return residual, A @ x - b, G @ x - h


@check("Fractional Kelly and its bounds", concept="opt.fractional_kelly",
       feedback="For a gain b and loss d, full Kelly is p/d - (1-p)/b. Apply the fractional multiplier and then the cap; "
       "a negative full Kelly has size zero.")
def kelly(s):
    expected = max(0.0, 0.58 - 0.42 / 1.2) * 0.25
    expect.close(s.call("fractional_kelly", 0.58, 1.2, 1.0, 0.25, 0.10), expected, kind="closed_form",
                 what="fractional_kelly(0.58, 1.2, 1.0, 0.25, 0.10)")
    expect.close(s.call("fractional_kelly", 0.9, 3.0, 1.0, 0.5, 0.10), 0.10, kind="closed_form",
                 what="fractional_kelly(capped)")
    expect.close(s.call("fractional_kelly", 0.1, 0.2, 1.0), 0.0, kind="closed_form",
                 what="fractional_kelly(a negative edge)")


@check("The one-year plan meets every rule", concept="opt.mandate_constraints",
       feedback="The returned weights are shares of the original invested book. Check the budget, bounds, exclusions, "
       "sectors, beta, income floor and the transition's turnover.")
def feasible(s):
    plan = plan_from(s, 1.0)
    w = plan["weights"].reindex(T)
    expect.true(isinstance(w, pd.Series) and abs(w.sum() - 1) <= FEAS, "The transition weights are not a fully invested Series.")
    x = reconstruct(plan)
    G, h = mandate_constraints(np.r_[x[0], x[1], x[2]])
    expect.true(np.max(G @ np.r_[x[0], x[1], x[2]] - h) <= FEAS, "The transition breaks a linear mandate rule.")


@check("Lot sales, cost and tax reproduce", concept="opt.tax_aware",
       feedback="Match each sale to its lot. Cost is the one-way rate on the absolute weight change times V; tax is 20% "
       "of the positive gain on each quantity actually sold.")
def lots_and_money(s):
    plan = plan_from(s, 3.0)
    w, _, _, sold = reconstruct(plan)
    reductions = np.maximum(W0 - w, 0.0)
    expect.seq_close(LOT_MATRIX @ (sold * LOT_PRICE) / V, reductions, tol=FEAS,
                     what="lot sales as shares of the account")
    expect.true(np.min(sold) >= -1e-8 and np.max(sold - LOTS["quantity"].to_numpy(float)) <= FEAS * V / LOT_PRICE.max(),
                "The plan sells a negative quantity or more than a lot.")
    tax = M["tax_rate"] * float(np.maximum(0.0, LOT_PRICE - LOTS["cost"].to_numpy(float)) @ sold)
    cost = float(COSTS.reindex(T).to_numpy(float) @ np.abs(w - W0) * V)
    expect.close(plan["tax"], tax, rel=1e-7, tol=1.0, what="transition_plan(...)[tax]")
    expect.close(plan["cost"], cost, rel=1e-7, tol=1.0, what="transition_plan(...)[cost]")


@check("The plan has a convex KKT certificate", category="numerical", concept="opt.cost_aware_objective",
       feedback="For this convex QP, stationarity with non-negative multipliers on the active rules is an optimality "
       "certificate. The gradient is 4 Sigma(w-target) in the weights and the horizon-adjusted trade costs in each "
       "buy and lot sale.")
def kkt(s):
    plan = plan_from(s, 3.0)
    residual, eq, inequality = kkt_plan(plan, 3.0)
    expect.true(np.max(np.abs(eq)) < FEAS, f"The plan's equality residual is {np.max(np.abs(eq)):.3g}.")
    expect.true(np.max(inequality) < FEAS, f"The plan's largest inequality breach is {np.max(inequality):.3g}.")
    expect.true(residual < 3e-3, f"The transition's KKT stationarity residual is {residual:.3g}.")


@check("A longer horizon spends more tax to close more tracking error", concept="opt.input_sensitivity",
       feedback="The horizon divides a one-off cost, so three years prices the same gain differently from one year. "
       "Compare the plans, not the target, and calculate tracking error afresh.")
def horizon(s):
    one, three = plan_from(s, 1.0), plan_from(s, 3.0)
    expect.true(three["tax"] >= one["tax"] - 10, "Spreading the same tax over three years should not force fewer taxable sales.")
    expect.true(three["tracking_error"] <= one["tracking_error"] + 1e-5,
                "A longer horizon should close at least as much of the tracking gap under this convex objective.")


@check("Tests pass and catch first-in-first-out", concept="se.unit_tests",
       feedback="A correct plan sells the cheapest tax lot. Your test needs a small worked case in which the highest-basis "
       "lots are not the oldest.")
def test_quality(s):
    tests = s.tests()
    expect.true(len(tests) >= 1, "Write at least one `test_` function for lot choice.")
    failed = [(name, message) for name, ok, message in s.run_tests({"transition_plan": s.fn("transition_plan")}) if not ok]
    expect.true(not failed, f"`{failed[0][0]}` fails on the correct plan ({failed[0][1]})." if failed else "")
    s.expect_tests_catch("transition_plan", broken_fifo, "keeps first-in-first-out selling when tax-aware lots cost less")


def broken_fifo(lots, prices, target, cov, universe, costs, mandate, horizon=3.0):
    rows = []
    for ticker in ("A",):
        left = 10.0 + 5.0
        for row in lots[lots["ticker"] == ticker].itertuples():
            sold = min(float(row.quantity), left)
            if sold > 1e-12:
                rows.append((ticker, row.acquired, sold)); left -= sold
            if left <= 1e-12:
                break
    return {"sales": pd.DataFrame(rows, columns=["ticker", "acquired", "quantity"])}


@check("Inputs stay unchanged", category="quality", concept="se.unit_tests",
       feedback="Build new arrays and Series. The lot book, target, covariance, universe, costs and mandate are records, "
       "not scratch space.")
def no_mutation(s):
    s.expect_no_mutation("transition_plan", LOTS.copy(), TODAY.copy(), TARGET.copy(), COV.copy(), U.copy(),
                         COSTS.copy(), json.loads(json.dumps(M)), 3.0)


@check("FINDINGS reproduce from the plans", concept="opt.cost_aware_objective",
       feedback="Use the same one-year and three-year plans, and the firm's Kelly data. Captured gap is one minus the "
       "three-year tracking error divided by the current tracking error.")
def findings(s):
    found = s.findings(FIELDS, min_words=30)
    size = max(0.0, SIZING["view_win_probability"] / SIZING["downside_ratio"]
               - (1 - SIZING["view_win_probability"]) / SIZING["upside_ratio"])
    size = min(size * SIZING["fraction"], SIZING["position_cap"])
    own_target = s.var("target").reindex(T)
    one = s.call("transition_plan", LOTS, TODAY, own_target, COV, U, COSTS, M, 1.0)
    three = s.call("transition_plan", LOTS, TODAY, own_target, COV, U, COSTS, M, 3.0)
    current = pd.Series(W0, index=T)
    now = float(np.sqrt((current - own_target) @ COV @ (current - own_target)))
    expected = {
        "kelly_size": size,
        "one_year_tax": one["tax"],
        "one_year_cost": one["cost"],
        "one_year_turnover": one["turnover"],
        "three_year_tax": three["tax"],
        "three_year_tracking_error": three["tracking_error"],
        "captured_gap": 1 - three["tracking_error"] / now,
    }
    for key, want in expected.items():
        expect.close(found[key], want, rel=1e-5, tol=1e-6, what=f'FINDINGS["{key}"]')


@check("Hidden check", hidden=True, category="edge", concept="opt.infeasibility",
       feedback="A hidden mandate limits total buys and sales too tightly to restore the exclusions and the sector cap. "
       "Raise ValueError beginning 'infeasible' rather than returning an imperfect plan.")
def hidden_infeasible(s):
    mandate = dict(M)
    mandate["max_turnover"] = 0.30
    err = expect.raises(ValueError, s.fn("transition_plan"), LOTS, TODAY, TARGET, COV, U, COSTS, mandate, 3.0,
                        what="transition_plan(..., max_turnover=0.30)")
    expect.true(str(err).lower().startswith("infeasible"), "The infeasibility message must begin 'infeasible'.")


@check("Hidden check", hidden=True, category="numerical", concept="opt.tax_aware",
       feedback="A hidden family has another tax rate and horizon. Recompute the lot gain from each sold quantity; do "
       "not use the Bellweather rate or figures by accident.")
def hidden_rate(s):
    mandate = json.loads(json.dumps(M))
    mandate["tax_rate"] = 0.35
    plan = s.call("transition_plan", LOTS, TODAY, TARGET, COV, U, COSTS, mandate, 2.0)
    w, _, _, sold = reconstruct(plan)
    tax = 0.35 * float(np.maximum(0.0, LOT_PRICE - LOTS["cost"].to_numpy(float)) @ sold)
    expect.close(plan["tax"], tax, rel=1e-6, tol=1.0, what="transition_plan(..., tax_rate=0.35)['tax']")
    expect.true(plan["objective"] <= 0.0, "The cost-aware objective is a non-positive certainty-equivalent tracking loss less costs.")

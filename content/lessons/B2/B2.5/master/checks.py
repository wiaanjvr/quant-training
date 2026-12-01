import csv

import numpy as np

from qcheck import check, expect, short

P = np.array([120.0, 45.5, 310.0, 18.25, 72.0])
Q = np.array([1_000.0, 4_000.0, 250.0, 12_000.0, 1_500.0])
C = np.array([0, 1, 1, 2, 0])
FX = np.array([1.0, 21.5, 17.5])
BETA = np.array([0.9, 1.2, 0.7, 1.4, 0.5])
GAMMA = np.array([0.0, -0.6, -0.6])


def ref_value(p, s, q, c):
    return sum(q[i] * p[i] * s[c[i]] for i in range(len(p)))


def ref_gradient(p, s, q, c):
    by_price = np.array([q[i] * s[c[i]] for i in range(len(p))])
    by_rate = np.array([sum(q[i] * p[i] for i in range(len(p)) if c[i] == k) for k in range(len(s))])
    return by_price, by_rate


def ref_hessian(p, s, q, c):
    n, k = len(p), len(s)
    H = np.zeros((n + k, n + k))
    for i in range(n):
        H[i, n + c[i]] = H[n + c[i], i] = q[i]
    return H


def args():
    return P.copy(), FX.copy(), Q.copy(), C.copy()


def expect_vector(actual, expected, what, kind="closed_form"):
    actual = np.asarray(actual, dtype=float) if isinstance(actual, (list, tuple)) else actual
    expect.true(isinstance(actual, np.ndarray) and actual.shape == expected.shape,
                f"`{what}` should be an array of shape {expected.shape}, but it is {short(actual)}.")
    for index in np.ndindex(expected.shape):
        expect.close(float(actual[index]), float(expected[index]), kind=kind, what=f"{what}{list(index)}")


def gradient_of(s, *arguments, label="value_gradient(prices, fx, quantities, currency_index)"):
    got = s.call("value_gradient", *arguments)
    try:
        by_price, by_rate = got
    except (TypeError, ValueError):
        expect.true(False, f"`{label}` should return a tuple of two arrays, but it returned {short(got)}.")
    return by_price, by_rate


@check(
    "client_value: every holding at its price and its currency's rate",
    concept="calc.partial_derivatives",
    feedback="Each holding is worth its quantity times its local price times the rate of its own currency, found by "
    "`fx[currency_index]`; the value is the sum.",
)
def value(s):
    expect.close(s.call("client_value", *args()), ref_value(P, FX, Q, C), kind="closed_form", what="client_value(prices, fx, quantities, currency_index)")


@check(
    "value_gradient: partial derivatives in every price and every rate",
    concept="calc.gradient",
    feedback="Holding everything else fixed, the partial in p_i is q_i times its currency's rate, and the partial in "
    "s_c is the sum of q_i p_i over the holdings in currency c: the local value held in that currency.",
)
def gradient(s):
    by_price, by_rate = gradient_of(s, *args())
    want_price, want_rate = ref_gradient(P, FX, Q, C)
    expect_vector(by_price, want_price, "value_gradient(...)[0]")
    expect_vector(by_rate, want_rate, "value_gradient(...)[1]")


@check(
    "value_hessian: zero except where a price meets its own rate",
    concept="calc.hessian",
    feedback="V is linear in each input alone, so every second derivative in a single input is zero. The cross "
    "partial of p_i and s_c is q_i when holding i is in currency c, and zero otherwise; the Hessian is symmetric, "
    "prices first and rates after them.",
)
def hessian(s):
    expect_vector(s.call("value_hessian", *args()), ref_hessian(P, FX, Q, C), "value_hessian(prices, fx, quantities, currency_index)")


@check(
    "scenario_change: the second-order estimate matches a full repricing",
    concept="calc.taylor",
    feedback="Turn the proportional moves into changes (prices times price_moves, rates times fx_moves), then add "
    "the gradient dotted with the change and half the change times the Hessian times the change. For this "
    "function the result equals the revalued portfolio minus today's value.",
)
def scenario(s):
    moves, fx_moves = np.array([-0.05, 0.02, -0.08, 0.01, 0.0]), np.array([0.0, 0.03, -0.02])
    exact = ref_value(P * (1 + moves), FX * (1 + fx_moves), Q, C) - ref_value(P, FX, Q, C)
    expect.close(s.call("scenario_change", *args(), moves, fx_moves), exact, kind="closed_form",
                 what="scenario_change(..., price_moves, fx_moves)")


@check(
    "market_slope: the multivariable chain rule",
    concept="calc.multivariable_chain",
    feedback="As the market factor theta moves, each price changes at its price times its beta and each exchange rate "
    "at its rate times its gamma. dV/dtheta is the sum of every partial derivative times its input's rate of change: "
    "the prices' channel plus the exchange rates' channel.",
)
def slope(s):
    by_price, by_rate = ref_gradient(P, FX, Q, C)
    want = float((by_price * P * BETA).sum() + (by_rate * FX * GAMMA).sum())
    got = s.call("market_slope", *args(), BETA.copy(), GAMMA.copy())
    expect.close(got, want, kind="closed_form", what="market_slope(..., betas, fx_betas)")
    along = lambda theta: ref_value(P * (1 + BETA * theta), FX * (1 + GAMMA * theta), Q, C)
    expect.close(got, (along(1e-6) - along(-1e-6)) / 2e-6, kind="numerical", what="market_slope(...) against a central difference in theta")


@check(
    "The Nkosi Family Trust's two figures",
    concept="calc.multivariable_chain",
    feedback="Use the trust's three accounts (client C023), the closes of 30 October 2026, and fx ordered ZAR, GBP, "
    "USD in rand per unit: 1 for the rand, GBP's dollar rate over ZAR's, and one over ZAR's. The scenario moves "
    "every price by -0.15 and the pound and dollar rates by +0.10; the slope uses each share's beta and gamma = "
    "0, -0.6, -0.6.",
)
def nkosi(s):
    def rows(name):
        with open(name, encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))
    accounts = {r["account_id"] for r in rows("accounts.csv") if r["client_id"] == "C023"}
    security = {r["ticker"]: r for r in rows("securities.csv")}
    closes = {r["ticker"]: float(r["close"]) for r in rows("prices.csv") if r["date"] == "2026-10-30"}
    usd = {r["currency"]: float(r["usd_per_unit"]) for r in rows("fx_rates.csv") if r["date"] == "2026-10-30"}
    fx = np.array([1.0, usd["GBP"] / usd["ZAR"], 1 / usd["ZAR"]])
    held = [r for r in rows("holdings.csv") if r["account_id"] in accounts]
    p = np.array([closes[r["ticker"]] for r in held])
    q = np.array([float(r["quantity"]) for r in held])
    c = np.array([["ZAR", "GBP", "USD"].index(security[r["ticker"]]["currency"]) for r in held])
    beta = np.array([float(security[r["ticker"]]["beta"]) for r in held])
    weaker = ref_value(p * 0.85, fx * np.array([1.0, 1.1, 1.1]), q, c) - ref_value(p, fx, q, c)
    by_price, by_rate = ref_gradient(p, fx, q, c)
    slope_ = float((by_price * p * beta).sum() + (by_rate * fx * np.array([0.0, -0.6, -0.6])).sum())
    expect.close(s.var("RAND_WEAKER"), weaker, kind="money", what="RAND_WEAKER")
    expect.close(s.var("MARKET_SLOPE"), slope_, kind="closed_form", what="MARKET_SLOPE")


@check(
    "Nothing you are given is modified",
    category="quality",
    concept="ds.numpy_arrays",
    feedback="Build new arrays for the changes and the Hessian. Writing into `prices`, `fx` or the moves changes the "
    "caller's data.",
)
def untouched(s):
    s.expect_no_mutation("scenario_change", *args(), np.full(5, -0.1), np.array([0.0, 0.05, 0.05]))
    s.expect_no_mutation("market_slope", *args(), BETA.copy(), GAMMA.copy())


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="calc.gradient",
    feedback="A hidden case has a currency with no holdings, so its exchange rate has no effect: its partial "
    "derivative, and its whole row and column of the Hessian, are zero. The arrays still have one entry per "
    "currency in `fx`.",
)
def empty_currency(s):
    c = np.array([0, 0, 2, 2, 0])
    s4 = np.array([1.0, 21.5, 17.5, 19.9])
    by_price, by_rate = gradient_of(s, P.copy(), s4.copy(), Q.copy(), c.copy())
    want_price, want_rate = ref_gradient(P, s4, Q, c)
    expect_vector(by_rate, want_rate, "value_gradient(...)[1]")
    expect_vector(s.call("value_hessian", P.copy(), s4.copy(), Q.copy(), c.copy()), ref_hessian(P, s4, Q, c), "value_hessian(...)")


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="calc.hessian",
    feedback="A hidden case moves prices by -30% and rates by +25%. The second-order estimate is still exact, because "
    "V has no third derivatives; an estimate that stops at the gradient misses the cross term, the quantity times "
    "the price change times the rate change.",
)
def large_moves(s):
    moves, fx_moves = np.full(5, -0.30), np.array([0.0, 0.25, 0.25])
    exact = ref_value(P * 0.7, FX * (1 + fx_moves), Q, C) - ref_value(P, FX, Q, C)
    expect.close(s.call("scenario_change", *args(), moves, fx_moves), exact, kind="closed_form", what="scenario_change(... large moves ...)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="calc.multivariable_chain",
    feedback="A hidden case switches off one channel at a time: with every beta at zero only the exchange rates move "
    "with the market, and with every gamma at zero only the prices do. Each channel must enter through its own "
    "partial derivatives times its own rates of change.",
)
def one_channel(s):
    by_price, by_rate = ref_gradient(P, FX, Q, C)
    expect.close(s.call("market_slope", *args(), np.zeros(5), GAMMA.copy()), float((by_rate * FX * GAMMA).sum()),
                 kind="closed_form", what="market_slope(..., zero betas, fx_betas)")
    expect.close(s.call("market_slope", *args(), BETA.copy(), np.zeros(3)), float((by_price * P * BETA).sum()),
                 kind="closed_form", what="market_slope(..., betas, zero fx_betas)")

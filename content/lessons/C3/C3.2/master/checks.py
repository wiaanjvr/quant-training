from qcheck import CheckFailed, check, expect

RF_ZAR = (1 + 0.09186 / 2) ** 2 - 1
RF_USD = (1 + 0.04054 / 2) ** 2 - 1
SPOT = 0.057047
R_ZAR = RF_ZAR + 0.56 * 0.05
YARROW = [7.80, 8.30, 8.85, 9.40, 154.95]
KEYS = ["dollar_at_local_rate", "dollar_route", "local_route"]


def reference(flows, spot, rate, rf_local, rf_usd):
    """Independent route: year by year with explicit forward and discount factors."""
    r_usd = (1 + rate) * (1 + rf_usd) / (1 + rf_local) - 1
    local = dollar = same = 0.0
    forward = spot
    for k, amount in enumerate(flows, start=1):
        forward *= (1 + rf_usd) / (1 + rf_local)
        local += amount / (1 + rate) ** k
        dollar += amount * forward / (1 + r_usd) ** k
        same += amount * forward / (1 + rate) ** k
    return {"local_route": local * spot, "dollar_route": dollar, "dollar_at_local_rate": same}


def values(s, *args, what):
    out = s.call("dollar_values", *args)
    if not isinstance(out, dict):
        raise CheckFailed(f"`{what}` should return a dict, but it returned {type(out).__name__}.")
    if sorted(out) != KEYS:
        raise CheckFailed(f"`{what}` should have exactly the keys 'local_route', 'dollar_route' and "
                          f"'dollar_at_local_rate'; it has {sorted(out)}.")
    return out


def compare(s, args, what, keys=tuple(KEYS)):
    out = values(s, *args, what=what)
    ref = reference(*args)
    for key in keys:
        expect.close(out[key], ref[key], rel=1e-9, what=f'{what}["{key}"]')
    return out


@check(
    "convert_rate: Yarrow's rand cost of equity in dollars",
    concept="val.cost_of_equity",
    feedback="Keep the risk and swap the currency: multiply one plus the rate by one plus the target risk-free "
    "rate, divide by one plus the source risk-free rate, and subtract one.",
)
def yarrow_rate(s):
    expected = (1 + R_ZAR) * (1 + RF_USD) / (1 + RF_ZAR) - 1
    got = s.call("convert_rate", R_ZAR, RF_ZAR, RF_USD)
    expect.close(got, expected, kind="closed_form", what="convert_rate(r_e, rf_zar, rf_usd)")


@check(
    "convert_rate there and back returns the original rate",
    category="numerical",
    concept="val.currency_consistency",
    feedback="Converting from rand to dollars and back again must leave the rate unchanged: the conversion in one "
    "direction must be the exact inverse of the conversion in the other.",
)
def round_trip(s):
    there = s.call("convert_rate", 0.15, 0.094, 0.0365)
    back = s.call("convert_rate", there, 0.0365, 0.094)
    expect.close(back, 0.15, rel=1e-12, what="convert_rate(convert_rate(0.15, 0.094, 0.0365), 0.0365, 0.094)")


@check(
    "Yarrow: the local route converts a rand value at spot",
    concept="val.present_value",
    feedback="The local route is an ordinary present value in rand at the rand rate, multiplied by the spot rate "
    "once at the end.",
)
def yarrow_local(s):
    compare(s, (YARROW, SPOT, R_ZAR, RF_ZAR, RF_USD), "dollar_values(yarrow, spot, r_e, rf_zar, rf_usd)", keys=("local_route",))


@check(
    "Yarrow: the dollar route uses forwards and the dollar rate",
    concept="val.currency_consistency",
    feedback="Convert year k at spot times ((1 + rf_usd) / (1 + rf_local)) to the power k, and discount the dollar "
    "amounts at the converted rate, not at the local rate.",
)
def yarrow_dollar(s):
    compare(s, (YARROW, SPOT, R_ZAR, RF_ZAR, RF_USD), "dollar_values(yarrow, spot, r_e, rf_zar, rf_usd)",
            keys=("dollar_route", "dollar_at_local_rate"))


@check(
    "The two consistent routes agree",
    category="numerical",
    concept="val.currency_consistency",
    feedback="Valuing in rand and converting, or converting at forwards and discounting at the dollar rate, are two "
    "routes to one value. If they differ, one of them counts the interest-rate gap between the currencies in the wrong place.",
)
def routes_agree(s):
    for args in [(YARROW, SPOT, R_ZAR, RF_ZAR, RF_USD), ([100.0] * 12, 1.230671, 0.08, 0.0365, RF_USD)]:
        out = values(s, *args, what="dollar_values(...)")
        expect.close(out["dollar_route"], out["local_route"], rel=1e-9,
                     what='dollar_values(...)["dollar_route"] against ["local_route"]')


@check(
    "With equal risk-free rates, all three routes are the same",
    category="edge",
    concept="val.currency_consistency",
    feedback="When the two risk-free rates are equal, every forward equals the spot rate and the converted "
    "discount rate equals the local one, so nothing distinguishes the routes.",
)
def equal_rates(s):
    out = values(s, [50.0, 60.0, 70.0], 1.067683, 0.07, 0.04, 0.04, what="dollar_values([50.0, 60.0, 70.0], 1.067683, 0.07, 0.04, 0.04)")
    for key in KEYS:
        expect.close(out[key], reference([50.0, 60.0, 70.0], 1.067683, 0.07, 0.04, 0.04)[key], rel=1e-9,
                     what=f'dollar_values(...)["{key}"]')


@check("The cash flows are left unchanged", category="quality", concept="val.present_value")
def no_mutation(s):
    s.expect_no_mutation("dollar_values", list(YARROW), SPOT, R_ZAR, RF_ZAR, RF_USD)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="val.currency_consistency",
    feedback="A hidden case uses a currency whose risk-free rate is below the dollar's, so its forwards rise above "
    "spot and the converted discount rate is higher than the local one. The same formulas cover it with no special "
    "case.",
)
def stronger_currency(s):
    args = ([20.0, 21.0, 22.0, 23.0, 400.0], 1.067683, 0.075, 0.03176, RF_USD)
    compare(s, args, "dollar_values on a hidden case")
    got = s.call("convert_rate", 0.075, 0.03176, RF_USD)
    expect.close(got, (1.075) * (1 + RF_USD) / 1.03176 - 1, kind="closed_form", what="convert_rate on a hidden case")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="val.present_value",
    feedback="A hidden case passes a long stream as a NumPy array, and another a single year. Build the years "
    "from the length of the stream, whatever its type.",
)
def odd_streams(s):
    import numpy as np

    compare(s, (np.linspace(10.0, 40.0, 30), SPOT, R_ZAR, RF_ZAR, RF_USD), "dollar_values on a hidden case")
    compare(s, ([1000.0], SPOT, R_ZAR, RF_ZAR, RF_USD), "dollar_values on a hidden case")

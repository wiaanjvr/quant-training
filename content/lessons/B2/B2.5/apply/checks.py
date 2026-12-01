import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short

FUNDS = ["MWEI", "HAEF", "SGBE", "KGLD"]
W = np.array([0.40, 0.15, 0.35, 0.10])
_PRICES = pd.read_csv("fund_prices.csv")


def reference_returns(funds=FUNDS):
    rows = {}
    for fund in funds:
        series = _PRICES[_PRICES["fund_id"] == fund].sort_values("date")
        navs = series["nav"].to_numpy()
        rows[fund] = pd.Series(navs[1:] / navs[:-1] - 1, index=series["date"].to_numpy()[1:])
    return pd.DataFrame(rows)


R = reference_returns()
X = R.to_numpy()


def ref_sigma(w, X=X):
    p = X @ w
    return float(np.sqrt(252 * ((p - p.mean()) ** 2).sum() / (len(p) - 1)))


def ref_gradient(w, X=X):
    p = X @ w
    cov = ((X - X.mean(axis=0)) * (p - p.mean())[:, None]).sum(axis=0) / (len(p) - 1)
    return 252 * cov / ref_sigma(w, X)


def correct(weights, returns):
    return ref_gradient(np.asarray(weights, dtype=float), np.asarray(returns, dtype=float))


def variance_gradient(weights, returns):
    X_ = np.asarray(returns, dtype=float)
    p = X_ @ np.asarray(weights, dtype=float)
    return 2 * 252 * ((X_ - X_.mean(axis=0)) * (p - p.mean())[:, None]).sum(axis=0) / (len(p) - 1)


def own_volatility(weights, returns):
    return np.sqrt(252) * np.asarray(returns, dtype=float).std(axis=0, ddof=1)


def expect_vector(actual, expected, what, **tolerance):
    expect.true(isinstance(actual, np.ndarray) and actual.shape == expected.shape,
                f"`{what}` should be an array of shape {expected.shape}, but it is {short(actual)}.")
    for i in range(len(expected)):
        expect.close(float(actual[i]), float(expected[i]), what=f"{what}[{i}]", **tolerance)


@check(
    "fund_returns: 782 days of simple returns, funds in order",
    concept="fin.portfolio_weights",
    feedback="Pivot the net asset values to dates by funds, take the columns in the order of `funds`, and compute "
    "each day's close over the previous close, minus one. The first date has no return.",
)
def returns_table(s):
    got = s.call("fund_returns", _PRICES.copy(), FUNDS)
    expect.true(isinstance(got, pd.DataFrame) and list(got.columns) == FUNDS and len(got) == 782,
                f"`fund_returns(fund_prices, FUNDS)` should be a DataFrame of 782 rows with columns {FUNDS}, but it is {short(got)}.")
    expect.true(np.allclose(got.to_numpy(dtype=float), X, rtol=1e-12, atol=1e-15), "The returns differ from the NAVs' simple daily returns.")


@check(
    "portfolio_volatility: the flagship at about 8.58%",
    concept="fin.portfolio_weights",
    feedback="Weight each day's fund returns, add them up to get the portfolio's return that day, and annualise "
    "the sample standard deviation (ddof=1) of those daily returns with the square root of 252.",
)
def volatility(s):
    expect.close(s.call("portfolio_volatility", W, R.copy()), ref_sigma(W), kind="closed_form", what="portfolio_volatility(WEIGHTS, returns)")
    s.expect_no_mutation("portfolio_volatility", W, R.copy())


@check(
    "volatility_gradient: exact, and Euler's identity holds",
    concept="calc.gradient",
    feedback="Each partial derivative is 252 times the sample covariance of that fund's returns with the portfolio's, "
    "divided by the volatility. Multiplying by the weights and adding up must give back the volatility itself: "
    "volatility scales in proportion to the weights.",
)
def gradient(s):
    got = s.call("volatility_gradient", W, R.copy())
    expect_vector(got, ref_gradient(W), "volatility_gradient(WEIGHTS, returns)", kind="closed_form")
    expect.close(float((W * got).sum()), ref_sigma(W), kind="closed_form", what="(WEIGHTS * volatility_gradient(WEIGHTS, returns)).sum()")
    s.expect_no_mutation("volatility_gradient", W, R.copy())


@check(
    "The gradient agrees with a central difference of the volatility",
    category="numerical",
    concept="calc.chain_rule",
    feedback="Moving one weight by h changes every day's portfolio return by h times that fund's return. A central "
    "difference of your portfolio_volatility with h = 1e-6 should match each partial to about one part in a "
    "million. If it matches twice your gradient, or something else entirely, the chain rule has lost a factor.",
)
def against_numeric(s):
    vol = s.fn("portfolio_volatility")
    got = s.call("volatility_gradient", W, R.copy())
    numeric = np.array([(vol(W + h, R.copy()) - vol(W - h, R.copy())) / 2e-6 for h in np.eye(4) * 1e-6])
    expect_vector(got, numeric, "volatility_gradient(WEIGHTS, returns) against a central difference", kind="numerical")


@check(
    "directional_change: the gradient along a direction",
    concept="calc.multivariable_chain",
    feedback="As the weights move along w + t d, the rate of change of the volatility is the gradient dotted with d: "
    "the sum of each partial times that weight's change.",
)
def directional(s):
    for d in (np.array([0.01, 0.0, -0.01, 0.0]), np.array([1.0, -0.25, -0.35 / 0.6, -0.1 / 0.6])):
        expect.close(s.call("directional_change", W, R.copy(), d), float(ref_gradient(W) @ d), kind="closed_form",
                     what=f"directional_change(WEIGHTS, returns, {np.round(d, 4).tolist()})")


@check(
    "riskiest_increase: from cash and pro rata",
    concept="calc.gradient",
    feedback="From cash, only fund i's weight rises, so the rate is its own partial derivative. Pro rata, the "
    "direction is 1 for fund i and -w_j / (1 - w_i) for the others, so the weights still add up to one. The two "
    "questions have different answers here.",
)
def riskiest(s):
    expected = {}
    for funding in ("cash", "pro_rata"):
        rates = []
        for i in range(4):
            d = np.zeros(4) if funding == "cash" else -W / (1 - W[i])
            d[i] = 1.0
            rates.append(float(ref_gradient(W) @ d))
        expected[funding] = FUNDS[int(np.argmax(rates))]
        expect.equal(s.call("riskiest_increase", W, R.copy(), funding), expected[funding], what=f"riskiest_increase(WEIGHTS, returns, '{funding}')")


@check(
    "Your tests pass on a correct gradient",
    concept="se.unit_tests",
    feedback="Each `test_` function should call `volatility_gradient` and assert something that must be true of a "
    "correct one: Euler's identity, agreement with a central difference, or a value you have worked out. A test "
    "that fails on correct code asserts something untrue.",
)
def tests_sound(s):
    results = s.run_tests({"volatility_gradient": correct})
    expect.true(len(results) >= 2, f"I found {len(results)} test function(s); the brief asks for at least two.")
    failed = [(name, message) for name, ok, message in results if not ok]
    if failed:
        raise CheckFailed(f"`{failed[0][0]}` fails on a correct gradient ({failed[0][1][:300]}).")


@check(
    "Your tests catch a gradient of the variance",
    concept="se.unit_tests",
    feedback="The variance's gradient is the volatility's times 2 sigma, so it has the right signs and the right "
    "ranking. A test catches it only by checking a magnitude: Euler's identity, or a central difference of the "
    "volatility.",
)
def tests_catch_variance(s):
    sound = {name for name, ok, _ in s.run_tests({"volatility_gradient": correct}) if ok}
    caught = [name for name, ok, _ in s.run_tests({"volatility_gradient": variance_gradient}) if name in sound and not ok]
    expect.true(bool(sound), "None of your tests passes on a correct gradient, so none can tell it from a broken one.")
    expect.true(bool(caught), "Your tests all pass on a gradient of the variance. No test notices.")


@check(
    "Your tests catch each fund's own volatility posing as the gradient",
    concept="se.unit_tests",
    feedback="Each fund's own volatility is what a partial derivative would be if every fund moved in step with the "
    "portfolio. A test against Euler's identity or a central difference sees the difference at once.",
)
def tests_catch_own(s):
    sound = {name for name, ok, _ in s.run_tests({"volatility_gradient": correct}) if ok}
    caught = [name for name, ok, _ in s.run_tests({"volatility_gradient": own_volatility}) if name in sound and not ok]
    expect.true(bool(sound), "None of your tests passes on a correct gradient, so none can tell it from a broken one.")
    expect.true(bool(caught), "Your tests all pass on a 'gradient' made of the funds' own volatilities. No test notices.")

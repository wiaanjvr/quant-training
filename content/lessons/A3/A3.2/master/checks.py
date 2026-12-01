import csv
import math

import numpy as np

from qcheck import CheckFailed, check, expect, short

MODEL = ["ALD", "BSA", "EMW", "IRA", "JNF", "LKD"]
WEIGHTS = [0.25, 0.10, 0.15, 0.20, 0.15, 0.15]
START = 1_000_000.0
_CACHE = {}



def describe(value):
    """An argument as a learner would recognise it: small arrays in full, large ones by their shape."""
    if isinstance(value, np.ndarray):
        return f"np.array({value.tolist()})" if value.size <= 6 else f"<array of shape {value.shape}>"
    return short(value)


def call(s, name, *args):
    """s.call, with large arrays described by their shape when the player's function raises."""
    try:
        return s.call(name, *args)
    except CheckFailed as failure:
        text = str(failure)
        if " raised " not in text:
            raise
        label = f"{name}({', '.join(describe(arg) for arg in args)})"
        raise CheckFailed(f"`{label}` raised " + text.split(" raised ", 1)[1], raised=failure.raised) from None

def model_prices():
    """The closes of Naledi's six names, read cell by cell from prices.csv, independently of the player."""
    if "model" not in _CACHE:
        with open("prices.csv", encoding="utf-8", newline="") as handle:
            rows = [row for row in csv.DictReader(handle) if row["ticker"] in MODEL]
        cells = {(row["date"], row["ticker"]): float(row["close"]) for row in rows}
        dates = sorted({row["date"] for row in rows})
        _CACHE["model"] = np.array([[cells[(date, ticker)] for ticker in MODEL] for date in dates])
    return _CACHE["model"].copy()


def reference_model(closes, weights, start_value):
    """Both lines of the specification, one day and one name at a time."""
    days, names = closes.shape
    held = [j for j in range(names) if weights[j] > 0]
    held_value = [
        start_value * sum(weights[j] * float(closes[t, j]) / float(closes[0, j]) for j in held) for t in range(days)
    ]
    rebalanced = [start_value]
    for t in range(1, days):
        day = sum(weights[j] * (float(closes[t, j]) / float(closes[t - 1, j]) - 1) for j in held)
        rebalanced.append(rebalanced[-1] * (1 + day))
    return held_value, rebalanced


def lines(s, closes, weights, start_value, what):
    """Call model_portfolio on copies and check the shape of the dict it returns."""
    result = call(s, "model_portfolio", closes, weights, start_value)
    expect.true(
        isinstance(result, dict),
        f"`{what}` should return a dict with the keys \"buy_and_hold\" and \"rebalanced\", but it returned {short(result)}.",
    )
    for key in ["buy_and_hold", "rebalanced"]:
        expect.true(key in result, f'`{what}` should have the key "{key}"; its keys are {short(sorted(result))}.')
        value = result[key]
        expect.true(
            isinstance(value, np.ndarray),
            f'`{what}["{key}"]` should be a NumPy array, but it is {type(value).__name__}.',
        )
        expect.true(
            value.shape == (closes.shape[0],),
            f'`{what}["{key}"]` has shape {value.shape}; with {closes.shape[0]} days of closes it should be '
            f"({closes.shape[0]},), one value per close.",
        )
    return result


def expect_line(actual, expected, what, rel=1e-10):
    for t, (got, want) in enumerate(zip(actual.tolist(), expected)):
        if not (isinstance(got, float) and math.isclose(got, want, rel_tol=rel, abs_tol=1e-9)):
            raise CheckFailed(f"`{what}[{t}]` should be {want:,.4f}, but it is {got!r}.")


def expect_model(s, closes, weights, start_value, what):
    result = lines(s, closes, weights, start_value, what)
    held_value, rebalanced = reference_model(closes, weights, start_value)
    expect_line(result["buy_and_hold"], held_value, f'{what}["buy_and_hold"]')
    expect_line(result["rebalanced"], rebalanced, f'{what}["rebalanced"]')
    return result


def refused(s, closes, weights, what):
    expect.raises(ValueError, s.fn("model_portfolio"), closes, weights, 100.0, what=what)


@check(
    "Naledi's model, bought and held: each allocation grows with its own price",
    concept="ds.numpy_vectorisation",
    feedback="Bought and held, each name's money grows by its own price since the first close, "
    "`closes / closes[0]`, shape `(T, n)`. Weight those growth factors by the starting weights, which "
    "broadcasting lines up with the columns, add them across the names (`axis=1`) and scale by the start "
    "value. The weights are only the starting mix: they are never applied to a daily return.",
)
def held(s):
    closes = model_prices()
    result = lines(s, closes, list(WEIGHTS), START, "model_portfolio(closes, weights, 1_000_000.0)")
    expect_line(result["buy_and_hold"], reference_model(closes, WEIGHTS, START)[0], 'model_portfolio(...)["buy_and_hold"]')


@check(
    "Naledi's model, rebalanced daily: the weighted daily return, compounded",
    concept="py.accumulators",
    feedback="Rebalanced, each day starts at the target weights, so the day's return is "
    "`(returns * weights).sum(axis=1)` with `returns` the `(T - 1, n)` daily simple returns. The value path "
    "is the start value times the running product of `1 + r`, with the start value itself in front so that "
    "there is one value per close. A running sum of returns does not compound.",
)
def rebalanced(s):
    closes = model_prices()
    result = lines(s, closes, np.array(WEIGHTS), START, "model_portfolio(closes, weights, 1_000_000.0)")
    expect_line(result["rebalanced"], reference_model(closes, WEIGHTS, START)[1], 'model_portfolio(...)["rebalanced"]')


@check(
    "Three days, two names: the lines part company",
    concept="ds.numpy_broadcasting",
    feedback="Here both names swing back and forth. Held, the portfolio is worth 50% of each name's growth: "
    "0.5 x 1.21 + 0.5 x 0.81 = 1.01 of the start by the third day. Rebalanced, each day's return is the "
    "average of the two names' returns that day, +10% and -10%, so it is flat. If your two lines agree here, "
    "one of them is computing the other.",
)
def two_names(s):
    closes = np.array([[10.0, 20.0], [11.0, 18.0], [12.1, 16.2]])
    result = lines(s, closes, [0.5, 0.5], 100.0, "model_portfolio(closes, [0.5, 0.5], 100.0)")
    expect_line(result["buy_and_hold"], [100.0, 100.0, 101.0], 'model_portfolio(closes, [0.5, 0.5], 100.0)["buy_and_hold"]')
    expect_line(result["rebalanced"], [100.0, 100.0, 100.0], 'model_portfolio(closes, [0.5, 0.5], 100.0)["rebalanced"]')


@check(
    "Both lines begin at the start value, as arrays with one value per close",
    category="quality",
    concept="ds.numpy_arrays",
    feedback="Return a dict with exactly the two keys, each holding an array of shape `(T,)` whose first "
    "value is `start_value`. Daily returns have one row fewer than closes, so the rebalanced line needs the "
    "start value put in front of the compounded path, `np.concatenate(([start_value], path))`.",
)
def both_start(s):
    closes = model_prices()
    result = lines(s, closes, WEIGHTS, 250_000.0, "model_portfolio(closes, weights, 250_000.0)")
    for key in ["buy_and_hold", "rebalanced"]:
        expect.close(float(result[key][0]), 250_000.0, tol=1e-6, what=f'model_portfolio(...)["{key}"][0]')


@check(
    "Weights that break the rules raise ValueError",
    category="edge",
    concept="fin.portfolio_weights",
    feedback="Test the weights before using them: one per column, none negative, and a sum within 1e-9 of "
    "one, with `np.isclose(total, 1.0, rtol=0, atol=1e-9)`. Weights that sum to 0.9 would quietly invest "
    "only 90% of the money; a wrong count would pair weights with the wrong names.",
)
def bad_weights(s):
    closes = np.array([[10.0, 20.0, 30.0], [11.0, 19.0, 33.0]])
    refused(s, closes, [0.5, 0.3, 0.1], "model_portfolio(closes, [0.5, 0.3, 0.1], 100.0)")
    refused(s, closes, [0.7, 0.5, -0.2], "model_portfolio(closes, [0.7, 0.5, -0.2], 100.0)")
    refused(s, closes, [0.5, 0.5], "model_portfolio(closes, [0.5, 0.5], 100.0)")
    lines(s, closes, [0.1, 0.2, 0.7], 100.0, "model_portfolio(closes, [0.1, 0.2, 0.7], 100.0)")


@check(
    "closes and weights are exactly the same afterwards",
    category="quality",
    concept="ds.numpy_arrays",
    feedback="Nothing in either calculation needs to write into the arrays you were given. Assigning into "
    "a slice of `closes`, or normalising `weights` in place, changes the caller's data: select with a mask, "
    "which copies, or work on a `.copy()`.",
)
def inputs_untouched(s):
    closes = np.array([[10.0, 40.0, 20.0], [11.0, 41.0, 18.0], [12.1, 39.5, 16.2]])
    weights = np.array([0.5, 0.2, 0.3])
    saved_closes, saved_weights = closes.copy(), weights.copy()
    try:
        s.fn("model_portfolio")(closes, weights, 100.0)
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(f"`model_portfolio` raised {type(error).__name__}: {error}") from None
    expect.true(np.array_equal(closes, saved_closes, equal_nan=True), "`model_portfolio` changed the `closes` it was given.")
    expect.true(np.array_equal(weights, saved_weights), "`model_portfolio` changed the `weights` it was given.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.portfolio_weights",
    feedback="A hidden case includes a candidate name at a weight of zero whose closes are missing "
    "throughout, beside a nonsense price. A name that is not held must not affect either line, but "
    "`0 * nan` is `nan`, so multiplying it by its zero weight does not remove it: select the held columns "
    "first, with a mask on the weights, and compute only with those.",
)
def zero_weight_ignored(s):
    closes = model_prices()[:120]
    with_candidate = np.concatenate((closes[:, :3], np.full((120, 1), np.nan), closes[:, 3:]), axis=1)
    with_candidate[5, 3] = 0.0
    weights = WEIGHTS[:3] + [0.0] + WEIGHTS[3:]
    expect_model(s, with_candidate, weights, START, "model_portfolio(...)")
    expect_model(s, with_candidate, np.array(weights), START, "model_portfolio(...)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.numpy_arrays",
    feedback="A hidden case gives a held name a missing close on one day, and another a close of zero. The "
    "specification asks for a `ValueError`: NaN would otherwise flow silently into every later value of "
    "both lines, and a zero close makes a return infinite. Check the held columns, all of them, before "
    "computing anything.",
)
def held_gaps_refused(s):
    closes = model_prices()[:60]
    gap = closes.copy()
    gap[30, 4] = np.nan
    refused(s, gap, WEIGHTS, "model_portfolio(...)")
    zero = closes.copy()
    zero[59, 0] = 0.0
    refused(s, zero, WEIGHTS, "model_portfolio(...)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.numpy_broadcasting",
    feedback="Hidden cases use models of unusual shapes: a single holding, a model with only one day of "
    "prices, and a model with as many names as days. A single day gives two lines of one value each, "
    "`start_value`, with no returns to compound. And when days and names are equal in number, a sum along "
    "the wrong axis still produces an array of the right shape, with the wrong values in it: be sure which "
    "axis each sum runs along.",
)
def unusual_models(s):
    closes = model_prices()
    expect_model(s, closes[:, 4:5], [1.0], 500_000.0, "model_portfolio(...)")
    expect_model(s, closes[:1], WEIGHTS, START, "model_portfolio(...)")
    square = closes[100:106]
    expect_model(s, square, [0.05, 0.05, 0.10, 0.20, 0.25, 0.35], START, "model_portfolio(...)")

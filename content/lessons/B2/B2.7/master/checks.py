import csv

import numpy as np

from qcheck import check, expect, short

TICKERS = ["ABE", "ALD", "LDR", "OKG", "PNF", "TMH"]


def ref_sgd(x, y, lr, beta, batch, epochs, rng):
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    mx, sx, my, sy = x.mean(), np.sqrt(((x - x.mean()) ** 2).mean()), y.mean(), np.sqrt(((y - y.mean()) ** 2).mean())
    z, t = (x - mx) / sx, (y - my) / sy
    a = b = va = vb = 0.0
    for _ in range(epochs):
        order = rng.permutation(len(z))
        for start in range(0, len(z), batch):
            idx = order[start:start + batch]
            r = a + b * z[idx] - t[idx]
            va, vb = beta * va + 2 * r.mean(), beta * vb + 2 * (r * z[idx]).mean()
            a, b = a - lr * va, b - lr * vb
    slope = b * sy / sx
    return my + sy * a - slope * mx, slope


def synthetic(n, seed):
    rng = np.random.default_rng(seed)
    x = rng.normal(0.0004, 0.011, n)
    return x, 0.0002 + 1.3 * x + rng.normal(0, 0.012, n)


def returns():
    with open("prices.csv", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    dates = sorted({r["date"] for r in rows})
    close = {(r["date"], r["ticker"]): float(r["close"]) for r in rows}
    with open("index.csv", encoding="utf-8", newline="") as handle:
        level = {r["date"]: float(r["level"]) for r in csv.DictReader(handle)}
    market = np.array([level[d] / level[p] - 1 for p, d in zip(dates[:-1], dates[1:])])
    stocks = {t: np.array([close[(d, t)] / close[(p, t)] - 1 for p, d in zip(dates[:-1], dates[1:])]) for t in TICKERS}
    return market, stocks


def ls_slope(x, y):
    return float(((x - x.mean()) * (y - y.mean())).sum() / ((x - x.mean()) ** 2).sum())


def line_of(s, *args, what):
    got = s.call("sgd_line", *args)
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`{what}` should return (intercept, slope), but it returned {short(got)}.")
    return float(got[0]), float(got[1])


@check(
    "standardise: mean, population standard deviation, and z",
    concept="calc.learning_rate",
    feedback="z = (values - mean) / sd with sd over all the values (ddof=0, NumPy's default for `.std()`). Standardised "
    "values have mean 0 and standard deviation 1.",
)
def standard(s):
    x, _ = synthetic(40, 1)
    got = s.call("standardise", x.copy())
    expect.true(isinstance(got, tuple) and len(got) == 3, f"`standardise(x)` should return (z, mean, sd), but it returned {short(got)}.")
    z, mean, sd = got
    expect.close(mean, float(x.mean()), kind="closed_form", what="standardise(x)[1]")
    expect.close(sd, float(np.sqrt(((x - x.mean()) ** 2).mean())), kind="closed_form", what="standardise(x)[2]")
    expect.close(float(np.asarray(z)[7]), float((x[7] - x.mean()) / x.std()), kind="closed_form", what="standardise(x)[0][7]")


@check(
    "least_squares_line: the closed form",
    concept="calc.gradient",
    feedback="slope = sum((x - mean x)(y - mean y)) / sum((x - mean x)^2); intercept = mean y - slope mean x. np.polyfit "
    "gives the same pair, slope first.",
)
def closed(s):
    x, y = synthetic(60, 2)
    slope, intercept = np.polyfit(x, y, 1)
    got = s.call("least_squares_line", x.copy(), y.copy())
    expect.close(float(got[0]), intercept, rel=1e-9, tol=1e-12, what="least_squares_line(x, y)[0]")
    expect.close(float(got[1]), slope, rel=1e-9, what="least_squares_line(x, y)[1]")


@check(
    "sgd_line follows the recipe, draw for draw",
    concept="calc.momentum_sgd",
    feedback="Standardise both variables; each epoch draw one rng.permutation(n) and take its indices in consecutive "
    "batches; for each batch, v = momentum v + batch gradient, then params = params - learning_rate v; convert back at "
    "the end. Any other order of draws, or a gradient over all the data, gives a different line.",
)
def recipe(s):
    x, y = synthetic(48, 3)
    got = line_of(s, x.copy(), y.copy(), 0.05, 0.9, 8, 4, np.random.default_rng(20261201), what="sgd_line(x, y, 0.05, 0.9, 8, 4, rng)")
    want = ref_sgd(x, y, 0.05, 0.9, 8, 4, np.random.default_rng(20261201))
    expect.close(got[0], want[0], tol=1e-12, what="sgd_line(x, y, 0.05, 0.9, 8, 4, rng)[0]")
    expect.close(got[1], want[1], tol=1e-9, what="sgd_line(x, y, 0.05, 0.9, 8, 4, rng)[1]")


@check(
    "sgd_line reproduces from its rng and draws only from it",
    concept="ds.numpy_random",
    feedback="Every shuffle must come from the `rng` argument: the same seed must give the same line and another seed a "
    "different one. `np.random.permutation` uses hidden global state; `rng.permutation` does not.",
)
def reproducible(s):
    x, y = synthetic(48, 4)
    expect.true(not s.uses_global_random(within="sgd_line"), "`sgd_line` draws from NumPy's global random state instead of `rng`.")
    s.expect_reproducible("sgd_line", x, y, 0.05, 0.9, 8, 4)


@check(
    "With Ingrid's settings, near least squares but not on it",
    category="numerical",
    concept="calc.momentum_sgd",
    feedback="With learning rate 0.0005, momentum 0.9, batches of 32 and 60 epochs, the SGD slope should land within a "
    "few hundredths of the least-squares slope. Much further away means a step of the recipe differs; exactly on it "
    "means the routine is not using batches.",
)
def near(s):
    market, stocks = returns()
    got = line_of(s, market.copy(), stocks["LDR"].copy(), 0.0005, 0.9, 32, 60, np.random.default_rng(20261201),
                  what="sgd_line(market, LDR, 0.0005, 0.9, 32, 60, rng)")
    want = ls_slope(market, stocks["LDR"])
    expect.true(1e-6 < abs(got[1] - want) < 0.05, f"The SGD slope for LDR is {got[1]:.6f} and least squares gives {want:.6f}.")
    expect.close(got[1], ref_sgd(market, stocks["LDR"], 0.0005, 0.9, 32, 60, np.random.default_rng(20261201))[1], tol=1e-9,
                 what="sgd_line(market, LDR, 0.0005, 0.9, 32, 60, rng)[1]")


@check(
    "BETAS, LS_BETAS and LARGEST_GAP",
    concept="calc.gradient_descent",
    feedback="Simple daily returns of each close and of the index level from the second date on (782 days). For each "
    "ticker, a fresh np.random.default_rng(20261201) and Ingrid's settings for BETAS; the closed form for LS_BETAS; and "
    "the largest absolute difference across the six.",
)
def betas(s):
    market, stocks = returns()
    found, exact = s.var("BETAS"), s.var("LS_BETAS")
    for name, table in (("BETAS", found), ("LS_BETAS", exact)):
        expect.true(isinstance(table, dict) and sorted(table) == sorted(TICKERS), f"`{name}` should be a dict with the keys {TICKERS}, but it is {short(table)}.")
    gaps = []
    for t in TICKERS:
        want = ref_sgd(market, stocks[t], 0.0005, 0.9, 32, 60, np.random.default_rng(20261201))[1]
        expect.close(float(found[t]), want, tol=1e-9, what=f"BETAS['{t}']")
        expect.close(float(exact[t]), ls_slope(market, stocks[t]), kind="closed_form", what=f"LS_BETAS['{t}']")
        gaps.append(abs(want - ls_slope(market, stocks[t])))
    expect.close(float(s.var("LARGEST_GAP")), max(gaps), tol=1e-9, what="LARGEST_GAP")


@check(
    "sgd_line changes nothing it is given",
    category="quality",
    concept="se.reproducibility",
    feedback="Standardise into new arrays. Writing into x or y changes the caller's returns, and a second run on the same "
    "arrays would then fit different data.",
)
def untouched(s):
    x, y = synthetic(48, 5)
    x0, y0 = x.copy(), y.copy()
    s.fn("sgd_line")(x, y, 0.05, 0.9, 8, 2, np.random.default_rng(1))
    expect.true(np.array_equal(x, x0) and np.array_equal(y, y0), "`sgd_line` changed the `x` or `y` array it was given.")


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="calc.learning_rate",
    feedback="A hidden case quotes the same returns in per cent instead of decimals. Standardising makes the descent "
    "itself identical, so the slope changes by exactly the factor of the rescaling and the intercept by nothing at all.",
)
def rescaled(s):
    x, y = synthetic(64, 6)
    plain = line_of(s, x.copy(), y.copy(), 0.01, 0.9, 16, 5, np.random.default_rng(7), what="sgd_line(x, y, ...)")
    scaled = line_of(s, 100 * x, y.copy(), 0.01, 0.9, 16, 5, np.random.default_rng(7), what="sgd_line(100 x, y, ...)")
    expect.close(scaled[1] * 100, plain[1], rel=1e-9, what="100 x the slope fitted on per-cent inputs")
    expect.close(scaled[0], plain[0], tol=1e-12, what="the intercept fitted on per-cent inputs")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="calc.momentum_sgd",
    feedback="A hidden case has a number of observations that the batch size does not divide, and no momentum. The last "
    "batch of each epoch holds the few indices left over; skipping them, or padding the batch, changes every later step.",
)
def ragged(s):
    x, y = synthetic(53, 8)
    got = line_of(s, x.copy(), y.copy(), 0.1, 0.0, 10, 6, np.random.default_rng(11), what="sgd_line(... 53 points, batches of 10 ...)")
    want = ref_sgd(x, y, 0.1, 0.0, 10, 6, np.random.default_rng(11))
    expect.close(got[1], want[1], tol=1e-9, what="the slope with a ragged last batch")
    expect.close(got[0], want[0], tol=1e-12, what="the intercept with a ragged last batch")

import csv
import math
import time

import numpy as np
import pandas as pd
from qcheck import CheckFailed, chart_title, check, expect, short

LOWER_IS_BETTER = ["pe", "pb", "ev_ebitda", "debt_to_equity"]
HIGHER_IS_BETTER = ["fcf_yield", "dividend_yield", "roe"]
METRICS = LOWER_IS_BETTER + HIGHER_IS_BETTER
MAXIMA = {"max_pe": "pe", "max_pb": "pb", "max_ev_ebitda": "ev_ebitda", "max_debt_to_equity": "debt_to_equity"}
MINIMA = {"min_fcf_yield": "fcf_yield", "min_dividend_yield": "dividend_yield", "min_roe": "roe"}
COLUMNS = [
    "name", "sector", "currency", "price_date", "close", "market_cap_m",
    "pe", "pb", "ev_ebitda", "fcf_yield", "dividend_yield", "roe", "debt_to_equity",
]
SECTORS = [
    "Consumer Discretionary", "Consumer Staples", "Energy", "Financials", "Healthcare",
    "Industrials", "Materials", "Real Estate", "Technology", "Utilities",
]
NAN = float("nan")


# ---- an independent reference: v0-style records and loops -------------------------------------------


def missing(value):
    return value is None or (isinstance(value, float) and math.isnan(value))


def to_records(universe):
    frame = universe.reset_index()
    records = []
    for row in frame.to_dict("records"):
        record = {"ticker": row["ticker"], "sector": row["sector"]}
        for metric in METRICS:
            record[metric] = None if missing(float(row[metric])) else float(row[metric])
        records.append(record)
    return records


def quantile(values, q):
    ordered = sorted(values)
    position = q * (len(ordered) - 1)
    low = math.floor(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def zscores(records, metric, limits):
    defined = [r[metric] for r in records if r[metric] is not None]
    if not defined:
        return {r["ticker"]: None for r in records}
    low, high = quantile(defined, limits[0]), quantile(defined, limits[1])
    groups = {}
    for r in records:
        if r[metric] is not None:
            groups.setdefault(r["sector"], []).append(min(max(r[metric], low), high))
    stats = {}
    for sector, values in groups.items():
        if len(values) < 2 or min(values) == max(values):
            stats[sector] = None
        else:
            mean = sum(values) / len(values)
            stats[sector] = (mean, math.sqrt(sum((v - mean) ** 2 for v in values) / (len(values) - 1)))
    out = {}
    for r in records:
        if r[metric] is None or stats[r["sector"]] is None:
            out[r["ticker"]] = None
        else:
            mean, spread = stats[r["sector"]]
            out[r["ticker"]] = (min(max(r[metric], low), high) - mean) / spread
    return out


def screen_loops(records, rank_by, *, sectors=None, top=None, limits=(0.05, 0.95), **criteria):
    z = {metric: zscores(records, metric, limits) for metric in rank_by}
    scored, unscored = [], []
    for r in records:
        if any(criteria.get(arg) is not None and (r[m] is None or r[m] > criteria[arg]) for arg, m in MAXIMA.items()):
            continue
        if any(criteria.get(arg) is not None and (r[m] is None or r[m] < criteria[arg]) for arg, m in MINIMA.items()):
            continue
        if sectors is not None and r["sector"] not in sectors:
            continue
        parts = [z[m][r["ticker"]] for m in rank_by]
        if any(p is None for p in parts):
            unscored.append((r["ticker"], None))
        else:
            signed = [(-p if m in LOWER_IS_BETTER else p) for m, p in zip(rank_by, parts)]
            scored.append((r["ticker"], sum(signed) / len(signed)))
    ranked = sorted(sorted(scored), key=lambda pair: pair[1], reverse=True) + sorted(unscored)
    return ranked if top is None else ranked[:top]


def ratio(top, bottom):
    if missing(top) or missing(bottom) or bottom <= 0:
        return NAN
    return top / bottom


_REAL = {}


def real_universe():
    """The FY2025 universe, built once from the three files with the csv module; a fresh copy each call."""
    if "table" not in _REAL:
        with open("securities.csv", encoding="utf-8", newline="") as handle:
            securities = list(csv.DictReader(handle))
        statements = {}
        with open("fundamentals.csv", encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                if row["fiscal_year"] == "2025":
                    statements[row["ticker"]] = {k: float(v) for k, v in row.items() if k not in ("ticker", "fiscal_year")}
        latest = {}
        with open("prices.csv", encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                if row["ticker"] not in latest or row["date"] > latest[row["ticker"]][0]:
                    latest[row["ticker"]] = (row["date"], float(row["close"]))
        rows = []
        for security in sorted(securities, key=lambda item: item["ticker"]):
            f = statements[security["ticker"]]
            date, close = latest[security["ticker"]]
            cap = close * f["shares_m"]
            rows.append(
                {
                    "ticker": security["ticker"], "name": security["name"], "sector": security["sector"],
                    "currency": security["currency"], "price_date": pd.Timestamp(date), "close": close,
                    "market_cap_m": cap,
                    "pe": ratio(cap, f["net_income_m"]),
                    "pb": ratio(cap, f["total_equity_m"]),
                    "ev_ebitda": NAN if security["sector"] == "Financials" else ratio(cap + f["total_debt_m"], f["ebitda_m"]),
                    "fcf_yield": ratio(f["free_cash_flow_m"], cap),
                    "dividend_yield": ratio(f["dividend_per_share"], close),
                    "roe": ratio(f["net_income_m"], f["total_equity_m"]),
                    "debt_to_equity": ratio(f["total_debt_m"], f["total_equity_m"]),
                }
            )
        _REAL["table"] = pd.DataFrame(rows).set_index("ticker")
    return _REAL["table"].copy()


def synthetic(n, seed):
    """A large invented universe in the same shape. Multiples are rounded, so many companies tie."""
    rng = np.random.default_rng(seed)
    sectors = rng.choice(SECTORS, n)
    columns = {
        "name": [f"Company {i}" for i in range(n)],
        "sector": sectors,
        "currency": "USD",
        "price_date": pd.Timestamp("2026-10-30"),
        "close": np.round(np.exp(rng.normal(3.5, 0.8, n)), 2),
        "market_cap_m": np.round(np.exp(rng.normal(8.0, 1.2, n)), 1),
        "pe": np.round(np.exp(rng.normal(2.8, 0.5, n)), 1),
        "pb": np.round(np.exp(rng.normal(0.6, 0.6, n)), 2),
        "ev_ebitda": np.round(np.exp(rng.normal(2.3, 0.4, n)), 1),
        "fcf_yield": np.round(rng.normal(0.05, 0.04, n), 3),
        "dividend_yield": np.round(np.abs(rng.normal(0.03, 0.02, n)), 3),
        "roe": np.round(rng.normal(0.12, 0.08, n), 3),
        "debt_to_equity": np.round(np.abs(rng.normal(0.8, 0.5, n)), 2),
    }
    columns["pe"][rng.random(n) < 0.08] = NAN
    columns["ev_ebitda"][rng.random(n) < 0.05] = NAN
    columns["ev_ebitda"][sectors == "Financials"] = NAN
    columns["roe"][rng.random(n) < 0.03] = NAN
    columns["pe"][rng.permutation(n)[:25]] = np.round(rng.uniform(300, 4000, 25), 1)  # vanishing earnings
    tickers = pd.Index([f"S{i:05d}" for i in rng.permutation(n)], name="ticker")
    frame = pd.DataFrame(columns, index=tickers)
    return frame[COLUMNS]


def small_universe(rows):
    """rows: (ticker, sector, pe, roe)."""
    frame = pd.DataFrame(rows, columns=["ticker", "sector", "pe", "roe"]).set_index("ticker")
    frame.insert(0, "name", [f"{ticker} plc" for ticker in frame.index])
    for metric in METRICS:
        if metric not in frame:
            frame[metric] = 1.0
    return frame


# ---- helpers ----------------------------------------------------------------------------------------


def call_text(rank_by, kwargs):
    extra = "".join(f", {key}={value!r}" for key, value in kwargs.items())
    return f"screen(universe, {rank_by!r}{extra})"


def result_of(s, universe, rank_by, what=None, **kwargs):
    what = what or call_text(rank_by, kwargs)
    result = s.call("screen", universe, rank_by, **kwargs)
    expect.true(
        isinstance(result, pd.DataFrame),
        f"`{what}` should return a DataFrame, but it returned {short(result)} ({type(result).__name__}).",
    )
    expect.true(
        result.index.name == "ticker",
        f"The result of `{what}` should be indexed by ticker, with the index named `ticker`; its index is "
        f"named {result.index.name!r}.",
    )
    wanted = ["name", "sector", *rank_by, "score"]
    expect.true(
        list(result.columns) == wanted,
        f"The result of `{what}` should have exactly the columns {wanted}, in that order. It has {list(result.columns)}.",
    )
    return result


def members(result, expected, what):
    """The right companies, whatever their order."""
    tickers = list(result.index)
    wanted = [ticker for ticker, _ in expected]
    found, needed = set(tickers), set(wanted)
    extra = sorted(found - needed)
    lost = sorted(needed - found)
    if extra or lost or len(tickers) != len(wanted):
        detail = f" It includes {short(extra)}, which should not pass." if extra else ""
        detail += f" It leaves out {short(lost)}, which should pass." if lost else ""
        if not extra and not lost:
            detail = " Some companies appear more than once."
        raise CheckFailed(f"`{what}` should return {len(wanted)} companies, but it returns {len(tickers)}.{detail}")


def compare(result, expected, universe, rank_by, what):
    """The right companies, then each company's score, then the order, then the carried-over values."""
    members(result, expected, what)
    scores = dict(expected)
    actual_scores = result["score"].to_numpy(dtype=float)
    wanted_scores = np.array([NAN if scores[t] is None else scores[t] for t in result.index], dtype=float)
    agree = np.isclose(actual_scores, wanted_scores, rtol=0.0, atol=1e-9, equal_nan=True)
    for ticker, actual in zip(result.index[~agree], actual_scores[~agree]):
        wanted = scores[ticker]
        label = f"{what}.loc[{ticker!r}, 'score']"
        actual = float(actual)
        if wanted is None:
            expect.true(math.isnan(actual), f"`{label}` should be NaN (no score), but it is {actual!r}.")
        else:
            expect.true(not math.isnan(actual), f"`{label}` should be {wanted!r}, but it is NaN.")
            expect.close(actual, wanted, tol=1e-9, what=label)
    for position, (ticker, (want_ticker, want_score)) in enumerate(zip(result.index, expected), start=1):
        if ticker != want_ticker:
            reason = ""
            if scores[ticker] == want_score:
                reason = " They have the same score: ties are broken by ticker, A to Z."
            elif want_score is None or scores[ticker] is None:
                reason = " Companies with no score come after every scored company, in ticker order."
            raise CheckFailed(
                f"In `{what}`, position {position} should be {want_ticker} (score {want_score!r}), but it is "
                f"{ticker} (score {scores[ticker]!r}).{reason}"
            )
    for column in ["name", "sector", *rank_by]:
        carried = universe.loc[list(result.index), column]
        if not result[column].equals(carried):
            raise CheckFailed(
                f"The `{column}` column of `{what}` should carry each company's value from the universe, unchanged."
            )


def screened(s, universe, rank_by, what=None, **kwargs):
    result = result_of(s, universe, rank_by, what, **kwargs)
    expected = screen_loops(to_records(universe), rank_by, **kwargs)
    compare(result, expected, universe, rank_by, what or call_text(rank_by, kwargs))
    return result


SCORE = (
    "A score is the average over `rank_by` of each metric's sector z-score (part 2, with `limits`), signed "
    "so that better is positive: minus the z-score for P/E, P/B, EV/EBITDA and debt-to-equity, the z-score "
    "itself for the yields and ROE. Undefined on any metric means no score."
)
CRITERIA = (
    "A `max_` criterion keeps companies whose value is defined and at most the limit; a `min_` criterion, "
    "defined and at least the limit; `sectors` keeps the sectors named, in a list, tuple or set. None means "
    "not applied, and anything else is applied, including 0 and an empty collection."
)
VECTORISE = (
    "The screen must work on whole columns at once. Look for anything that visits companies one at a time: "
    "`iterrows`, `apply(..., axis=1)`, a comprehension or loop over rows, or `groupby(...).apply` with a "
    "Python function per company. `transform`, `clip`, `quantile`, boolean masks and `sort_values` all "
    "work on the columns as a whole."
)


# ---- checks ------------------------------------------------------------------------------------------


@check(
    "screen ranks the real universe on P/E: indexed by ticker, the specified columns, best first",
    concept="ds.pandas_sorting",
    feedback=SCORE + " Rows are ordered highest score first, ties by ticker, then the unscored companies by ticker.",
)
def ranks_real_universe(s):
    screened(s, real_universe(), ["pe"])


@check(
    "Scores combine several metrics, each signed so that better is positive",
    category="numerical",
    concept="ds.pandas_groupby",
    feedback=SCORE,
)
def combined_scores(s):
    screened(s, real_universe(), ["pe", "roe", "fcf_yield"])


@check(
    "An undefined value never passes a threshold: loss-makers fail max_pe, Financials fail max_ev_ebitda",
    category="edge",
    concept="ds.missing_data",
    feedback="A company with no P/E is not cheap: it is unmeasured, so it fails every `max_pe`, however "
    "generous. The same holds for every criterion. Comparisons with NaN are False, which is exactly the "
    "behaviour wanted, as long as nothing has been filled in first. " + CRITERIA,
)
def undefined_never_passes(s):
    universe = real_universe()
    records = to_records(universe)
    for rank_by, kwargs in [(["roe"], {"max_pe": 1000}), (["fcf_yield"], {"max_ev_ebitda": 100})]:
        what = call_text(rank_by, kwargs)
        members(result_of(s, universe, rank_by, what, **kwargs), screen_loops(records, rank_by, **kwargs), what)


@check(
    "Ties are broken by ticker, companies with no score come last by ticker, and top keeps the first rows",
    category="edge",
    concept="ds.pandas_sorting",
    feedback="Order by score, highest first, and break ties by ticker, A to Z; NaN scores go after every "
    "real score, also by ticker. `sort_values` accepts the index name alongside column names, a list of "
    "directions in `ascending`, and `na_position`. `top` is applied after the ordering.",
)
def ties_and_top(s):
    universe = small_universe(
        [
            ("TEC3", "Technology", 40.0, 0.20),
            ("UTL2", "Utilities", 20.0, 0.08),
            ("TEC1", "Technology", 20.0, 0.10),
            ("UTL1", "Utilities", 10.0, 0.06),
            ("BNK1", "Financials", NAN, -0.04),
            ("TEC2", "Technology", 30.0, 0.15),
            ("UTL3", "Utilities", 30.0, 0.07),
            ("AAA9", "Energy", NAN, -0.10),
        ]
    )
    screened(s, universe, ["pe"], limits=(0.0, 1.0))
    screened(s, universe, ["pe"], limits=(0.0, 1.0), top=4)
    screened(s, universe, ["pe"], limits=(0.0, 1.0), top=7)


@check(
    "The universe it is given is left exactly as it was",
    category="quality",
    concept="ds.pandas_filtering",
    feedback="Filter with boolean masks and build a new frame; never drop rows, add columns or sort in "
    "place on the universe you were handed. Every analyst's screen starts from the same table.",
)
def no_mutation(s):
    universe = real_universe()
    s.expect_no_mutation("screen", universe, ["pe", "roe"], max_debt_to_equity=1.0, sectors=["Energy", "Utilities"])


@check(
    "plot_scores draws an honest chart: one bar per scored company, best at the top, measured from zero",
    concept="ds.chart_design",
    feedback="A score is a distance from the sector average, so zero is the reference: bars start at zero, "
    "a vertical line marks it, and the axis must show it. Draw one horizontal bar per company that has a "
    "score, in the result's order with the best at the top (`ax.invert_yaxis()` after `barh`), tickers as "
    "labels, the x-axis labelled with the unit (standard deviations from the sector average) and the title "
    "given.",
)
def chart(s):
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    universe = real_universe()
    expected = screen_loops(to_records(universe), ["pe", "fcf_yield"], sectors=["Energy", "Healthcare", "Technology"])
    result = universe.loc[[t for t, _ in expected], ["name", "sector", "pe", "fcf_yield"]]
    result["score"] = [NAN if score is None else score for _, score in expected]
    plt.close("all")
    figure = s.call("plot_scores", result, "Cheap for its sector")
    expect.true(
        hasattr(figure, "axes") and hasattr(figure, "savefig"),
        f"`plot_scores(result, title)` should return the matplotlib Figure, but it returned {short(figure)}.",
    )
    expect.true(len(figure.axes) >= 1, "The figure returned by `plot_scores` has no axes.")
    ax = figure.axes[0]
    figure.canvas.draw()
    bars = [patch for patch in ax.patches if isinstance(patch, Rectangle)]
    scored = [(ticker, score) for ticker, score in expected if score is not None]
    expect.true(
        len(bars) == len(scored),
        f"The result has {len(scored)} companies with a score ({len(expected) - len(scored)} without), so the "
        f"chart should have {len(scored)} bars, but it has {len(bars)}. Companies with no score are not drawn.",
    )
    for bar in bars:
        expect.true(
            abs(bar.get_x()) < 1e-12,
            "Every bar should start at zero, the sector average, and run to the company's score.",
        )
    inverted = ax.yaxis_inverted()
    from_top = sorted(bars, key=lambda bar: bar.get_y() + bar.get_height() / 2, reverse=not inverted)
    widths = [bar.get_width() for bar in from_top]
    if len(scored) > 1 and np.allclose(widths[::-1], [score for _, score in scored]):
        raise CheckFailed(
            "The bars are in the result's order but upside down: `barh` draws the first bar at the bottom. "
            "Invert the y-axis so that the best company is at the top."
        )
    labels = {round(tick, 6): label.get_text() for tick, label in zip(ax.get_yticks(), ax.get_yticklabels())}
    for position, (bar, (ticker, score)) in enumerate(zip(from_top, scored), start=1):
        expect.close(
            bar.get_width(), score, tol=1e-9,
            what=f"the length of bar {position} from the top (it should be {ticker}'s score)",
        )
        centre = round(bar.get_y() + bar.get_height() / 2, 6)
        expect.true(
            labels.get(centre) == ticker,
            f"Bar {position} from the top should be labelled {ticker}, but its label is {labels.get(centre)!r}.",
        )
    low, high = ax.get_xlim()
    expect.true(low <= 0 <= high, f"The x-axis runs from {low:.2f} to {high:.2f}, which hides zero, the sector average.")
    expect.true(
        any(len(set(np.asarray(line.get_xdata(), dtype=float))) == 1 and float(np.asarray(line.get_xdata())[0]) == 0.0
            for line in ax.lines),
        "Mark zero with a vertical line (`ax.axvline(0)`): it is the sector average every bar is measured from.",
    )
    expect.true(
        "standard deviation" in ax.get_xlabel().lower(),
        f"The x-axis label should state the unit, standard deviations from the sector average; it is {ax.get_xlabel()!r}.",
    )
    titles = [chart_title(ax), figure._suptitle.get_text() if figure._suptitle is not None else ""]
    expect.true(
        "Cheap for its sector" in titles,
        f"The chart's title should be the title given, 'Cheap for its sector'; it is {titles[0]!r}.",
    )
    plt.close("all")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.default_args",
    feedback="A hidden case uses criteria at their exact boundaries, criteria of zero (`min_roe=0` means "
    "no loss-makers), sectors given as a set, a tuple and an empty list, several criteria at once, and "
    "`rank_by` naming a metric the screener does not have, or none at all, which must raise ValueError. "
    + CRITERIA,
)
def criteria_semantics(s):
    universe = real_universe()
    exact_pb = float(universe.loc["NGB", "pb"])
    screened(s, universe, ["pb"], what="screen(...)", max_pb=exact_pb)
    screened(s, universe, ["roe", "dividend_yield"], what="screen(...)", min_roe=0, min_dividend_yield=0)
    screened(s, universe, ["pe"], what="screen(...)", max_debt_to_equity=0)
    screened(s, universe, ["fcf_yield"], what="screen(...)", sectors={"Utilities", "Energy"}, min_fcf_yield=0.05)
    screened(s, universe, ["pe", "pb"], what="screen(...)", sectors=("Technology",), max_pe=30.0795)
    screened(s, universe, ["roe"], what="screen(...)", sectors=[])
    screened(s, universe, ["ev_ebitda"], what="screen(...)", max_ev_ebitda=9.0, max_pe=15, min_roe=0.1, top=0)
    for rank_by in (["pe", "price_to_sales"], []):
        expect.raises(ValueError, s.fn("screen"), universe, rank_by, what="screen(universe, rank_by)")


@check(
    "Hidden check",
    hidden=True,
    category="correctness",
    concept="ds.pandas_filtering",
    feedback="A hidden case compares screens with and without criteria. Scores are computed on the whole "
    "universe before any criterion is applied: a company's standing in its sector, and the winsorisation "
    "bounds, must not change because a screen happened to drop other companies. Score first, then filter.",
)
def scored_before_filtering(s):
    universe = real_universe()
    screened(s, universe, ["pe", "roe"], what="screen(...)", max_pe=15)
    screened(s, universe, ["ev_ebitda", "fcf_yield"], what="screen(...)", sectors=["Energy", "Materials"], min_fcf_yield=0.06)


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="ds.winsorisation",
    feedback="A hidden case screens an invented universe of 50,000 companies, with many tied multiples, "
    "undefined values, and a few P/Es in the thousands, and compares your ranking with the v0 loops "
    "position by position. Check the order of operations (winsorise across the universe, standardise "
    "within sectors, score, then filter), the tie-break, and where the unscored companies go.",
)
def agrees_with_loops(s):
    universe = synthetic(50_000, seed=20261130)
    records = to_records(universe)
    for rank_by, kwargs in [
        (["pe"], {"max_debt_to_equity": 1.5}),
        (["ev_ebitda", "fcf_yield", "roe"], {"min_dividend_yield": 0.01, "top": 20_000}),
    ]:
        result = result_of(s, universe, rank_by, "screen(...)", **kwargs)
        compare(result, screen_loops(records, rank_by, **kwargs), universe, rank_by, "screen(...)")


@check(
    "On 50,000 companies, screen runs in under a second and at least twice as fast as the v0 loops",
    category="efficiency",
    concept="ds.numpy_vectorisation",
    feedback=VECTORISE,
)
def fast_enough(s):
    universe = synthetic(50_000, seed=7)
    records = to_records(universe)
    kwargs = {"max_pe": 40.0, "min_roe": 0.0}
    screen = s.fn("screen")

    def timed(function, *args):
        start = time.perf_counter()
        function(*args, **kwargs)
        return time.perf_counter() - start

    try:
        first = timed(screen, universe, METRICS)
    except Exception as exc:
        raise CheckFailed(f"`screen(universe, rank_by, max_pe=40.0, min_roe=0.0)` raised {type(exc).__name__}: {exc}") from None
    if first > 3.0:
        raise CheckFailed(
            f"One screen of 50,000 companies on all seven metrics took {first:.1f} seconds. The budget is one second."
        )
    yours = min([first] + [timed(screen, universe, METRICS) for _ in range(2)])
    loops = min(timed(screen_loops, records, METRICS) for _ in range(3))
    expect.true(
        yours < 1.0,
        f"Your screen of 50,000 companies on all seven metrics took {yours * 1000:.0f} ms (best of three). "
        "The budget is one second.",
    )
    expect.true(
        2 * yours <= loops,
        f"Your screen of 50,000 companies on all seven metrics took {yours * 1000:.0f} ms (best of three); "
        f"the v0 loops took {loops * 1000:.0f} ms. It must take at most half as long as the loops.",
    )

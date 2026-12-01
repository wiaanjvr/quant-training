import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402

from qcheck import CheckFailed, chart_title, check, expect, short  # noqa: E402

FIRST, LAST = "2025-11-17", "2026-10-30"
HELPERS = ["assert_allclose", "assert_array_almost_equal", "assert_almost_equal", "assert_array_equal",
           "assert_equal", "assert_series_equal", "assert_frame_equal", "assert_index_equal"]

_cache = {}


# ---- independent reference implementations --------------------------------------------------------

def reference_values(transactions, prices, accounts):
    """Account values and flows by walking through each account's transactions in date order."""
    tx = transactions.assign(date=pd.to_datetime(transactions["date"])).sort_values("date", kind="stable")
    column = {ticker: j for j, ticker in enumerate(prices.columns)}
    grid = prices.to_numpy(dtype=float)
    values = np.zeros((len(prices.index), len(accounts)))
    flows = np.zeros((len(prices.index), len(accounts)))
    for a, account in enumerate(accounts):
        mine = list(tx[tx["account_id"] == account].itertuples(index=False))
        cash, held, k = 0.0, {}, 0
        for d, day in enumerate(prices.index):
            while k < len(mine) and mine[k].date <= day:
                row = mine[k]
                cash += row.amount
                if row.type == "BUY":
                    held[row.ticker] = held.get(row.ticker, 0.0) + row.quantity
                elif row.type == "SELL":
                    held[row.ticker] = held.get(row.ticker, 0.0) - row.quantity
                if row.type in ("DEPOSIT", "WITHDRAWAL") and row.date == day:
                    flows[d, a] += row.amount
                k += 1
            values[d, a] = cash + sum(q * grid[d, column[t]] for t, q in held.items() if q != 0)
    frame = dict(index=prices.index, columns=list(accounts))
    return pd.DataFrame(values, **frame), pd.DataFrame(flows, **frame)


def reference_families(values, flows, accounts, clients, fx):
    """Convert account by account, date by date, through US dollars, and add up by family."""
    rate = {(pd.Timestamp(d), c): r for d, c, r in zip(fx["date"], fx["currency"], fx["usd_per_unit"])}
    account_currency = dict(zip(accounts["account_id"], accounts["currency"]))
    account_family = dict(zip(accounts["account_id"], accounts["client_id"]))
    base = dict(zip(clients["client_id"], clients["base_currency"]))
    families = sorted({account_family[a] for a in values.columns})
    out_values = {family: np.zeros(len(values.index)) for family in families}
    out_flows = {family: np.zeros(len(values.index)) for family in families}
    days = [pd.Timestamp(day) for day in values.index]
    for account in values.columns:
        family, currency = account_family[account], account_currency[account]
        factor = np.array([
            (1.0 if currency == "USD" else rate[(day, currency)])
            / (1.0 if base[family] == "USD" else rate[(day, base[family])])
            for day in days
        ])
        out_values[family] += values[account].to_numpy() * factor
        out_flows[family] += flows[account].to_numpy() * factor
    return (pd.DataFrame(out_values, index=values.index, columns=families),
            pd.DataFrame(out_flows, index=values.index, columns=families))


def reference_mwr(values, flows):
    """Period money-weighted return by bisection, measured from the first close with value."""
    start = np.argmax(values.to_numpy() > 0)
    v, f = values.iloc[start:], flows.iloc[start:]
    days = np.array([(d - v.index[0]).days for d in v.index], dtype=float)
    total = days[-1]

    def gap(rate):
        return v.iloc[0] * (1 + rate) + sum(fl * (1 + rate) ** ((total - d) / total)
                                             for fl, d in zip(f.iloc[1:], days[1:])) - v.iloc[-1]

    low, high = -0.99, 10.0
    for _ in range(200):
        middle = (low + high) / 2
        if (gap(low) < 0) == (gap(middle) < 0):
            low = middle
        else:
            high = middle
    return (low + high) / 2


def reference_daily(values, flows):
    previous = values.shift(1)
    return ((values - flows) / previous.where(previous != 0) - 1).iloc[1:]


def reference_monthly(values, flows):
    return (1 + reference_daily(values, flows)).resample("ME").prod(min_count=1) - 1


def growth_and_drawdown(values, flows):
    start = np.argmax(values.to_numpy() > 0)
    v, f = values.iloc[start:], flows.iloc[start:]
    growth = [100.0]
    for t in range(1, len(v)):
        growth.append(growth[-1] * (v.iloc[t] - f.iloc[t]) / v.iloc[t - 1])
    growth = np.array(growth)
    return v.index, growth, 100 * (growth / np.maximum.accumulate(growth) - 1)


# Mistakes the player's tests must catch.

def mwr_ignores_timing(values, flows):
    return float((values.iloc[-1] - values.iloc[0] - flows.iloc[1:].sum()) / values.iloc[0])


def mwr_flips_flows(values, flows):
    return reference_mwr(values, -flows)


def mwr_annualised(values, flows):
    days = (values.index[-1] - values.index[0]).days
    return (1 + reference_mwr(values, flows)) ** (365 / days) - 1


def daily_ignores_flows(values, flows):
    return (values / values.shift(1) - 1).iloc[1:]


def daily_nets_flows_a_day_late(values, flows):
    previous = values.shift(1)
    return ((values - flows.shift(1)) / previous.where(previous != 0) - 1).iloc[1:]


def monthly_adds_days(values, flows):
    return reference_daily(values, flows).resample("ME").sum()


CORRECT = {"money_weighted_return": reference_mwr, "daily_returns": reference_daily, "monthly_returns": reference_monthly}


# ---- data ----------------------------------------------------------------------------------------

def books():
    if "books" not in _cache:
        prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
        accounts, clients, fx = pd.read_csv("accounts.csv"), pd.read_csv("clients.csv"), pd.read_csv("fx_rates.csv")
        values, flows = reference_values(pd.read_csv("transactions.csv"), prices.loc[FIRST:LAST],
                                         accounts["account_id"].tolist())
        _cache["books"] = (values, flows, accounts, clients, fx)
    values, flows, accounts, clients, fx = _cache["books"]
    return values.copy(), flows.copy(), accounts.copy(), clients.copy(), fx.copy()


def families():
    if "families" not in _cache:
        _cache["families"] = reference_families(*books())
    family_values, family_flows = _cache["families"]
    return family_values.copy(), family_flows.copy()


def label(value):
    return str(value.date()) if isinstance(value, pd.Timestamp) else repr(value)


def as_frame(value, what):
    if value is None:
        raise CheckFailed(f"`{what}` returned None. Does the function end with `return`?")
    if not isinstance(value, pd.DataFrame):
        raise CheckFailed(f"`{what}` should be a DataFrame, but it is {short(value)} ({type(value).__name__}).")
    return value


def same_frame(actual, expected, what, rel=1e-9):
    actual = as_frame(actual, what)
    if list(actual.columns) != list(expected.columns):
        raise CheckFailed(f"The columns of `{what}` should be {short(list(expected.columns))}; they are {short(list(actual.columns))}.")
    if not actual.index.equals(expected.index):
        raise CheckFailed(f"`{what}` should have the same dates as `values`, {label(expected.index[0])} to "
                          f"{label(expected.index[-1])}; its index starts {short(list(actual.index[:2]))}.")
    got, want = actual.to_numpy(dtype=float), expected.to_numpy(dtype=float)
    wrong = ~np.isclose(got, want, rtol=rel, atol=1e-6)
    if wrong.any():
        row, column = np.argwhere(wrong)[0]
        raise CheckFailed(f"`{what}` at {label(expected.index[row])}, column {expected.columns[column]} should be "
                          f"{float(want[row, column]):,.2f}, but it is {float(got[row, column]):,.2f}.")


def player_families(s, *args, what="family_totals(values, flows, accounts, clients, fx)"):
    result = s.call("family_totals", *args)
    if not (isinstance(result, tuple) and len(result) == 2):
        raise CheckFailed(f"`{what}` should return two DataFrames, `(family_values, family_flows)`; it returned {short(result)}.")
    return as_frame(result[0], f"{what}[0]"), as_frame(result[1], f"{what}[1]")


def mwr_of(s, values, flows, what):
    result = s.call("money_weighted_return", values, flows)
    if isinstance(result, (pd.Series, np.ndarray, list, tuple)):
        raise CheckFailed(f"`{what}` should return one number, a float, but it returned {short(result)}.")
    try:
        return float(result)
    except (TypeError, ValueError):
        raise CheckFailed(f"`{what}` should return a float, but it returned {short(result)} ({type(result).__name__}).") from None


def figure_of(s, values, flows, title):
    figure = s.call("chart_pack", values, flows, title)
    if figure is None:
        raise CheckFailed("`chart_pack(values, flows, title)` returned None. It must `return fig`, so that the pack can save it and these checks can read it.")
    if not isinstance(figure, Figure):
        raise CheckFailed(f"`chart_pack` should return a matplotlib Figure, but it returned {short(figure)} ({type(figure).__name__}).")
    return figure


def panels(figure):
    axes = [ax for ax in figure.axes if ax.get_visible()]
    if len(axes) != 2:
        raise CheckFailed(f"The figure should have exactly two panels (Axes); it has {len(axes)}.")
    top, bottom = sorted(axes, key=lambda ax: -ax.get_position().y0)
    if top.get_position().y0 <= bottom.get_position().y0 + 1e-9:
        raise CheckFailed("The two panels should be stacked one above the other.")
    return top, bottom


def growth_line(top, growth):
    for line in top.get_lines():
        y = np.asarray(line.get_ydata(), dtype=float)
        if len(y) == len(growth) and np.allclose(y, growth, rtol=1e-6):
            return line
    lengths = [len(line.get_ydata()) for line in top.get_lines()]
    near = [line for line in top.get_lines() if len(line.get_ydata()) == len(growth)]
    if near:
        y = np.asarray(near[0].get_ydata(), dtype=float)
        i = int(np.argmax(~np.isclose(y, growth, rtol=1e-6)))
        raise CheckFailed(f"The top panel's line has the right number of points, but point {i} is {y[i]:.4f} where the "
                          f"growth of 100 is {growth[i]:.4f}. It starts at {y[0]:.4f}; it should start at exactly 100.")
    raise CheckFailed(f"The top panel should draw the growth of 100 as one line with a point for each of the {len(growth)} "
                      f"dates of the period; its lines have {lengths} points.")


def drawdown_points(bottom):
    """Every y value the bottom panel draws: its lines and any filled areas."""
    found = [np.asarray(line.get_ydata(), dtype=float) for line in bottom.get_lines() if len(line.get_ydata()) > 2]
    for collection in bottom.collections:
        for path in collection.get_paths():
            found.append(np.asarray(path.vertices[:, 1], dtype=float))
    return np.concatenate(found) if found else np.array([])


# ---- family_totals ---------------------------------------------------------------------------------

@check(
    "family_totals: every family's daily value and flows, in its own base currency",
    concept="ds.numpy_broadcasting",
    feedback="Convert each account's column at each date's rates, then add the columns of each family. An "
    "amount in currency C is worth amount x (US dollars per C) / (US dollars per base) in the base currency, "
    "and the rates change every day, so the conversion is a table of factors, one per date and account, "
    "multiplied element by element. A US dollar is worth exactly 1.0 US dollar: the rate file has no USD "
    "rows. Families are columns in client_id order. The frames you are given are not to be changed.",
)
def family_real(s):
    values, flows, accounts, clients, fx = books()
    given = (values, flows, accounts, clients, fx)
    copies = [frame.copy() for frame in given]
    try:
        result = s.fn("family_totals")(*given)
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(f"`family_totals(values, flows, accounts, clients, fx)` raised {type(error).__name__}: {error}") from None
    for name, frame, copy in zip(["values", "flows", "accounts", "clients", "fx"], given, copies):
        expect.true(frame.equals(copy) and list(frame.columns) == list(copy.columns),
                    f"`family_totals` changed `{name}`, which every family's report reads. Convert into new frames.")
    if not (isinstance(result, tuple) and len(result) == 2):
        raise CheckFailed(f"`family_totals(...)` should return two DataFrames, `(family_values, family_flows)`; it returned {short(result)}.")
    family_values = as_frame(result[0], "family_totals(...)[0]")
    family_flows = as_frame(result[1], "family_totals(...)[1]")
    want_values, want_flows = families()
    same_frame(family_values, want_values, "family_values")
    same_frame(family_flows, want_flows, "family_flows")


# ---- money_weighted_return -------------------------------------------------------------------------

@check(
    "money_weighted_return: the period's rate for cases that can be worked out by hand",
    concept="fin.money_weighted_return",
    feedback="With no flows the money-weighted return is simply last value over first, less one. With "
    "flows, each one grows only for the fraction of the period still to run after it arrives: 100 held "
    "for the whole of a two-day period and 100 more added after one day, worth 231 at the end, earned "
    "21% (100 x 1.21 + 100 x 1.21^0.5 = 231). The figure is for the period, not annualised. Solve for the "
    "rate with `scipy.optimize`, for example `brentq` over a bracket that contains it.",
)
def mwr_known(s):
    dates = pd.to_datetime(["2026-01-02", "2026-04-15", "2026-07-31"])
    got = mwr_of(s, pd.Series([400.0, 380.0, 450.0], index=dates), pd.Series(0.0, index=dates), "money_weighted_return(values, flows)")
    expect.close(got, 0.125, tol=1e-7, what="money_weighted_return(values, flows) with no flows")
    dates = pd.to_datetime(["2026-01-01", "2026-01-02", "2026-01-03"])
    got = mwr_of(s, pd.Series([100.0, 210.0, 231.0], index=dates), pd.Series([0.0, 100.0, 0.0], index=dates),
                 "money_weighted_return(values, flows)")
    expect.close(got, 0.21, tol=1e-7, what="money_weighted_return(values, flows) for 100, then 100 more half way, worth 231")


@check(
    "money_weighted_return: the families' returns for the period",
    category="numerical",
    concept="fin.money_weighted_return",
    feedback="Use each family's daily values and flows from `family_totals`. The first value is the money "
    "already invested; each later flow is money the family added (positive) or took out (negative), and "
    "grows for the calendar days left after its date, as a fraction of the period's calendar days. The "
    "flow on the first date is already inside the first value: do not count it twice. Leave the Series "
    "you are given as they are.",
)
def mwr_real(s):
    family_values, family_flows = families()
    series = (family_values["C007"], family_flows["C007"])
    before = (series[0].copy(), series[1].copy())
    try:
        s.fn("money_weighted_return")(*series)
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(f"`money_weighted_return(values, flows)` raised {type(error).__name__}: {error}") from None
    expect.true(series[0].equals(before[0]) and series[1].equals(before[1]),
                "`money_weighted_return` changed the Series it was given.")
    for family in ["C040", "C007", "C028", "C012"]:
        got = mwr_of(s, family_values[family], family_flows[family], f'money_weighted_return(family_values["{family}"], family_flows["{family}"])')
        expect.close(got, reference_mwr(family_values[family], family_flows[family]), tol=1e-6,
                     what=f'money_weighted_return(family_values["{family}"], family_flows["{family}"])')


# ---- chart_pack -------------------------------------------------------------------------------------

@check(
    "chart_pack: two stacked panels on one time axis, growth of 100 above with its base line drawn",
    concept="ds.subplots",
    feedback="`plt.subplots(2, 1, sharex=True)` gives two panels on one time axis; the function returns the "
    "Figure. The top panel draws the time-weighted growth of 100 as a single line with a point for every "
    "date of the period: exactly 100 on the first date, then 100 compounded by each day's return. "
    "`axhline(100)` draws the base. The title is the one passed in, and both panels say what their axis "
    "measures.",
)
def chart_growth(s):
    family_values, family_flows = families()
    title = "Vandenberg Family: 17 Nov 2025 to 30 Oct 2026, EUR"
    series = (family_values["C040"], family_flows["C040"])
    before = (series[0].copy(), series[1].copy())
    try:
        figure = s.fn("chart_pack")(*series, title)
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(f"`chart_pack(values, flows, title)` raised {type(error).__name__}: {error}") from None
    expect.true(series[0].equals(before[0]) and series[1].equals(before[1]), "`chart_pack` changed the Series it was given.")
    if not isinstance(figure, Figure):
        raise CheckFailed(f"`chart_pack` should return a matplotlib Figure (`return fig`), but it returned {short(figure)}.")
    try:
        top, bottom = panels(figure)
        expect.true(top.get_shared_x_axes().joined(top, bottom), "The two panels should share their x axis (`sharex=True`).")
        _, growth, _ = growth_and_drawdown(family_values["C040"], family_flows["C040"])
        growth_line(top, growth)
        expect.true(any(np.allclose(np.asarray(line.get_ydata(), dtype=float), 100.0) for line in top.get_lines()),
                    "The top panel should draw a horizontal line at 100, the starting value.")
        titles = [chart_title(top), figure.get_suptitle()]
        shown = next((text for text in titles if text), "")
        expect.true(title in titles, f"The chart's title should be {title!r}; it is {shown!r}.")
        expect.true(top.get_ylabel().strip() != "" and bottom.get_ylabel().strip() != "",
                    "Both panels need a y-axis label saying what is measured.")
    finally:
        plt.close(figure)


@check(
    "chart_pack: the drawdown below, in percent, falling from a zero line at the top of its panel",
    concept="fin.drawdown",
    feedback="Drawdown is the growth of 100 over its highest value so far, less one: zero at every new high "
    "and negative otherwise. Draw it in percent (-12.5, not -0.125), as a line or an area filled down from "
    "zero, and end the panel's y axis at exactly zero (`set_ylim(top=0)`), so that the panel shows only "
    "falls and their depth reads at a glance.",
)
def chart_drawdown(s):
    family_values, family_flows = families()
    figure = figure_of(s, family_values["C040"], family_flows["C040"], "Vandenberg Family")
    try:
        _, bottom = panels(figure)
        _, _, drawdown = growth_and_drawdown(family_values["C040"], family_flows["C040"])
        points = drawdown_points(bottom)
        expect.true(len(points) > 0, "The bottom panel draws nothing: no line and no filled area.")
        if np.isclose(points.min(), drawdown.min() / 100, atol=1e-6):
            raise CheckFailed(f"The drawdown is drawn as a decimal (deepest {points.min():.4f}); draw it in percent "
                              f"(deepest {drawdown.min():.2f}).")
        missing = [d for d in drawdown if np.min(np.abs(points - d)) > 1e-6]
        if missing:
            raise CheckFailed(f"The bottom panel should draw the drawdown in percent; for example {missing[0]:.4f} "
                              f"is not among its points. The deepest fall is {drawdown.min():.4f}.")
        expect.true(points.max() <= 1e-9, f"The bottom panel draws a value above zero ({points.max():.4f}); a drawdown is never positive.")
        low, high = bottom.get_ylim()
        expect.true(abs(high) < 1e-9, f"The drawdown panel's y axis should end at exactly 0 at the top; it ends at {high:.4f}.")
        expect.true(low <= drawdown.min(), f"The drawdown panel's y axis starts at {low:.2f}, above the deepest fall, {drawdown.min():.2f}.")
    finally:
        plt.close(figure)


# ---- the player's tests -----------------------------------------------------------------------------

def run_against(s, overrides):
    """Run the player's tests with the correct implementations, then the given replacements, swapped in."""
    replace = dict(CORRECT)
    replace.update(overrides)
    return s.run_tests(replace=replace)


def sound_tests(s):
    outcomes = run_against(s, {})
    sound = {name for name, passed, _ in outcomes if passed}
    return outcomes, sound


@check(
    "Your tests pass against correct code, and compare numbers with numpy.testing or pandas.testing",
    concept="se.unit_tests",
    feedback="At least three `test_` functions, each building a small case whose answer you can work out by "
    "hand (no files), and comparing with `numpy.testing.assert_allclose` or `pandas.testing.assert_frame_equal` "
    "and friends, which compare within a tolerance and say where two numbers differ. A test that fails on "
    "correct code asserts something untrue: check the case by hand. A test that calls a function must use "
    "the names the brief gives. `assert_frame_equal` and `assert_series_equal` also compare the index's "
    "frequency: a `resample(\"ME\")` result carries `freq=\"ME\"`, so if you built the expected index by "
    "hand, pass `check_freq=False`.",
)
def tests_sound(s):
    outcomes, sound = sound_tests(s)
    expect.true(len(outcomes) >= 3, f"You have {len(outcomes)} test function(s); the brief asks for at least three.")
    failing = [(name, message) for name, passed, message in outcomes if not passed]
    if failing:
        name, message = failing[0]
        raise CheckFailed(f"`{name}` fails against the correct implementation ({message[:400]}). A test that fails on "
                          "correct code is asserting something that is not true.")
    expect.true(any(s.uses_call(helper) for helper in HELPERS),
                "Your tests should compare numbers with `numpy.testing` (for example `assert_allclose`) or `pandas.testing` "
                "(for example `assert_series_equal`), not with `==` or a bare `assert`.")


@check(
    "Your tests catch the four mistakes Tobias has seen",
    concept="se.unit_tests",
    feedback="Each mistake must make at least one test that passes on correct code fail. Flows' timing "
    "ignored and flows' sign reversed only show in a money-weighted case that has a flow, and the right "
    "answer must be one you worked out. Deposits counted as performance only show in a daily case with a "
    "deposit or a withdrawal. Months added instead of compounded only show when a month has two or more "
    "measured days with returns that are not zero.",
)
def tests_catch(s):
    _, sound = sound_tests(s)
    expect.true(bool(sound), "None of your tests passes against the correct implementation, so none of them can catch a mistake.")
    for name, faulty, fault in [
        ("money_weighted_return", mwr_ignores_timing, "ignores when the flows arrived (gain over the first value)"),
        ("money_weighted_return", mwr_flips_flows, "counts deposits as withdrawals and withdrawals as deposits"),
        ("daily_returns", daily_ignores_flows, "counts deposits and withdrawals as performance"),
        ("monthly_returns", monthly_adds_days, "adds a month's daily returns instead of compounding them"),
    ]:
        caught = [test for test, passed, _ in run_against(s, {name: faulty}) if test in sound and not passed]
        expect.true(bool(caught), f"Your tests all pass against a `{name}` that {fault}. No test notices.")


# ---- hidden cases ------------------------------------------------------------------------------------

@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.numpy_broadcasting",
    feedback="A hidden case passes the values of only some accounts, in no particular order, with the rate "
    "file shuffled and its dates as text. Only the families of those accounts appear, in client_id order. "
    "Rates must be matched by date and currency, never by position in the file, and a family whose base "
    "currency is the US dollar needs no rate for it.",
)
def family_hidden(s):
    values, flows, accounts, clients, fx = books()
    chosen = ["ACC0069", "ACC0002", "ACC0052", "ACC0031", "ACC0024", "ACC0040"]
    values, flows = values[chosen], flows[chosen]
    shuffled = fx.sample(frac=1.0, random_state=3).reset_index(drop=True)
    family_values, family_flows = player_families(s, values, flows, accounts, clients, shuffled)
    want_values, want_flows = reference_families(values, flows, accounts, clients, fx)
    same_frame(family_values, want_values, "family_values")
    same_frame(family_flows, want_flows, "family_flows")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.money_weighted_return",
    feedback="A hidden case tests the edges of the period: a family whose money arrived half way through it is "
    "measured from its first close with a value, both by `money_weighted_return` (its first deposit is "
    "already in that value) and by `chart_pack` (its growth of 100 starts there, with a point for each close "
    "from then on, and its drawdown starts at zero). Other cases have heavy withdrawals, a flow on the very "
    "last day (it has no time left to grow) and a period that lost money. The return is a float.",
)
def mwr_hidden(s):
    family_values, family_flows = families()
    for family in ["C041", "C039", "C029"]:
        got = mwr_of(s, family_values[family], family_flows[family], "money_weighted_return(values, flows)")
        expect.close(got, reference_mwr(family_values[family], family_flows[family]), tol=1e-6, what="money_weighted_return(values, flows)")
    dates = pd.to_datetime(["2026-01-05", "2026-02-16", "2026-04-01", "2026-06-30"])
    cases = [
        (pd.Series([0.0, 500.0, 520.0, 470.0], index=dates), pd.Series([0.0, 500.0, 0.0, 0.0], index=dates)),
        (pd.Series([1000.0, 640.0, 300.0, 330.0], index=dates), pd.Series([0.0, -400.0, -350.0, 0.0], index=dates)),
        (pd.Series([1000.0, 980.0, 1010.0, 1500.0], index=dates), pd.Series([0.0, 0.0, 0.0, 500.0], index=dates)),
    ]
    for values, flows in cases:
        got = mwr_of(s, values, flows, "money_weighted_return(values, flows)")
        expect.close(got, reference_mwr(values, flows), tol=1e-7, what="money_weighted_return(values, flows)")
    figure = figure_of(s, family_values["C041"], family_flows["C041"], "Prescott Family")
    try:
        top, bottom = panels(figure)
        _, growth, drawdown = growth_and_drawdown(family_values["C041"], family_flows["C041"])
        growth_line(top, growth)
        points = drawdown_points(bottom)
        expect.true(len(points) > 0 and all(np.min(np.abs(points - d)) <= 1e-6 for d in drawdown),
                    "The drawdown of a family that started mid-period is not drawn as expected.")
    finally:
        plt.close(figure)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="se.unit_tests",
    feedback="Your tests are run against two more faulty versions: a `daily_returns` that subtracts each "
    "flow on the day after it happened (the reporting system's own fault), and a `money_weighted_return` "
    "that annualises its answer. A daily case with a flow, and a money-weighted case over a period that is "
    "not exactly a year, would each catch one.",
)
def tests_catch_more(s):
    _, sound = sound_tests(s)
    for name, faulty in [("daily_returns", daily_nets_flows_a_day_late), ("money_weighted_return", mwr_annualised)]:
        caught = [test for test, passed, _ in run_against(s, {name: faulty}) if test in sound and not passed]
        expect.true(bool(caught), "A faulty version passes all your tests.")

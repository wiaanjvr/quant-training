import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect

ROOT_252 = np.sqrt(252)
_CACHE = {}


def wide_prices():
    """The wide table of closes, built independently with set_index and unstack."""
    if "wide" not in _CACHE:
        prices = pd.read_csv("prices.csv", parse_dates=["date"])
        _CACHE["wide"] = prices.set_index(["date", "ticker"])["close"].unstack().sort_index()
    return _CACHE["wide"].copy()


def reference_returns():
    wide = wide_prices()
    return (wide / wide.shift(1) - 1).iloc[1:]


def close(actual, expected, what, rel=1e-9):
    """expect.close, with numpy scalars shown as plain numbers in the message."""
    try:
        actual = float(actual)
    except (TypeError, ValueError):
        pass
    expect.close(actual, expected, rel=rel, what=what)


def label(value):
    if isinstance(value, pd.Timestamp):
        return str(value.date())
    return repr(value)


def as_frame(value, what, kind=pd.DataFrame):
    if value is None:
        raise CheckFailed(f"`{what}` returned None. Does the function end with `return`?")
    if not isinstance(value, kind):
        raise CheckFailed(f"`{what}` should return a {kind.__name__}, but it returned a {type(value).__name__}.")
    return value


def same_frame(actual, expected, what, rel=1e-9, hint=""):
    """Compare two frames by value, naming the first thing that differs."""
    actual = as_frame(actual, what)
    if actual.shape != expected.shape:
        raise CheckFailed(
            f"`{what}` has {actual.shape[0]} rows and {actual.shape[1]} columns; it should have "
            f"{expected.shape[0]} rows and {expected.shape[1]} columns. {hint}".strip()
        )
    if list(actual.columns) != list(expected.columns):
        raise CheckFailed(
            f"The columns of `{what}` should start {list(expected.columns)[:4]}; they start {list(actual.columns)[:4]}."
        )
    if not actual.index.equals(expected.index):
        for position, (got, want) in enumerate(zip(actual.index, expected.index)):
            if got != want:
                raise CheckFailed(
                    f"Row {position} of `{what}` is labelled {label(got)}; it should be labelled {label(want)}. {hint}".strip()
                )
    try:
        got = actual.to_numpy(dtype=float)
    except (TypeError, ValueError):
        raise CheckFailed(f"`{what}` should hold numbers, but some of its values are not numeric.") from None
    want = expected.to_numpy(dtype=float)
    nan_differs = np.isnan(got) != np.isnan(want)
    if nan_differs.any():
        row, column = np.argwhere(nan_differs)[0]
        where = f"`{what}` at {label(expected.index[row])}, column {expected.columns[column]}"
        if np.isnan(want[row, column]):
            raise CheckFailed(f"{where} should be missing (NaN), but it is {float(got[row, column])!r}. {hint}".strip())
        raise CheckFailed(f"{where} should be {float(want[row, column])!r}, but it is missing (NaN). {hint}".strip())
    wrong = ~np.isclose(got, want, rtol=rel, atol=1e-12, equal_nan=True)
    if wrong.any():
        row, column = np.argwhere(wrong)[0]
        raise CheckFailed(
            f"`{what}` at {label(expected.index[row])}, column {expected.columns[column]} should be "
            f"{float(want[row, column])!r}, but it is {float(got[row, column])!r}. {hint}".strip()
        )


def unchanged(s, name, frame, *args):
    """Call the player's function on `frame` itself and fail if the frame changed."""
    before = frame.copy(deep=True)
    try:
        result = s.fn(name)(frame, *args)
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(f"`{name}(...)` raised {type(error).__name__}: {error}") from None
    expect.true(
        frame.equals(before) and list(frame.columns) == list(before.columns),
        f"`{name}` changed the table it was given. Ingrid's other sheets read the same table: build and "
        "return a new one instead.",
    )
    return result


@check(
    "daily_returns: 782 days of simple returns, first date dropped",
    concept="fin.simple_return",
    feedback="A daily return is today's close over yesterday's, minus one, for every column at once: "
    "`pct_change`. The first date has no yesterday, so its row goes.",
)
def returns_values(s):
    returns = s.call("daily_returns", wide_prices())
    same_frame(returns, reference_returns(), "daily_returns(wide)")


@check(
    "daily_returns: a missing price gives NaN, never 0.0",
    category="edge",
    concept="ds.pandas_pct_change",
    feedback="Plain `pct_change()` fills a missing price from the day before, so the missing day shows a "
    "return of exactly 0.0 and the next day's return spans two days. Both are invented. "
    "`pct_change(fill_method=None)` leaves them missing.",
)
def returns_gap(s):
    index = pd.bdate_range("2026-03-02", periods=5, name="date")
    wide = pd.DataFrame({"FULL": [50.0, 51.0, 51.0, 49.98, 50.0], "GAP": [20.0, 21.0, np.nan, 22.0, 22.0]}, index=index)
    expected = pd.DataFrame(
        {"FULL": [0.02, 0.0, -0.02, 50.0 / 49.98 - 1], "GAP": [0.05, np.nan, np.nan, 0.0]}, index=index[1:]
    )
    same_frame(s.call("daily_returns", wide), expected, "daily_returns(wide) for a share with one missing close")


@check(
    "rolling_volatility: rolling sample standard deviation over 63 days, times the square root of 252",
    concept="ds.pandas_rolling",
    feedback="`returns.rolling(63).std()` is the standard deviation of each trailing 63-day window. It is a "
    "daily figure; multiplying by the square root of 252 annualises it, because variance grows with time "
    "and volatility with its square root. pandas' `std` is the sample standard deviation (ddof=1); "
    "`np.std` on an array is the population one (ddof=0) and comes out slightly smaller.",
)
def rolling_values(s):
    returns = reference_returns()
    vol = as_frame(s.call("rolling_volatility", returns), "rolling_volatility(returns)")
    expected = {"ALD": 0.46210236641547187, "HLD": 0.4165764056071822, "NGB": 0.15420381827510177}
    for ticker, value in expected.items():
        try:
            got = vol.loc["2024-03-28", ticker]
        except KeyError:
            raise CheckFailed(
                "`rolling_volatility(returns)` should keep the dates and tickers of `returns`, but "
                f"`.loc[\"2024-03-28\", \"{ticker}\"]` does not exist in it."
            ) from None
        close(got, value, rel=1e-9, what=f'rolling_volatility(returns).loc["2024-03-28", "{ticker}"]')
    same_frame(vol, returns.rolling(63).std() * ROOT_252, "rolling_volatility(returns)")


@check(
    "rolling_volatility: no figure until a full window of returns exists",
    category="edge",
    concept="ds.pandas_rolling",
    feedback="A 63-day volatility computed from five days is a different statistic wearing the same name. "
    "`rolling(window)` leaves the first window - 1 dates as NaN by default; do not lower `min_periods`.",
)
def rolling_warm_up(s):
    returns = reference_returns()
    vol = as_frame(s.call("rolling_volatility", returns), "rolling_volatility(returns)")
    leading = int(vol["ALD"].isna().sum())
    expect.true(
        leading == 62 and bool(vol["ALD"].iloc[:62].isna().all()) and not np.isnan(vol["ALD"].iloc[62]),
        f"`rolling_volatility(returns)[\"ALD\"]` has {leading} missing values; with a 63-day window the first "
        "62 dates, and only those, should be NaN.",
    )


@check(
    "rolling_volatility respects the window it is given",
    category="edge",
    concept="ds.pandas_rolling",
    feedback="`window` is a parameter: a one-month window (21 days) must give a one-month volatility. Use "
    "the argument rather than a fixed 63.",
)
def rolling_window(s):
    returns = reference_returns()
    vol = as_frame(s.call("rolling_volatility", returns, 21), "rolling_volatility(returns, 21)")
    close(vol.loc["2024-03-28", "ALD"], 0.45206718336144164, rel=1e-9, what='rolling_volatility(returns, 21).loc["2024-03-28", "ALD"]')
    expect.equal(int(vol["HLD"].isna().sum()), 20, what='rolling_volatility(returns, 21)["HLD"].isna().sum()')


@check(
    "growth_of_100 compounds the daily returns and ends at 100 times one plus the total return",
    concept="fin.compounding",
    feedback="Growth compounds: each day multiplies the value by one plus that day's return. "
    "`(1 + returns).cumprod()` does it down every column at once. Adding returns with `cumsum` ignores "
    "compounding and drifts away from what the prices say.",
)
def growth(s):
    returns = reference_returns()
    grown = s.call("growth_of_100", returns)
    same_frame(grown, 100 * (1 + returns).cumprod(), "growth_of_100(returns)")
    expected = {"ALD": 164.105731225296, "HLD": 269.0379008746362, "NGB": 74.38304425946953}
    for ticker, value in expected.items():
        close(grown[ticker].iloc[-1], value, rel=1e-9, what=f'growth_of_100(returns)["{ticker}"].iloc[-1]')


@check(
    "drawdowns: the fall from the running peak, for a whole table at once",
    concept="fin.drawdown",
    feedback="Drawdown measures from the highest value so far, not from the start: `values.cummax()` is "
    "that running peak for every column, and `values / peak - 1` is the drawdown. It is zero at a new "
    "high and negative everywhere else.",
)
def drawdown_values(s):
    index = pd.bdate_range("2026-06-01", periods=6, name="date")
    values = pd.DataFrame(
        {"A": [100.0, 120.0, 90.0, 110.0, 130.0, 117.0], "B": [50.0, 40.0, 45.0, 30.0, 60.0, 60.0]}, index=index
    )
    expected = pd.DataFrame(
        {"A": [0.0, 0.0, -0.25, 110 / 120 - 1, 0.0, -0.1], "B": [0.0, -0.2, -0.1, -0.4, 0.0, 0.0]}, index=index
    )
    same_frame(s.call("drawdowns", values), expected, "drawdowns(values)")
    on_prices = as_frame(s.call("drawdowns", wide_prices()), "drawdowns(wide)")
    expect.true(
        float(np.nanmax(on_prices.to_numpy(dtype=float))) <= 1e-12,
        "Some values of `drawdowns(wide)` are positive. A price can never be above its own running peak.",
    )
    close(on_prices["ALD"].min(), -0.3026737967914438, rel=1e-9, what='drawdowns(wide)["ALD"].min()')


@check(
    "risk_table: one row per ticker with total_return, volatility, latest_volatility and max_drawdown",
    concept="ds.pandas_rolling",
    feedback="Each column is one number per ticker: a whole-table operation reduced to a Series. "
    "`total_return` is the last close over the first, minus one. `volatility` is the sample standard "
    "deviation of every daily return times the square root of 252 (not 261, even though this calendar "
    "has no holidays). `latest_volatility` is the last row of the rolling figure, and `max_drawdown` the "
    "smallest value in each column of the drawdowns of the prices. Put the four Series side by side with "
    "`pd.DataFrame({...})`, keeping the tickers as the index.",
)
def summary(s):
    table = as_frame(s.call("risk_table", wide_prices()), "risk_table(wide)")
    columns = ["total_return", "volatility", "latest_volatility", "max_drawdown"]
    expect.equal(list(table.columns), columns, what="list(risk_table(wide).columns)")
    expect.equal(len(table), 60, what="len(risk_table(wide))")
    expect.true(
        list(table.index) == sorted(wide_prices().columns),
        "`risk_table(wide)` should have one row per ticker, indexed by ticker in alphabetical order.",
    )
    expected = {
        "ALD": [0.6410573122529648, 0.34753705158170517, 0.26683202511671067, -0.3026737967914438],
        "HVU": [0.24684020194063505, 0.205991525805834, 0.1659187224446811, -0.30691922354414525],
        "NGB": [-0.25616955740530234, 0.15981998696468813, 0.12331248518548991, -0.3141653501843076],
    }
    for ticker, values in expected.items():
        for column, value in zip(columns, values):
            close(table.loc[ticker, column], value, rel=1e-9, what=f'risk_table(wide).loc["{ticker}", "{column}"]')


@check(
    "None of the functions changes the table it is given",
    category="quality",
    concept="ds.pandas_index",
    feedback="Adding a column, sorting in place or filling gaps in the table you were passed changes it for "
    "every other caller. Each function should leave its argument as it found it and return a new table.",
)
def no_mutation(s):
    unchanged(s, "daily_returns", wide_prices())
    unchanged(s, "rolling_volatility", reference_returns(), 63)
    unchanged(s, "growth_of_100", reference_returns())
    unchanged(s, "drawdowns", wide_prices())
    unchanged(s, "risk_table", wide_prices(), 63)

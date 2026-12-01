import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect

_CACHE = {}
MISSING_SHARES = (
    "If whole shares are missing, look at which ones: a join that keeps only rows with a matching rate "
    "drops every share whose currency has no rows in the rate file."
)


def table(name, parse_dates=True):
    """A fresh copy of one of the three workspace files."""
    key = (name, parse_dates)
    if key not in _CACHE:
        dates = ["date"] if parse_dates and name != "securities.csv" else None
        _CACHE[key] = pd.read_csv(name, parse_dates=dates)
    return _CACHE[key].copy()


def inputs(parse_dates=True):
    return table("prices.csv", parse_dates), table("fx_rates.csv", parse_dates), table("securities.csv")


def reference_usd_wide(prices=None):
    """Independent route: merge the long tables, then unstack (the reference never picks columns by currency)."""
    prices = table("prices.csv") if prices is None else prices
    merged = prices.merge(table("securities.csv")[["ticker", "currency"]], on="ticker", how="left")
    merged = merged.merge(table("fx_rates.csv"), on=["date", "currency"], how="left")
    merged.loc[merged["currency"] == "USD", "usd_per_unit"] = 1.0
    merged["usd_close"] = merged["close"] * merged["usd_per_unit"]
    return merged.set_index(["date", "ticker"])["usd_close"].unstack().sort_index()


def reference_monthly(prices=None):
    wide = reference_usd_wide(prices)
    month_end = wide.groupby(wide.index.to_period("M")).last()
    month_end.index = month_end.index.to_timestamp(how="end").normalize()
    month_end.index.name = "date"
    return (month_end / month_end.shift(1) - 1).iloc[1:]


def label(value):
    if isinstance(value, pd.Timestamp):
        return str(value.date())
    return repr(value)


def close(actual, expected, what, rel=1e-9):
    try:
        actual = float(actual)
    except (TypeError, ValueError):
        pass
    expect.close(actual, expected, rel=rel, what=what)


def cell(frame, row, column, what):
    """frame.loc[row, column], or a learner-readable failure if the label is not there."""
    try:
        return frame.loc[row, column]
    except (KeyError, TypeError):
        raise CheckFailed(
            f'`{what}` has no value at row {row!r}, column "{column}". Rows should be labelled with dates and '
            "columns with tickers."
        ) from None


def as_frame(value, what):
    if value is None:
        raise CheckFailed(f"`{what}` returned None. Does the function end with `return`?")
    if not isinstance(value, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned a {type(value).__name__}.")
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
            f"The columns of `{what}` should be the tickers in alphabetical order, starting "
            f"{list(expected.columns)[:4]}; they start {list(actual.columns)[:4]}."
        )
    if isinstance(expected.index, pd.DatetimeIndex) and not isinstance(actual.index, pd.DatetimeIndex):
        raise CheckFailed(
            f"The index of `{what}` should be a DatetimeIndex, but it is a {type(actual.index).__name__}. "
            "Convert the dates with `pd.to_datetime` before reshaping."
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


@check(
    "usd_closes: 783 business days by 60 companies, each close times its own currency's rate that day",
    concept="ds.pandas_reshape",
    feedback="Every close needs the rate for its listing currency on its own date. Attach the currency "
    "to each ticker, then the rate to each (date, currency) pair, and only then multiply. A share listed "
    "in US dollars has no rate in the file because its rate is 1.",
)
def closes(s):
    prices, fx, securities = inputs()
    what = "usd_closes(prices, fx, securities)"
    usd = as_frame(s.call("usd_closes", prices, fx, securities), what)
    same_frame(usd, reference_usd_wide(), what, hint=MISSING_SHARES)
    close(cell(usd, "2024-03-28", "ALD", what), 40.98, what=f'{what}.loc["2024-03-28", "ALD"]')


@check(
    "usd_monthly_returns: 35 month-end returns in US dollars, labelled with calendar month-ends",
    concept="ds.pandas_resample",
    feedback="Convert first, then take month-ends and returns exactly as in the pack: `resample(\"ME\")."
    "last()` on the dollar closes, then `pct_change(fill_method=None)` without its first row. Converting "
    "local returns with an average rate, or adding a currency return to a share return, gives a different "
    "number from the one the family experienced.",
)
def monthly_values(s):
    prices, fx, securities = inputs()
    monthly = as_frame(s.call("usd_monthly_returns", prices, fx, securities), "usd_monthly_returns(prices, fx, securities)")
    what = "usd_monthly_returns(prices, fx, securities)"
    for ticker, value in [("AMM", -0.16773344165690918), ("HLD", -0.2254388384185566), ("BWS", -0.19632514258534817)]:
        close(cell(monthly, "2024-03-31", ticker, what), value, what=f'{what}.loc["2024-03-31", "{ticker}"]')
    same_frame(monthly, reference_monthly(), what, hint=MISSING_SHARES)


@check(
    "A dollar return compounds the share's own return with the currency's",
    category="numerical",
    concept="fin.compounding",
    feedback="One plus the dollar return equals one plus the local return times one plus the currency's "
    "return against the dollar. If this fails while single values look plausible, the rate is being taken "
    "from the wrong date or the wrong currency somewhere in the table.",
)
def currency_identity(s):
    prices, fx, securities = inputs()
    monthly = as_frame(s.call("usd_monthly_returns", prices, fx, securities), "usd_monthly_returns(prices, fx, securities)")
    local = prices.set_index(["date", "ticker"])["close"].unstack()
    local_month = local.groupby(local.index.to_period("M")).last()
    rand = fx[fx["currency"] == "ZAR"].set_index("date")["usd_per_unit"]
    rand_month = rand.groupby(rand.index.to_period("M")).last()
    for ticker in ["DNP", "AMM"]:
        local_return = (local_month[ticker] / local_month[ticker].shift(1) - 1).iloc[1:].to_numpy()
        rand_return = (rand_month / rand_month.shift(1) - 1).iloc[1:].to_numpy()
        expected = (1 + local_return) * (1 + rand_return) - 1
        if ticker not in monthly.columns or len(monthly) != len(expected):
            raise CheckFailed(f"`usd_monthly_returns(prices, fx, securities)` should have 35 rows and a column for {ticker}.")
        got = monthly[ticker].to_numpy(dtype=float)
        worst = int(np.nanargmax(np.abs(got - expected)))
        close(got[worst], float(expected[worst]), what=f'usd_monthly_returns(prices, fx, securities)["{ticker}"].iloc[{worst}]')


@check(
    "calendar_year_returns: each year compounded from its months, indexed by the year",
    concept="ds.pandas_groupby",
    feedback="A year's return is the product of one plus each month's return, minus one: group the "
    "monthly growth factors by `monthly.index.year` and multiply. Adding the months ignores compounding. "
    "The index should be the year itself (2023, 2024, ...), not a date.",
)
def years(s):
    monthly = reference_monthly()
    yearly = as_frame(s.call("calendar_year_returns", monthly), "calendar_year_returns(monthly)")
    what = "calendar_year_returns(monthly)"
    if isinstance(yearly.index, pd.DatetimeIndex):
        raise CheckFailed(
            f"The index of `{what}` holds dates (the first is {label(yearly.index[0])}); it should hold the year "
            "itself as an integer: 2023, 2024, 2025, 2026. Group by `monthly.index.year`."
        )
    try:
        years_found = [int(year) for year in yearly.index]
    except (TypeError, ValueError):
        raise CheckFailed(f"The index of `{what}` should hold the years as integers: 2023, 2024, 2025, 2026.") from None
    expect.equal(years_found, [2023, 2024, 2025, 2026], what=f"list({what}.index)")
    expect.equal(list(yearly.columns), list(monthly.columns), what=f"list({what}.columns)")
    expected = {
        (2025, "DNP"): 0.14957238149499164,
        (2025, "HLD"): 1.4496038393233164,
        (2026, "QWL"): 0.43839645309590325,
        (2023, "AMM"): -0.04978464364138435,
        (2025, "ALD"): 0.11770906535488401,
    }
    positions = {int(year): row for row, year in enumerate(yearly.index)}
    for (year, ticker), value in expected.items():
        close(yearly.iloc[positions[year]][ticker], value, what=f'{what}.loc[{year}, "{ticker}"]')


@check(
    "The three tables passed in are left as they were",
    category="quality",
    concept="ds.pandas_index",
    feedback="Converting a `date` column, adding a currency or rate column, or sorting in place changes "
    "the caller's table. Work on copies, or on the new tables that `merge` and `pivot` return.",
)
def no_mutation(s):
    prices, fx, securities = inputs(parse_dates=False)
    before = [frame.copy(deep=True) for frame in (prices, fx, securities)]
    try:
        monthly = s.fn("usd_monthly_returns")(prices, fx, securities)
        s.fn("usd_closes")(prices, fx, securities)
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(f"`usd_monthly_returns(prices, fx, securities)` raised {type(error).__name__}: {error}") from None
    for name, frame, copy in zip(["prices", "fx", "securities"], (prices, fx, securities), before):
        expect.true(
            frame.equals(copy) and list(frame.columns) == list(copy.columns),
            f"After your functions ran, the `{name}` table passed in had changed. Camille's other reports read "
            "the same tables: leave them as you found them.",
        )
    if isinstance(monthly, pd.DataFrame):
        snapshot = monthly.copy(deep=True)
        s.fn("calendar_year_returns")(monthly)
        expect.true(monthly.equals(snapshot), "`calendar_year_returns(monthly)` changed the monthly table it was given.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.pandas_index",
    feedback="A hidden case passes the tables with their rows in a different order, their dates as text, "
    "and prices that cover fewer dates than the exchange rates. Line tables up by their labels (ticker, "
    "currency, date) through `merge`, `pivot` or index alignment, never by row position or `.values`, and "
    "convert every `date` column with `pd.to_datetime` before joining on it.",
)
def shuffled_text(s):
    wanted = ["AMM", "BWS", "DNP", "HLD", "QLN"]
    prices = table("prices.csv", parse_dates=False)
    keep = prices["ticker"].isin(wanted) & (prices["date"] >= "2024-06-03")
    prices = prices[keep].sample(frac=1.0, random_state=7).reset_index(drop=True)
    fx = table("fx_rates.csv", parse_dates=False).sample(frac=1.0, random_state=11).reset_index(drop=True)
    securities = table("securities.csv").sample(frac=1.0, random_state=3).reset_index(drop=True)
    monthly = s.call("usd_monthly_returns", prices, fx, securities)
    reference_prices = table("prices.csv")
    keep = reference_prices["ticker"].isin(wanted) & (reference_prices["date"] >= "2024-06-03")
    expected = reference_monthly(reference_prices[keep])
    same_frame(monthly, expected, "usd_monthly_returns(...) on reordered tables")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.pandas_groupby",
    feedback="A hidden case has a share with one month's return missing. pandas' `prod` and `sum` skip "
    "missing values without a word, so the year comes out as the product of the months that remain and "
    "looks like a complete figure. The specification asks for NaN in that year and only that year: find "
    "the years with a missing month (`isna`, grouped by year) and blank them.",
)
def missing_month(s):
    index = pd.date_range("2024-12-31", "2026-02-28", freq="ME", name="date")
    values = {
        "STEADY": [0.01] * len(index),
        "GAP": [0.02, 0.02, 0.02, np.nan] + [0.01] * (len(index) - 4),
    }
    monthly = pd.DataFrame(values, index=index)
    yearly = as_frame(s.call("calendar_year_returns", monthly), "calendar_year_returns(monthly)")
    expected = pd.DataFrame(
        {"STEADY": [0.01, 1.01**12 - 1, 1.01**2 - 1], "GAP": [0.02, np.nan, 1.01**2 - 1]},
        index=[2024, 2025, 2026],
    )
    try:
        found = [int(year) for year in yearly.index]
    except (TypeError, ValueError):
        found = None
    if found != [2024, 2025, 2026]:
        raise CheckFailed("`calendar_year_returns(monthly)` should have one row per calendar year, indexed by the year.")
    yearly = yearly.copy()
    yearly.index = [2024, 2025, 2026]
    same_frame(yearly, expected, "calendar_year_returns(monthly) for a share with a missing month")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.pandas_reshape",
    feedback="A hidden case uses only shares listed in US dollars. There are no USD rows in the exchange-"
    "rate file, so an inner join, or a lookup that expects a rate for every currency, loses or breaks "
    "these shares. Their rate is 1, and their dollar returns are their own returns.",
)
def dollar_only(s):
    wanted = ["ALD", "PNF", "QLN", "VRC"]
    prices = table("prices.csv")
    prices = prices[prices["ticker"].isin(wanted)].reset_index(drop=True)
    monthly = s.call("usd_monthly_returns", prices, table("fx_rates.csv"), table("securities.csv"))
    local = prices.set_index(["date", "ticker"])["close"].unstack()
    month_end = local.groupby(local.index.to_period("M")).last()
    month_end.index = month_end.index.to_timestamp(how="end").normalize()
    month_end.index.name = "date"
    same_frame(monthly, (month_end / month_end.shift(1) - 1).iloc[1:], "usd_monthly_returns(...) for dollar shares")

import csv
import datetime as dt
import math
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

from qcheck import CheckFailed, check, expect, short

FOLDER = "delivery"
LONDON_SHARES, JOHANNESBURG_SHARES = 24_000, 60_000
COLUMNS = ["sent", "correct", "difference"]

IN_FORCE = (
    "Each statement date needs each exchange's close in force: that day's close or, if the exchange was "
    "shut, its last close before. `reindex(statement_dates, method=\"ffill\")` does exactly that. A plain "
    "`reindex` leaves NaN on holidays; aligning the two price files with each other first loses the "
    "statement calendar."
)


# ---- independent reference: pyarrow and csv, dicts keyed by ISO date text -------------------------
def read_parquet_closes(path):
    return {row["date"].isoformat(): float(row["close"]) for row in pq.read_table(path).to_pylist()}


def read_column(path, date_column, column):
    with open(path, encoding="utf-8", newline="") as handle:
        return {row[date_column]: float(row[column]) for row in csv.DictReader(handle)}


def last_on_or_before(prices, date):
    earlier = [d for d in sorted(prices) if d <= date]
    return prices[earlier[-1]] if earlier else math.nan


def reference(folder, london_shares, johannesburg_shares):
    folder = Path(folder)
    london = read_parquet_closes(folder / "amberley_london.parquet")
    johannesburg = read_column(folder / "amberley_johannesburg.csv", "date", "close")
    rates = read_column(folder / "zar_per_gbp.csv", "date", "zar_per_gbp")
    sent = read_column(folder / "sent_statements.csv", "statement_date", "value_zar")
    rows = {}
    for date, value in sent.items():
        correct = (
            last_on_or_before(london, date) * london_shares * rates[date]
            + last_on_or_before(johannesburg, date) * johannesburg_shares
        )
        if abs(value - correct) >= 0.01:
            rows[date] = (value, correct, value - correct)
    return rows


def day(label):
    return pd.Timestamp(label).strftime("%Y-%m-%d")


def run(s, folder, london_shares, johannesburg_shares, what):
    result = s.call("audit", folder, london_shares, johannesburg_shares)
    if result is None:
        raise CheckFailed(f"`{what}` returned None. Does the function end with `return`?")
    if not isinstance(result, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(result)} ({type(result).__name__}).")
    if list(result.columns) != COLUMNS:
        raise CheckFailed(f"The columns of `{what}` should be {COLUMNS}, in that order; they are {list(result.columns)}.")
    if len(result) and not isinstance(result.index, pd.DatetimeIndex):
        raise CheckFailed(
            f"`{what}` should be indexed by the statement dates as a DatetimeIndex, but its index is a "
            f"{type(result.index).__name__} starting {short(list(result.index[:2]))}."
        )
    return result


def expect_rows(result, expected, what, values=True):
    got = [day(d) for d in result.index]
    want = list(expected)
    if got != want:
        extra = [d for d in got if d not in expected]
        missing = [d for d in want if d not in set(got)]
        parts = []
        if extra:
            parts.append(f"{len(extra)} statement(s) listed that are right or were never sent, starting {extra[:3]}")
        if missing:
            parts.append(f"{len(missing)} wrong statement(s) missing, starting {missing[:3]}")
        if not parts:
            parts.append("the rows are not in statement-date order")
        raise CheckFailed(f"`{what}` should list {len(want)} wrong statements; " + "; ".join(parts) + ".")
    if not values:
        return
    for position, date in enumerate(want):
        sent, correct, difference = expected[date]
        for column, value in zip(COLUMNS, (sent, correct, difference)):
            actual = result[column].iloc[position]
            if pd.isna(actual):
                raise CheckFailed(f'`{what}.loc["{date}", "{column}"]` is NaN; it should be {value:,.2f}.')
            expect.close(float(actual), value, tol=1e-6, rel=1e-9, what=f'{what}.loc["{date}", "{column}"]')


def write_delivery(folder, london, johannesburg, rates, sent):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        {"date": [dt.date.fromisoformat(d) for d in london], "close": list(london.values())}
    ).to_parquet(folder / "amberley_london.parquet", index=False)
    for name, column, values, date_column in [
        ("amberley_johannesburg.csv", "close", johannesburg, "date"),
        ("zar_per_gbp.csv", "zar_per_gbp", rates, "date"),
        ("sent_statements.csv", "value_zar", sent, "statement_date"),
    ]:
        lines = [f"{date_column},{column}"] + [f"{d},{v}" for d, v in values.items()]
        (folder / name).write_text("\n".join(lines) + "\n", encoding="utf-8")


def spreadsheet(london, johannesburg, rates, london_shares, johannesburg_shares):
    """What the spreadsheet did: pair rows by position, look the rate up by the London date, round to the cent."""
    sent = {}
    for (date, l_close), j_close in zip(london.items(), johannesburg.values()):
        sent[date] = round(l_close * london_shares * rates[date] + j_close * johannesburg_shares, 2)
    return sent


# ---- checks -----------------------------------------------------------------------------------------
@check(
    "audit returns a DataFrame of sent, correct and difference, indexed by statement date",
    concept="ds.pandas_dataframe",
    feedback="Build the result as `pd.DataFrame({\"sent\": ..., \"correct\": ..., \"difference\": ...})` from "
    "three Series that share the statement dates as their index, then keep the wrong rows with a boolean "
    "mask in `.loc`.",
)
def shape(s):
    what = 'audit("delivery", 24_000, 60_000)'
    result = run(s, FOLDER, LONDON_SHARES, JOHANNESBURG_SHARES, what)
    expect.true(len(result) > 0, f"`{what}` is empty, but the spreadsheet sent many wrong statements.")
    expect.true(
        all(str(result[c].dtype) == "float64" for c in COLUMNS),
        f"Every column of `{what}` should hold floats; the dtypes are {dict(result.dtypes.astype(str))}.",
    )


@check(
    "audit lists exactly the wrong statements, in date order",
    concept="ds.pandas_index",
    feedback=IN_FORCE + " A statement whose correct value comes out as NaN is never listed, because every "
    "comparison with NaN is False: make sure no correct value is NaN.",
)
def which_statements(s):
    what = 'audit("delivery", 24_000, 60_000)'
    result = run(s, FOLDER, LONDON_SHARES, JOHANNESBURG_SHARES, what)
    expect_rows(result, reference(FOLDER, LONDON_SHARES, JOHANNESBURG_SHARES), what, values=False)


@check(
    "audit: the sent value, the correct value and the difference for each",
    category="numerical",
    concept="ds.pandas_series",
    feedback="The correct value is London close in force x London shares x the statement date's rate, plus "
    "Johannesburg close in force x Johannesburg shares; the difference is sent minus correct. If only the "
    "values are off, look at whether the rate was taken by date.",
)
def values(s):
    what = 'audit("delivery", 24_000, 60_000)'
    result = run(s, FOLDER, LONDON_SHARES, JOHANNESBURG_SHARES, what)
    expect_rows(result, reference(FOLDER, LONDON_SHARES, JOHANNESBURG_SHARES), what)


@check(
    "A statement dated on Johannesburg's holiday is checked against Johannesburg's last close",
    category="edge",
    concept="ds.pandas_index",
    feedback=IN_FORCE,
)
def holiday_statements(s):
    what = 'audit("delivery", 24_000, 60_000)'
    result = run(s, FOLDER, LONDON_SHARES, JOHANNESBURG_SHARES, what)
    expected = reference(FOLDER, LONDON_SHARES, JOHANNESBURG_SHARES)
    got = [day(d) for d in result.index]
    for date in ["2026-04-27", "2026-06-16", "2026-08-10"]:
        expect.true(date in got, f"`{what}` does not list the statement of {date}, a day Johannesburg was shut, and it was wrong.")
        position = got.index(date)
        actual = result["correct"].iloc[position]
        expect.true(
            not pd.isna(actual),
            f'`{what}.loc["{date}", "correct"]` is NaN. Johannesburg was shut that day; its last close is the price in force.',
        )
        expect.close(float(actual), expected[date][1], tol=1e-6, rel=1e-9, what=f'{what}.loc["{date}", "correct"]')


@check(
    "audit leaves the delivery exactly as it was",
    category="quality",
    concept="py.pathlib",
    feedback="Read the files and build new objects from them. The delivery is the firm's record of what "
    "the family was sent; nothing in it should be written to.",
)
def evidence_untouched(s):
    paths = sorted(Path(FOLDER).glob("*"))
    before = {path.name: path.read_bytes() for path in paths}
    run(s, FOLDER, LONDON_SHARES, JOHANNESBURG_SHARES, 'audit("delivery", 24_000, 60_000)')
    after = {path.name: path.read_bytes() for path in sorted(Path(FOLDER).glob("*"))}
    expect.equal(sorted(after), sorted(before), what="the files in delivery after audit has run")
    for name in before:
        expect.true(after[name] == before[name], f"`{name}` was changed by `audit`. The delivery is the record of what was sent.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.pandas_dataframe",
    feedback="A hidden delivery comes from a period in which the two exchanges kept the same holidays, so "
    "the spreadsheet was right every day. The answer is an empty DataFrame that still has the three "
    "columns, not None, not an error, and not a list of rows that differ by less than a cent.",
)
def nothing_wrong(s):
    weekdays = [day(d) for d in pd.bdate_range("2026-07-01", "2026-07-21")]
    london = {d: round(13.1 + 0.017 * i, 3) for i, d in enumerate(weekdays)}
    johannesburg = {d: round(266.4 - 0.37 * i, 2) for i, d in enumerate(weekdays)}
    rates = {d: round(20.1 + 0.0031 * i, 4) for i, d in enumerate(weekdays)}
    write_delivery("hidden_july", london, johannesburg, rates, spreadsheet(london, johannesburg, rates, 9_000, 30_000))
    result = run(s, "hidden_july", 9_000, 30_000, "audit(...)")
    expect.equal(len(result), 0, what="the number of statements listed")


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="ds.pandas_index",
    feedback="A hidden delivery covers another period, with other holidays on each exchange, rates that "
    "begin before the first statement, statements on days one exchange was shut, and rows that the "
    "spreadsheet happened to get right after the calendars came back in step. Each statement date takes "
    "each exchange's close in force and that date's rate; only differences of a cent or more are listed.",
)
def other_period(s):
    weekdays = [day(d) for d in pd.bdate_range("2026-12-01", "2026-12-31")]
    london_days = [d for d in weekdays if d not in ("2026-12-25", "2026-12-28")]
    johannesburg_days = [d for d in weekdays if d not in ("2026-12-16", "2026-12-25")]
    london = {d: round(11.2 + 0.019 * i + (0.05 if i % 3 == 0 else 0.0), 3) for i, d in enumerate(london_days)}
    johannesburg = {d: round(247.0 + 1.13 * i - (2.0 if i % 4 == 0 else 0.0), 2) for i, d in enumerate(johannesburg_days)}
    rates = {day(d): round(22.4 + 0.009 * i, 4) for i, d in enumerate(pd.bdate_range("2026-11-25", "2027-01-08"))}
    sent = spreadsheet(london, johannesburg, rates, 7_500, 21_000)
    # An ad-hoc statement on a London bank holiday, keyed by hand and R500 too high.
    by_hand = london["2026-12-24"] * 7_500 * rates["2026-12-28"] + johannesburg["2026-12-28"] * 21_000
    sent["2026-12-28"] = round(by_hand + 500.0, 2)
    sent = dict(sorted(sent.items()))
    write_delivery("hidden_december", london, johannesburg, rates, sent)
    expected = reference("hidden_december", 7_500, 21_000)
    expect.true(0 < len(expected) < len(sent), "internal: the hidden case must have both right and wrong statements")
    result = run(s, "hidden_december", 7_500, 21_000, "audit(...)")
    expect_rows(result, expected, "audit(...)")

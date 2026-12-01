import pandas as pd

from qcheck import check, expect

SHARED_DAYS = 59
ALL_DAYS = 63


def _frame(s):
    frame = s.var("side_by_side")
    expect.true(isinstance(frame, pd.DataFrame), "`side_by_side` should still be a DataFrame")
    return frame


@check("the price files are read with the dates as the index")
def e1(s):
    frame = _frame(s)
    expect.true(isinstance(frame.index, pd.DatetimeIndex), "read both files with `index_col=\"date\"` and `parse_dates=[\"date\"]`")
    expect.true(len(frame) == ALL_DAYS, "build `side_by_side` from the two `close` Series, indexed by date")


@check("the dates London traded and Johannesburg did not")
def e2(s):
    only = s.var("only_london")
    dates = [str(pd.Timestamp(item).date()) for item in list(only)]
    expect.true(dates == ["2026-04-27", "2026-05-01"], "`only_london` should be `london.index.difference(johannesburg.index)`")


@check("the shared days chosen on purpose")
def e3(s):
    frame = _frame(s)
    expect.true(
        isinstance(frame.index, pd.DatetimeIndex) and len(frame) == SHARED_DAYS and int(frame.isna().sum().sum()) == 0,
        "align the two Series with `join=\"inner\"` and build `side_by_side` from the results",
    )


@check("a Parquet round trip keeps the dates")
def e4(s):
    back = s.var("back")
    expect.true(isinstance(back, pd.DataFrame), "read the Parquet file back into `back` with `pd.read_parquet`")
    expect.true(isinstance(back.index, pd.DatetimeIndex) or "datetime64" in str(back.index.dtype), "`back` should be the table read back from Parquet")

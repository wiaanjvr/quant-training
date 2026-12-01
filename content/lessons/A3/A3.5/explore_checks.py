import math

import pandas as pd

from qcheck import check, expect


@check("pivot refused a duplicated (date, ticker) pair")
def e1(s):
    error = s.error or {}
    expect.true(
        error.get("type") == "ValueError" and "duplicate" in str(error.get("message", "")).lower(),
        "add a resent row before the pivot and run, so that `pivot` raises its ValueError",
    )


@check("summed holds the added-up daily returns")
def e2(s):
    summed = s.var("summed")
    expect.true(
        isinstance(summed, (pd.DataFrame, pd.Series)) and isinstance(summed.index, pd.DatetimeIndex),
        "`summed` should be `daily.resample(\"ME\").sum()`",
    )
    monthly = s.var("monthly")
    if isinstance(summed, pd.DataFrame) and "ALD" in summed.columns and "ALD" in monthly.columns:
        common = summed.index.intersection(monthly.index)
        expect.true(len(common) > 0, "`summed` should cover the same months as `monthly`")


@check("a missing month-end price became a 0.0 return")
def e3(s):
    monthly = s.var("monthly")
    try:
        value = float(monthly.loc["2024-03-31", "ALD"])
    except Exception:  # noqa: BLE001
        value = math.nan
    expect.true(value == 0.0, "blank ALD's March 2024 month-end and compute `monthly` without `fill_method=None`")


@check("the window was lengthened")
def e4(s):
    window = s.var("window")
    vol = s.var("vol")
    expect.true(isinstance(window, int) and window >= 63, "set `window` to 252")
    expect.true(int(vol["ALD"].isna().sum()) == window - 1, "run the volatility line with the new window")

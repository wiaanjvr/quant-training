import pandas as pd

from qcheck import check, expect

HOLDINGS = 607
EXPLODED = 221_589
USD_HOLDINGS = 324


def _frame(s, name):
    value = s.var(name)
    expect.true(isinstance(value, pd.DataFrame), f"`{name}` should be a DataFrame")
    return value


@check("the rates joined on currency alone")
def e1(s):
    expect.true(len(_frame(s, "with_rates")) == EXPLODED, "set `with_rates = book.merge(fx_rates, on=\"currency\")`")


@check("validate caught the many-to-many join")
def e2(s):
    expect.true(s.error is not None and s.error.get("type") == "MergeError", "add `validate=\"many_to_one\"` to the merge with `fx_rates`")


@check("rates cut to one date, joined with an indicator")
def e3(s):
    frame = _frame(s, "with_rates")
    expect.true(len(frame) == HOLDINGS and "_merge" in frame.columns, "merge `book` with one date's rates, `how=\"left\"`, `indicator=True`")
    expect.true(int((frame["_merge"] == "left_only").sum()) in (0, USD_HOLDINGS), "the indicator should mark the US-dollar holdings")


@check("totals by currency")
def e4(s):
    totals = s.var("by_currency")
    expect.true(isinstance(totals, pd.Series) and len(totals) == 4, "group `book` by `currency` and sum `market_value`")

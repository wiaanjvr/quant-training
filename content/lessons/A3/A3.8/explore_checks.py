import re

import pandas as pd
from qcheck import check, expect


def raised(s, kind):
    return bool(s.error) and s.error.get("type") == kind


@check("a KeyError provoked and read")
def e1(s):
    expect.true(raised(s, "KeyError"), "change `values=\"close\"` to `values=\"Close\"` in `to_wide` and run")


@check("the tiny table compared with ==")
def e2(s):
    naive = re.search(r"==\s*expected", s.source) is not None
    expect.true(naive and raised(s, "AssertionError"), "replace the assert_frame_equal line with the `==` version and run")


@check("Northgate adjusted for its split before the returns are computed")
def e3(s):
    returns = s.var("returns")
    expect.true(isinstance(returns, pd.DataFrame) and "NGB" in returns.columns, "`returns` should still be the table of daily returns")
    try:
        value = float(returns.loc["2026-05-18", "NGB"])
    except (KeyError, TypeError, ValueError):
        value = float("nan")
    expect.true(abs(value - (218.20 / 218.57 - 1)) < 1e-6, "call `adjust_split` on `closes` before `daily_returns`")


@check("the frequency trap met and passed")
def e4(s):
    expected = s.var("expected")
    labelled = isinstance(expected, pd.DataFrame) and getattr(expected.index, "freq", None) is not None
    expect.true(labelled and "check_freq=False" in s.source.replace(" ", "") and not s.error,
                "build `expected` on `pd.date_range(...)` and pass `check_freq=False`")

import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

_funds = pd.read_csv("fund_prices.csv", parse_dates=["date"])
KGLD = _funds[_funds["fund_id"] == "KGLD"].set_index("date")["nav"]


def reference_weeks(nav):
    """Week by week with a dictionary: each date's log return added to the Friday that ends its week."""
    out = {}
    values = list(nav.items())
    for (d0, p0), (d1, p1) in zip(values[:-1], values[1:]):
        friday = d1 + pd.Timedelta(days=(4 - d1.weekday()) % 7)
        out[friday] = out.get(friday, 0.0) + math.log(p1 / p0)
    return out


@check("KGLD's weekly log returns", concept="port.log_returns",
       feedback="A week's log return is the sum of its days' log returns, labelled with the Friday that ends the week.")
def kgld_weeks(s):
    got = s.call("weekly_log_returns", KGLD)
    ref = reference_weeks(KGLD)
    expect.true(isinstance(got, pd.Series), f"`weekly_log_returns(kgld)` should return a Series, but it returned {short(got)}.")
    expect.true(list(pd.to_datetime(got.index)) == sorted(ref),
                f"There should be {len(ref)} weeks, each indexed by its Friday; there are {len(got)}, starting "
                f"{short(list(got.index)[:2])}.")
    expect.seq_close(got.to_numpy(), [ref[k] for k in sorted(ref)], tol=1e-12, what="weekly_log_returns(kgld)")


@check("The weeks add up to the whole period", category="numerical", concept="port.log_returns",
       feedback="However the days are grouped, their log returns sum to ln(last / first).")
def adds_up(s):
    got = s.call("weekly_log_returns", KGLD)
    expect.close(float(np.sum(got)), math.log(KGLD.iloc[-1] / KGLD.iloc[0]), tol=1e-10, what="weekly_log_returns(kgld).sum()")


@check("A series starting mid-week and ending on a Tuesday", category="edge", concept="port.log_returns",
       feedback="A part week at either end still ends on (and is labelled with) its Friday, even if the data stops before it.")
def part_weeks(s):
    nav = KGLD.loc["2025-03-05":"2025-04-15"]
    got = s.call("weekly_log_returns", nav)
    ref = reference_weeks(nav)
    expect.seq_close(np.asarray(got, dtype=float), [ref[k] for k in sorted(ref)], tol=1e-12, what="weekly_log_returns(part)")


@check("KGLD's annual compound return", concept="port.arithmetic_geometric",
       feedback="(last / first) to the power 252 / n, less one, with n the number of daily returns (one fewer than NAVs).")
def annual(s):
    expect.close(s.call("annual_compound", KGLD), (KGLD.iloc[-1] / KGLD.iloc[0]) ** (252 / (len(KGLD) - 1)) - 1,
                 kind="closed_form", what="annual_compound(kgld)")

import numpy as np
import pandas as pd

from qcheck import check, expect


def series():
    dates = pd.date_range("2031-01-31", periods=4, freq="ME")
    return (
        pd.Series([0.02, -0.01, 0.03, 0.01], index=dates),
        pd.Series([0.015, -0.012, 0.026, 0.012], index=dates),
        pd.Series([0.20, 0.30, 0.10, 0.40], index=dates),
        pd.Series([0.08, 0.07, 0.09, 0.06], index=dates),
    )


@check(
    "The same 25-basis-point rule is paid by both books",
    concept="qr.net_of_cost",
    feedback="Net each gross return by its own turnover times cost_bps / 10,000, then subtract benchmark net from portfolio net.",
)
def regular(s):
    p, b, pt, bt = series()
    got = s.call("costed_active", p, b, pt, bt)
    expected = p - pt * 0.0025 - (b - bt * 0.0025)
    expect.seq_close(got.to_numpy(float), expected.to_numpy(float), tol=1e-12, what="active net")


@check(
    "A different cost is not hard-coded",
    category="edge",
    concept="qr.net_of_cost",
    feedback="Use the supplied basis points on every monthly turnover value.",
)
def other_cost(s):
    p, b, pt, bt = series()
    got = s.call("costed_active", p, b, pt, bt, 7.5)
    expected = p - pt * 0.00075 - (b - bt * 0.00075)
    expect.seq_close(got.to_numpy(float), expected.to_numpy(float), tol=1e-12, what="7.5-bp active")


@check(
    "Misaligned dates and reverse row order use the common intersection",
    category="edge",
    concept="qr.net_of_cost",
    feedback="Join by date, drop dates missing any of the four values and return the common dates in ascending order.",
)
def alignment(s):
    p, b, pt, bt = series()
    got = s.call(
        "costed_active",
        p.iloc[::-1],
        b.iloc[:-1],
        pt.iloc[1:],
        bt.iloc[::-1],
        12.0,
    )
    dates = p.index[1:3]
    expected = p.loc[dates] - pt.loc[dates] * 0.0012 - (
        b.loc[dates] - bt.loc[dates] * 0.0012
    )
    expect.true(list(got.index) == list(dates), "Only the two common dates should remain.")
    expect.seq_close(got.to_numpy(), expected.to_numpy(), tol=1e-12, what="aligned active")


@check(
    "Negative costs are refused",
    category="edge",
    concept="qr.cost_models",
    feedback="A negative basis-point charge is not a transaction-cost assumption; raise ValueError.",
)
def negative(s):
    p, b, pt, bt = series()
    expect.raises(ValueError, s.fn("costed_active"), p, b, pt, bt, -1.0)


@check(
    "The caller's four Series are unchanged",
    category="quality",
    concept="qr.net_of_cost",
    feedback="Align by concatenating copies; do not subtract a cost column into any input Series.",
)
def mutation(s):
    args = [x.copy() for x in series()]
    s.expect_no_mutation("costed_active", *args)


@check(
    "Hidden check: a flat zero-cost result is the gross active return",
    hidden=True,
    category="correctness",
    concept="qr.net_of_cost",
    feedback="At zero basis points turnover should not move either gross return.",
)
def zero(s):
    p, b, pt, bt = series()
    got = s.call("costed_active", p, b, pt, bt, 0.0)
    expect.seq_close(got.to_numpy(), (p - b).to_numpy(), tol=1e-12, what="zero-cost active")

import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

VALUES = pd.Series({"Garrowby Bank": 1_800_000.0, "Lowther Offices": 650_000.0, "Tarn Steel": 400_000.0, "Gilt ETF": 900_000.0})
QTY = pd.Series({"Garrowby Bank": 166_000, "Lowther Offices": 77_600, "Tarn Steel": 45_300, "Gilt ETF": 9_000})
ADV = pd.Series({"Garrowby Bank": 7_150_000.0, "Lowther Offices": 31_040.0, "Tarn Steel": 18_120.0, "Gilt ETF": 250_000.0})


def ref_days(q, a, p=0.2):
    return {k: math.ceil(q[k] / (p * a[k])) for k in q.index}


@check("Days to sell, by holding", concept="risk.liquidity_horizon",
       feedback="At most participation x ADV a day, and a partial day is a whole one: ceil(q / (0.2 ADV)).")
def days(s):
    got = s.call("days_to_sell", QTY, ADV)
    for k, d in ref_days(QTY, ADV).items():
        expect.equal(int(got[k]), d, what=f"days_to_sell(quantities, advs)[{k!r}]")


@check("Cash within a week", concept="risk.liquidity_horizon",
       feedback="Within D days a holding has sold min(1, D / d) of its value; divide the sum by the total value.")
def week(s):
    d = ref_days(QTY, ADV)
    for horizon in (5, 1):
        expected = sum(VALUES[k] * min(1.0, horizon / d[k]) for k in VALUES.index) / VALUES.sum()
        expect.close(float(s.call("cash_within", VALUES, QTY, ADV, horizon)), expected, rel=1e-12,
                     what=f"cash_within(values, quantities, advs, {horizon})")


@check("How many holdings it really is", category="edge", concept="risk.concentration",
       feedback="Weights over the total, squared and summed; the effective number is one over that. Equal values give the count.")
def effective(s):
    w = VALUES / VALUES.sum()
    expect.close(float(s.call("effective_number", VALUES)), 1 / float((w ** 2).sum()), rel=1e-12, what="effective_number(values)")
    expect.close(float(s.call("effective_number", pd.Series([5.0, 5.0, 5.0]))), 3.0, rel=1e-12, what="effective_number(three equal)")

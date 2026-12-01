from decimal import Decimal, getcontext

import numpy as np

from qcheck import check, expect

getcontext().prec = 60
QUOTES = {"Halden Bank": (0.0720, 365), "Corbridge & Co": (0.0725, 4), "Severn Private": (0.0715, np.inf)}


def exact(rate, m):
    if np.isinf(m):
        return float(Decimal(rate).exp() - 1)
    return float(((1 + Decimal(rate) / m).ln() * m).exp() - 1)


@check("Quarterly and daily compounding", concept="calc.exp_log",
       feedback="A rate compounded m times a year grows a balance by (1 + rate/m) to the m over the year; the "
       "effective annual rate is that growth minus one.")
def finite(s):
    for rate, m in [(0.0725, 4), (0.0720, 365), (0.05, 1), (0.06, 12)]:
        expect.close(s.call("effective_annual_rate", rate, m), exact(rate, m), kind="closed_form",
                     what=f"effective_annual_rate({rate}, {m})")


@check("Continuous compounding is the limit", concept="calc.limits",
       feedback="As m grows without bound, (1 + rate/m) to the m tends to e to the rate, so continuous compounding "
       "gives e to the rate minus one. `np.inf` cannot be used as a number of periods: treat it as the limit.")
def continuous(s):
    for rate in (0.0715, 0.03, -0.01):
        expect.close(s.call("effective_annual_rate", rate, np.inf), exact(rate, np.inf), kind="closed_form",
                     what=f"effective_annual_rate({rate}, np.inf)")


@check("Huge frequencies approach the limit without losing digits", category="numerical", concept="calc.exp_log",
       feedback="For a very large m, 1 + rate/m rounds towards exactly 1 and the growth is lost. Compute the "
       "logarithm with `np.log1p` and subtract the one with `np.expm1`.")
def huge(s):
    for m in (31_536_000, 10**12, 10**17):
        expect.close(s.call("effective_annual_rate", 0.0715, m), exact(0.0715, m), kind="closed_form",
                     what=f"effective_annual_rate(0.0715, {m:_})")


@check("The cheapest of the three quotes", concept="calc.exp_log",
       feedback="Compare the quotes on one scale: the effective annual rate. The lowest quoted number is not "
       "necessarily the lowest cost once compounding is counted.")
def cheapest_quote(s):
    expect.equal(s.call("cheapest", QUOTES), "Severn Private", what="cheapest(QUOTES)")
    other = {"A": (0.0600, 12), "B": (0.0605, 1), "C": (0.0598, 365)}
    best = min(other, key=lambda k: exact(*other[k]))
    expect.equal(s.call("cheapest", other), best, what="cheapest({'A': (0.06, 12), 'B': (0.0605, 1), 'C': (0.0598, 365)})")

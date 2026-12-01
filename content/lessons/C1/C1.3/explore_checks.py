import math

from qcheck import check, expect

BIDS = [(164.80, 120), (164.65, 150), (164.50, 200), (164.30, 180), (164.10, 250),
        (163.90, 300), (163.60, 220), (163.30, 350), (162.90, 280), (162.40, 400)]
MID = (164.80 + 165.00) / 2


def walked(quantity):
    filled, value = 0, 0.0
    for price, available in BIDS:
        take = min(available, quantity - filled)
        filled += take
        value += take * price
    return filled, value / filled


@check("the spread as whole ticks")
def e1(s):
    ticks = s.var("spread_ticks")
    expect.true(isinstance(ticks, int) and not isinstance(ticks, bool), "`spread_ticks` should be a whole number (an int).")
    expect.equal(ticks, 20, what="spread_ticks")


@check("a thousand shares down the book")
def e2(s):
    expect.equal(s.var("quantity"), 1000, what="quantity")
    _, average = walked(1000)
    expect.close(s.var("average"), average, tol=1e-9, what="average")
    expect.close(s.var("shortfall_bps"), (MID - average) / MID * 10_000, tol=1e-6, what="shortfall_bps")


@check("more than the book can take")
def e3(s):
    expect.equal(s.var("quantity"), 39_700, what="quantity")
    expect.equal(s.var("unfilled"), 39_700 - 2_450, what="unfilled")


@check("the model and the patient plan")
def e4(s):
    expect.close(s.var("model_bps"), 1.0 * 0.022 * math.sqrt(39_700 / 4_389.2) * 10_000, tol=1e-6, what="model_bps")
    expect.equal(s.var("days_needed"), 46, what="days_needed")

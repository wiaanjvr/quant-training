import pandas as pd

from qcheck import check, expect

_CURVES = {}


def curves():
    if "c" not in _CURVES:
        _CURVES["c"] = pd.read_csv("yield_curves.csv")
    return _CURVES["c"].copy()


def quoted(currency, date, tenor):
    c = curves()
    return float(c[(c.date == date) & (c.currency == currency) & (c.tenor == tenor)]["yield"].iloc[0])


def effective(y, f):
    """Independent route: compound period by period."""
    growth = 1.0
    for _ in range(f):
        growth *= 1 + y / f
    return growth - 1


@check(
    "annual_effective: the rand 10-year par yield",
    concept="val.cost_of_equity",
    feedback="A semi-annual yield pays half the quoted rate twice a year, and the second half-year earns interest "
    "on the first: (1 + y / 2) squared, minus one.",
)
def effective_semi(s):
    s.expect_call("annual_effective", 0.09186, 2, returns=effective(0.09186, 2), rel=1e-12)


@check("annual_effective: one period a year changes nothing", category="edge", concept="fin.compounding")
def effective_annual(s):
    s.expect_call("annual_effective", 0.03176, 1, returns=0.03176, rel=1e-12)


@check(
    "risk_free_rate: rand 10-year on 30 October 2026",
    concept="val.cost_of_equity",
    feedback="Select the one row whose date, currency and tenor all match, take its `yield`, and convert it to "
    "an annual effective rate with two coupons a year.",
)
def zar_10y(s):
    expected = effective(quoted("ZAR", "2026-10-30", "10Y"), 2)
    got = s.call("risk_free_rate", curves(), "ZAR", "2026-10-30")
    expect.close(got, expected, kind="rate", what='risk_free_rate(curves, "ZAR", "2026-10-30")')


@check(
    "risk_free_rate: euro yields compound once a year",
    category="edge",
    concept="val.currency_consistency",
    feedback="Euro government par yields carry annual coupons, so the quoted yield already is the annual "
    "effective rate. Choose the number of coupons from the currency.",
)
def eur_10y(s):
    got = s.call("risk_free_rate", curves(), "EUR", "2026-10-30")
    expect.close(got, quoted("EUR", "2026-10-30", "10Y"), kind="rate", what='risk_free_rate(curves, "EUR", "2026-10-30")')


@check("risk_free_rate: another date and tenor", concept="val.cost_of_equity")
def usd_2y(s):
    expected = effective(quoted("USD", "2025-06-16", "2Y"), 2)
    got = s.call("risk_free_rate", curves(), "USD", "2025-06-16", "2Y")
    expect.close(got, expected, kind="rate", what='risk_free_rate(curves, "USD", "2025-06-16", "2Y")')


@check(
    "Money-market tenors and missing rows raise ValueError",
    category="edge",
    concept="val.cost_of_equity",
    feedback="3M and 6M yields are simple interest on a day count, not par yields, so the conversion would give a "
    "wrong number without complaint. A date with no row (a weekend, for example) must also stop the calculation "
    "rather than return something.",
)
def refusals(s):
    fn = s.fn("risk_free_rate")
    expect.raises(ValueError, fn, curves(), "USD", "2026-10-30", "3M", what='risk_free_rate(curves, "USD", "2026-10-30", "3M")')
    expect.raises(ValueError, fn, curves(), "ZAR", "2026-10-31", what='risk_free_rate(curves, "ZAR", "2026-10-31")  # a Saturday')


@check("risk_free_rate does not change the table", category="quality", concept="val.cost_of_equity")
def no_mutation(s):
    s.expect_no_mutation("risk_free_rate", curves(), "GBP", "2026-10-30")


@check(
    "cost_of_equity: Yarrow in rand",
    concept="val.cost_of_equity",
    feedback="CAPM adds beta times the premium to the risk-free rate. Beta scales the premium only.",
)
def yarrow(s):
    r_f = effective(quoted("ZAR", "2026-10-30", "10Y"), 2)
    s.expect_call("cost_of_equity", r_f, 0.56, returns=r_f + 0.56 * 0.05, rel=1e-12)
    s.expect_call("cost_of_equity", r_f, 0.56, 0.06, returns=r_f + 0.56 * 0.06, rel=1e-12)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="val.currency_consistency",
    feedback="A hidden case asks for a long sterling tenor on an older date, and another for a currency the table "
    "does not hold. The coupon frequency follows the currency for every tenor of a year or more, and an unknown "
    "currency is a missing row like any other.",
)
def hidden_rows(s):
    got = s.call("risk_free_rate", curves(), "GBP", "2024-02-29", "30Y")
    expect.close(got, effective(quoted("GBP", "2024-02-29", "30Y"), 2), kind="rate", what="risk_free_rate on a hidden row")
    expect.raises(ValueError, s.fn("risk_free_rate"), curves(), "CHF", "2026-10-30", what="risk_free_rate for a currency with no rows")

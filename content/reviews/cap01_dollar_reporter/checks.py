import math

from qcheck import check, expect

RATES = {"GBP": 1.25, "EUR": 1.08, "ZAR": 0.055}


@check("Pounds into rand passes through dollars", concept="fin.fx_quotes",
       feedback="GBP 100 is 100 x 1.25 = USD 125, and USD 125 is 125 / 0.055 rand. Multiply by the source "
       "currency's rate, divide by the base currency's.")
def gbp_to_zar(s):
    s.expect_call("market_value", 100.0, "GBP", "ZAR", RATES, returns=100.0 * 1.25 / 0.055, rel=1e-12)


@check("Dollars are worth one dollar, in either direction", concept="fin.fx_quotes",
       feedback="USD is not in the mapping: treat its rate as 1.0 whether it is the source or the base.")
def dollars(s):
    s.expect_call("market_value", 50.0, "USD", "EUR", RATES, returns=50.0 / 1.08, rel=1e-12)
    s.expect_call("market_value", 50.0, "EUR", "USD", RATES, returns=50.0 * 1.08, rel=1e-12)
    s.expect_call("market_value", 50.0, "USD", "USD", RATES, returns=50.0, rel=1e-12)


@check("A currency with no rate raises KeyError", category="edge", concept="fin.fx_quotes",
       feedback="Do not guess a rate. Looking up a currency that is not in the mapping should raise KeyError.")
def unknown(s):
    expect.raises(KeyError, s.fn("market_value"), 10.0, "CHF", "USD", RATES, what="market_value(10.0, 'CHF', 'USD', rates)")


@check("The London miner: price in pounds, accounts in dollars", concept="fin.fx_quotes",
       feedback="Market capitalisation 8.40 x 120 is in pounds; earnings of 95 are in dollars. Convert each from "
       "its own currency before dividing: (1,008 x 1.25) / 95.")
def miner(s):
    s.expect_call("price_to_earnings", 8.40, 120.0, "GBP", 95.0, "USD", RATES, returns=8.40 * 120.0 * 1.25 / 95.0, rel=1e-12)
    s.expect_call("price_to_earnings", 410.0, 30.0, "ZAR", 80.0, "ZAR", RATES, returns=410.0 * 30.0 / 80.0, rel=1e-12)


@check("No earnings, no P/E", category="edge", concept="val.multiple_pitfalls",
       feedback="A loss or zero earnings gives float('nan'). A negative P/E is not a cheap share, and a division "
       "by zero is not an answer.")
def no_earnings(s):
    for earnings in (-12.0, 0.0):
        value = s.call("price_to_earnings", 8.40, 120.0, "GBP", earnings, "USD", RATES)
        expect.true(isinstance(value, float) and math.isnan(value),
                    f"`price_to_earnings(8.40, 120.0, 'GBP', {earnings}, 'USD', rates)` should be nan; it is {value!r}.")

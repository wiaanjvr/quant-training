from qcheck import check, expect

RATES = {"GBP": 1.233958, "EUR": 1.122777, "ZAR": 0.059643}
YIELDS = {"USD": 0.04246, "ZAR": 0.07498, "GBP": 0.03714, "EUR": 0.02194}
SPOT = 1 / 0.059643


def value_in_quote(usd, base, quote):
    """Independent route: one unit of base is worth usd[base] dollars; spend them on quote units."""
    dollars = 1.0 if base == "USD" else usd[base]
    price_of_quote = 1.0 if quote == "USD" else usd[quote]
    return dollars / price_of_quote


def parity(spot, r_base, basis_base, r_quote, basis_quote, days):
    """Covered interest parity as a round trip: invest one base unit, or convert, invest and convert back."""
    base_end = 1 + r_base * days / basis_base
    quote_end = spot * (1 + r_quote * days / basis_quote)
    return quote_end / base_end


@check("The rand is inverted: USD/ZAR from the file's USD per rand", concept="fin.fx_quotes",
       feedback="USD/ZAR is rand per dollar. The file gives dollars per rand, so the quote is one over it.")
def inverts(s):
    expect.close(s.call("cross_rate", dict(RATES), "USD", "ZAR"), value_in_quote(RATES, "USD", "ZAR"), kind="closed_form", what="cross_rate(rates, 'USD', 'ZAR')")
    expect.close(s.call("cross_rate", dict(RATES), "ZAR", "USD"), RATES["ZAR"], kind="closed_form", what="cross_rate(rates, 'ZAR', 'USD')")


@check("Cross rates between two currencies that are not the dollar", concept="fin.fx_quotes",
       feedback="Go through the dollar: units of Q per one B is (USD per B) / (USD per Q). Multiplying two rates is never right.")
def crosses(s):
    expect.close(s.call("cross_rate", dict(RATES), "GBP", "ZAR"), value_in_quote(RATES, "GBP", "ZAR"), kind="closed_form", what="cross_rate(rates, 'GBP', 'ZAR')")
    expect.close(s.call("cross_rate", dict(RATES), "EUR", "GBP"), value_in_quote(RATES, "EUR", "GBP"), kind="closed_form", what="cross_rate(rates, 'EUR', 'GBP')")


@check("USD may be missing or present, and a currency against itself is 1", category="edge", concept="fin.fx_quotes")
def dollar_and_self(s):
    with_usd = dict(RATES, USD=1.0)
    expect.close(s.call("cross_rate", with_usd, "USD", "EUR"), 1 / RATES["EUR"], kind="closed_form", what="cross_rate({... 'USD': 1.0}, 'USD', 'EUR')")
    expect.close(s.call("cross_rate", dict(RATES), "ZAR", "ZAR"), 1.0, kind="closed_form", what="cross_rate(rates, 'ZAR', 'ZAR')")
    expect.close(s.call("cross_rate", dict(RATES), "USD", "USD"), 1.0, kind="closed_form", what="cross_rate(rates, 'USD', 'USD')")


@check("An unknown currency raises ValueError naming it", category="edge", concept="fin.fx_quotes",
       feedback="A missing rate must stop the report: raise ValueError and put the code in the message.")
def unknown(s):
    fn = s.fn("cross_rate")
    try:
        fn(dict(RATES), "CHF", "USD")
    except ValueError as exc:
        expect.true("CHF" in str(exc), f"The ValueError's message should name the currency; it says {str(exc)!r}.")
    except Exception as exc:
        expect.true(False, f"`cross_rate(rates, 'CHF', 'USD')` raised {type(exc).__name__}, not ValueError.")
    else:
        expect.true(False, "`cross_rate(rates, 'CHF', 'USD')` returned a value; it should raise ValueError.")


@check("The van der Merwe dollar account, in rand", concept="fin.fx_return",
       feedback="The growth factors multiply: (1 + local) x (1 + currency) - 1. Adding the two returns gives about -0.050 and misses the currency loss on the gains.")
def van_der_merwe(s):
    start, end = 1 / 0.051890, 1 / 0.059643
    result = s.call("base_return", 0.08, start, end)
    expect.true(isinstance(result, tuple) and len(result) == 2, f"`base_return(...)` should return a tuple (total, currency); it returned {result!r}.")
    total, currency = result
    expect.close(currency, end / start - 1, kind="closed_form", what="the currency return")
    expect.close(total, 2_970_000 * end / (2_750_000 * start) - 1, kind="closed_form", what="the total return in rand")


@check("A holding in the base currency has no currency return", category="edge", concept="fin.fx_return")
def home(s):
    total, currency = s.call("base_return", 0.06, 1.0, 1.0)
    expect.close(currency, 0.0, kind="closed_form", what="the currency return when the rate is unchanged")
    expect.close(total, 0.06, kind="closed_form", what="the total return when the rate is unchanged")


@check("A loss on a strengthening currency", concept="fin.fx_return",
       feedback="Both effects compound: a 10% local loss in a currency that gains 5% leaves 0.90 x 1.05.")
def mixed(s):
    total, currency = s.call("base_return", -0.10, 1.25, 1.3125)
    expect.close(currency, 0.05, kind="closed_form", what="the currency return")
    expect.close(total, 0.9 * 1.05 - 1, kind="closed_form", what="the total return")


@check("The 90-day USD/ZAR forward from 31 December 2025", concept="fin.fx_hedging_intro",
       feedback="Each rate earns over its own day count: the dollar on ACT/360, the rand on ACT/365. Using one basis for both is out by 1.4 to 2.5 parts in 10,000 here, which is real money on a large hedge.")
def forward_zar(s):
    expected = parity(SPOT, YIELDS["USD"], 360, YIELDS["ZAR"], 365, 90)
    s.expect_call("forward_rate", SPOT, "USD", "ZAR", dict(YIELDS), "2025-12-31", "2026-03-31", returns=expected, tol=1e-9)


@check("The forward the other way round is the exact inverse", category="edge", concept="fin.fx_hedging_intro",
       feedback="ZAR/USD is one over USD/ZAR, at spot and forward alike. If yours is not, the rates or day counts are attached to the wrong currencies.")
def inverse(s):
    there = s.call("forward_rate", SPOT, "USD", "ZAR", dict(YIELDS), "2025-12-31", "2026-03-31")
    back = s.call("forward_rate", 1 / SPOT, "ZAR", "USD", dict(YIELDS), "2025-12-31", "2026-03-31")
    expect.close(back * there, 1.0, kind="closed_form", what="forward_rate(ZAR/USD) x forward_rate(USD/ZAR)")


@check("A sterling and euro forward over 182 days", concept="fin.fx_hedging_intro",
       feedback="Works for any pair: the quote currency's rate goes on top, the base currency's underneath, each on its own basis.")
def forward_gbp_eur(s):
    spot = value_in_quote(RATES, "GBP", "EUR")
    expected = parity(spot, YIELDS["GBP"], 365, YIELDS["EUR"], 360, 182)
    s.expect_call("forward_rate", spot, "GBP", "EUR", dict(YIELDS), "2025-12-31", "2026-07-01", returns=expected, tol=1e-9)

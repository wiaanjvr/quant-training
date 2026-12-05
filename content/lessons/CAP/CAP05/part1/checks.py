import copy
import json
import math

import numpy as np
import pandas as pd
from scipy.stats import norm

from qcheck import check, expect, short

BOOK = json.load(open("cap05_book.json", encoding="utf-8"))
MARKET = json.load(open("cap05_market.json", encoding="utf-8"))
NAMES = ("equity", "rates", "credit", "usd_gbp", "volatility", "gold", "real_estate")
EXPECTED = {
    "BWS": 12_330_000.0,
    "HLD": 4_803_506.208,
    "WRW": 21_690_000.0,
    "USDGBP1Y": -108_120.992_5,
    "BWS_PUT_60": 658_501.824_5,
}


def ref_bsm(kind, s0, strike, time, rate, dividend, vol):
    d1 = (math.log(s0 / strike) + (rate - dividend + 0.5 * vol * vol) * time) / (vol * math.sqrt(time))
    d2 = d1 - vol * math.sqrt(time)
    if kind == "call":
        value = s0 * math.exp(-dividend * time) * norm.cdf(d1) - strike * math.exp(-rate * time) * norm.cdf(d2)
        delta = math.exp(-dividend * time) * norm.cdf(d1)
    else:
        value = strike * math.exp(-rate * time) * norm.cdf(-d2) - s0 * math.exp(-dividend * time) * norm.cdf(-d1)
        delta = math.exp(-dividend * time) * (norm.cdf(d1) - 1)
    gamma = math.exp(-dividend * time) * norm.pdf(d1) / (s0 * vol * math.sqrt(time))
    vega = s0 * math.exp(-dividend * time) * norm.pdf(d1) * math.sqrt(time)
    return value, delta, gamma, vega


@check("The fixture price book has the required shape and total", concept="fi.bond_pricing",
       feedback="Return one row per book instrument in book order, index it by instrument_id, and use the named factor and "
       "metadata columns. Prices are converted to the requested base currency, including the forward.")
def shape_and_total(s):
    got = s.call("price_book", BOOK, MARKET)
    expected_columns = ["kind", "asset_class", "currency", "value_base", "dv01",
                        *NAMES, "quadratic_equity"]
    expect.true(isinstance(got, pd.DataFrame), f"`price_book` should return a DataFrame; it returned {short(got)}.")
    expect.equal(list(got.index), [item["instrument_id"] for item in BOOK], what="price_book(...).index")
    expect.equal(list(got.columns), expected_columns, what="price_book(...).columns")
    expect.close(float(got["value_base"].sum()), 84_891_317.647_013, rel=1e-8, what="sum(price_book(...).value_base)")
    expect.true(got["value_base"].sum() >= 0, "A negative total value must be rejected.")


@check("Equities, foreign conversion and the gold and bond funds are marked correctly", category="numerical",
       concept="fin.fx_quotes", feedback="Use quantity x local market price x base per local unit. Apply a USD dollar mark to "
       "every USD instrument; do not treat a foreign NAV as if it were already in GBP.")
def market_marks(s):
    got = s.call("price_book", BOOK, MARKET)
    for name, want in (("BWS", EXPECTED["BWS"]), ("HLD", EXPECTED["HLD"]), ("WRW", EXPECTED["WRW"])):
        expect.close(float(got.at[name, "value_base"]), want, rel=1e-10, what=f"price_book(...).at[{name!r}, 'value_base']")
    expect.close(float(got.at["MWEI", "value_base"]), 120_000 * 118.0 * 0.77941, rel=1e-12,
                 what="the USD equity fund's GBP value")


@check("Coupon bonds use scheduled cash flows and a positive loss DV01", concept="fi.modified_duration",
       feedback="Build the coupon periods back from maturity, use a fractional first period and discount each cash flow. "
       "DV01 is -dV/dy x 0.0001, so a yield rise has positive DV01.")
def bonds(s):
    got = s.call("price_book", BOOK, MARKET)
    for instrument in BOOK:
        if instrument["kind"] != "bond":
            continue
        f = instrument["coupon_frequency"]
        maturity = pd.Timestamp(instrument["maturity"])
        settle = pd.Timestamp(MARKET["valuation_date"])
        dates = [maturity]
        while dates[0] - pd.DateOffset(months=12 // f) > settle:
            dates.insert(0, dates[0] - pd.DateOffset(months=12 // f))
        w = (dates[0] - settle).days / (dates[0] - (dates[0] - pd.DateOffset(months=12 // f))).days
        powers = w + np.arange(len(dates))
        cf = np.full(len(dates), 100 * instrument["coupon"] / f)
        cf[-1] += 100
        yld = MARKET["risk_free"][instrument["currency"]] + MARKET["credit_spreads"][instrument["bond_id"]]
        value = float(instrument["face"] / 100 * (cf / (1 + yld / f) ** powers).sum()
                      * MARKET["fx_to_gbp"][instrument["currency"]])
        derivative = float(-instrument["face"] / 100 * MARKET["fx_to_gbp"][instrument["currency"]] *
                           np.sum(powers / f * cf / (1 + yld / f) ** (powers + 1)))
        expect.close(float(got.at[instrument["instrument_id"], "value_base"]), value, rel=1e-9,
                     what=f"{instrument['instrument_id']} dirty value")
        expect.close(float(got.at[instrument["instrument_id"], "dv01"]), -derivative * 0.0001, rel=1e-9,
                     what=f"{instrument['instrument_id']} DV01")
        expect.true(got.at[instrument["instrument_id"], "dv01"] > 0, "A standard coupon bond loses when its yield rises.")


@check("The forward and option are independently marked", category="numerical", concept="deriv.black_scholes",
       feedback="The forward discounts the quote currency leg at its own rate and the agreed base leg at the base rate. "
       "The option uses its own underlying spot, rate, dividend yield, volatility and calendar-year maturity.")
def derivatives(s):
    got = s.call("price_book", BOOK, MARKET)
    fwd = next(item for item in BOOK if item["kind"] == "fx_forward")
    t = (pd.Timestamp(fwd["maturity"]) - pd.Timestamp(MARKET["valuation_date"])).days / 365
    want = 10_000_000 * (0.77941 * math.exp(-0.0478 * t) - 0.785 * math.exp(-0.0405 * t))
    expect.close(float(got.at["USDGBP1Y", "value_base"]), want, rel=1e-9, what="the USD/GBP forward's GBP value")
    option = next(item for item in BOOK if item["kind"] == "option")
    spot = MARKET["securities"][option["underlying"]]
    quote = MARKET["options"][option["underlying"]]
    t = (pd.Timestamp(option["maturity"]) - pd.Timestamp(MARKET["valuation_date"])).days / 365
    value, delta, gamma, vega = ref_bsm("put", spot["spot"], option["strike"], t,
                                        MARKET["risk_free"]["GBP"], quote["dividend_yield"], quote["volatility"])
    expect.close(float(got.at["BWS_PUT_60", "value_base"]), value * option["quantity"], rel=1e-9,
                 what="the BWS put value")
    expect.close(float(got.at["BWS_PUT_60", "equity"]), delta * spot["spot"] * spot["beta"] * option["quantity"], rel=1e-9,
                 what="the put equity loading")
    expect.close(float(got.at["BWS_PUT_60", "volatility"]), vega * option["quantity"], rel=1e-9,
                 what="the put volatility loading")
    expect.close(float(got.at["BWS_PUT_60", "quadratic_equity"]),
                 gamma * spot["spot"] ** 2 * spot["beta"] ** 2 * option["quantity"], rel=1e-9,
                 what="the put quadratic equity loading")


@check("Full repricing agrees with the instrument deltas for a small move", category="numerical",
       concept="deriv.greeks_numerical", feedback="For each scenario, change a copied market, reprice both books and subtract. "
       "For a very small move, compare the sum with the portfolio loadings; retain gamma rather than forcing equality.")
def small_shock(s):
    priced = s.call("price_book", BOOK, MARKET)
    changes = {"equity": 1e-5, "rates": 1e-7, "credit": 1e-7, "usd_gbp": 1e-5,
               "volatility": 1e-5, "gold": 1e-5, "real_estate": 1e-5}
    got = s.call("scenario_pnl", BOOK, MARKET, changes)
    after = s.call("price_book", BOOK, s.call("shock_market", MARKET, changes))
    expect.seq_close(list(got), list(after["value_base"] - priced["value_base"]), tol=1e-5,
                     what="scenario_pnl against after minus before")
    linear = float(sum(priced[column].sum() * shock for column, shock in changes.items()))
    expect.close(float(got.sum()), linear, rel=1e-4, tol=1.0, what="small-shock full P&L against the first-order loading")


@check("A large stress is fully repriced and the original inputs survive", category="quality",
       concept="risk.sensitivity_analysis", feedback="Deep-copy the market before applying relative or absolute shocks. Do "
       "not mutate either the book or the market, and calculate a large scenario's P&L by after minus before.")
def no_mutation(s):
    shocks = {"equity": -0.20, "rates": 0.015, "credit": 0.03, "usd_gbp": -0.10, "volatility": 0.20, "gold": 0.05}
    book, market = copy.deepcopy(BOOK), copy.deepcopy(MARKET)
    before = copy.deepcopy((book, market))
    got = s.call("scenario_pnl", book, market, shocks)
    expect.equal(book, before[0], what="the caller's book after scenario_pnl")
    expect.equal(market, before[1], what="the caller's market after scenario_pnl")
    expect.true(isinstance(got, pd.Series) and got.index.tolist() == [x["instrument_id"] for x in BOOK],
                f"`scenario_pnl` must return a labelled book-order Series; it returned {short(got)}.")


@check("Hidden check", hidden=True, category="edge", concept="deriv.black_scholes",
       feedback="A hidden call or put uses another strike, maturity and option type. The closed form, delta and vega must "
       "be recomputed rather than relying on BWS fixture values.")
def hidden_option(s):
    item = {
        "instrument_id": "ALT_CALL", "kind": "option", "asset_class": "derivative", "underlying": "BWS",
        "option_type": "call", "quantity": 12_000, "strike": 74.0, "maturity": "2028-02-18", "currency": "GBP",
    }
    got = s.call("price_instrument", item, MARKET)
    t = (pd.Timestamp(item["maturity"]) - pd.Timestamp(MARKET["valuation_date"])).days / 365
    value, delta, gamma, vega = ref_bsm("call", 68.5, 74.0, t, 0.0405, 0.01, 0.31)
    expect.close(got["value_base"], value * 12_000, rel=1e-9, what='hidden call["value_base"]')
    expect.close(got["equity"], delta * 68.5 * 1.08 * 12_000, rel=1e-9, what='hidden call["equity"]')
    expect.close(got["volatility"], vega * 12_000, rel=1e-9, what='hidden call["volatility"]')


@check("Hidden check", hidden=True, category="edge", concept="deriv.fx_forwards",
       feedback="A hidden foreign reporting currency must divide GBP values by the base's GBP per unit and preserve "
       "the economic forward, not hard-code the base as GBP.")
def hidden_base(s):
    got_gbp = float(s.call("price_book", BOOK, MARKET, "GBP")["value_base"].sum())
    got_eur = float(s.call("price_book", BOOK, MARKET, "EUR")["value_base"].sum())
    expect.close(got_eur, got_gbp / MARKET["fx_to_gbp"]["EUR"], rel=1e-9, what="the book total in EUR")


@check("Invalid contracts fail plainly", category="edge", concept="se.unit_tests",
       feedback="Unknown kinds and expired contracts are model errors, not NaNs or zero prices.")
def invalid(s):
    expired = copy.deepcopy(next(item for item in BOOK if item["kind"] == "option"))
    expired["maturity"] = "2026-10-30"
    expect.raises(ValueError, s.fn("price_instrument"), expired, MARKET)
    unknown = copy.deepcopy(BOOK[0])
    unknown["kind"] = "swaption"
    expect.raises(ValueError, s.fn("price_instrument"), unknown, MARKET)
    short_book = copy.deepcopy(BOOK[0:1])
    short_book[0]["quantity"] = -1_000_000
    expect.raises(ValueError, s.fn("price_book"), short_book, MARKET)

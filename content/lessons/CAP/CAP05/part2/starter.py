import copy
import math

import numpy as np
import pandas as pd
from scipy.stats import norm


FACTOR_NAMES = ("equity", "rates", "credit", "usd_gbp", "volatility", "gold", "real_estate")
EXPOSURE_COLUMNS = ("equity", "rates", "credit", "usd_gbp", "volatility", "gold",
                    "real_estate", "quadratic_equity")


def _conversion(currency, market, base_currency):
    if currency not in market["fx_to_gbp"] or base_currency not in market["fx_to_gbp"]:
        raise KeyError("market is missing an FX rate")
    return float(market["fx_to_gbp"][currency] / market["fx_to_gbp"][base_currency])


def _year_fraction(maturity, valuation_date):
    result = (pd.Timestamp(maturity) - pd.Timestamp(valuation_date)).days / 365.0
    if result <= 0:
        raise ValueError("maturity must be after the valuation date")
    return float(result)


def _bond_cash_flows(instrument, market):
    frequency = int(instrument["coupon_frequency"])
    step = pd.DateOffset(months=12 // frequency)
    settle = pd.Timestamp(market["valuation_date"])
    date = pd.Timestamp(instrument["maturity"])
    dates = [date]
    while date - step > settle:
        date -= step
        dates.append(date)
    dates = list(reversed(dates))
    prior = dates[0] - step
    fraction = (dates[0] - settle).days / (dates[0] - prior).days
    powers = fraction + np.arange(len(dates))
    cash = np.full(len(dates), 100.0 * instrument["coupon"] / frequency)
    cash[-1] += 100.0
    return dates, powers, cash, frequency


def _bond_value(instrument, market):
    _, powers, cash, frequency = _bond_cash_flows(instrument, market)
    yld = market["risk_free"][instrument["currency"]] + market["credit_spreads"][instrument["bond_id"]]
    base = 1.0 + yld / frequency
    discounted = cash / base ** powers
    dirty = float(discounted.sum())
    derivative = float(np.sum(-powers / frequency * discounted / base))
    modified = -derivative / dirty
    return dirty * instrument["face"] / 100.0, modified


def _black_scholes(kind, spot, strike, time, rate, dividend, volatility):
    if volatility <= 0 or spot <= 0 or strike <= 0:
        raise ValueError("spot, strike and volatility must be positive")
    root_time = math.sqrt(time)
    d1 = (math.log(spot / strike) + (rate - dividend + volatility ** 2 / 2) * time) / (volatility * root_time)
    d2 = d1 - volatility * root_time
    discount_q = math.exp(-dividend * time)
    discount_r = math.exp(-rate * time)
    if kind == "call":
        value = spot * discount_q * norm.cdf(d1) - strike * discount_r * norm.cdf(d2)
        delta = discount_q * norm.cdf(d1)
    elif kind == "put":
        value = strike * discount_r * norm.cdf(-d2) - spot * discount_q * norm.cdf(-d1)
        delta = discount_q * (norm.cdf(d1) - 1)
    else:
        raise ValueError(f"unknown option type {kind!r}")
    gamma = discount_q * norm.pdf(d1) / (spot * volatility * root_time)
    vega = spot * discount_q * norm.pdf(d1) * root_time
    return float(value), float(delta), float(gamma), float(vega)


def price_instrument(instrument, market, base_currency="GBP"):
    """Price one supported instrument and return its base-currency factor loadings."""
    kind = instrument["kind"]
    key = instrument["instrument_id"]
    asset_class = instrument["asset_class"]
    currency = instrument["currency"]
    fx = _conversion(currency, market, base_currency)
    loading = {factor: 0.0 for factor in FACTOR_NAMES}
    dv01 = 0.0
    quadratic = 0.0

    if kind == "equity":
        security = market["securities"][instrument["ticker"]]
        value = float(instrument["quantity"] * security["spot"] * fx)
        loading["equity"] = value * security["beta"]
        if currency == "USD":
            loading["usd_gbp"] = value
        if instrument["ticker"] == "WRW":
            loading["real_estate"] = value * 0.70
    elif kind == "fund":
        fund = market["funds"][instrument["fund_id"]]
        value = float(instrument["quantity"] * fund["nav"] * fx)
        for factor, coefficient in fund["loadings"].items():
            loading[factor] = value * coefficient
        if currency == "USD":
            loading["usd_gbp"] = value
    elif kind == "bond":
        local_value, modified = _bond_value(instrument, market)
        value = float(local_value * fx)
        loading["rates"] = -modified * value
        loading["credit"] = -modified * value
        dv01 = modified * value * 0.0001
        if currency == "USD":
            loading["usd_gbp"] = value
    elif kind == "fx_forward":
        quote = instrument["quote_currency"]
        contract_base = instrument["base_currency"]
        time = _year_fraction(instrument["maturity"], market["valuation_date"])
        spot_gbp = market["fx_to_gbp"][quote]
        discount_quote = math.exp(-market["risk_free"][quote] * time)
        discount_base = math.exp(-market["risk_free"][contract_base] * time)
        value_gbp = instrument["notional_quote"] * (
            spot_gbp * discount_quote - instrument["strike"] *
            market["fx_to_gbp"][contract_base] * discount_base
        )
        value = float(value_gbp / market["fx_to_gbp"][base_currency])
        if quote == "USD":
            loading["usd_gbp"] = float(
                instrument["notional_quote"] * spot_gbp * discount_quote /
                market["fx_to_gbp"][base_currency]
            )
        loading["rates"] = float(time * instrument["notional_quote"] * (
            instrument["strike"] * market["fx_to_gbp"][contract_base] * discount_base -
            spot_gbp * discount_quote
        ) / market["fx_to_gbp"][base_currency])
        dv01 = abs(loading["rates"] * 0.0001)
    elif kind == "option":
        underlying = instrument["underlying"]
        security = market["securities"][underlying]
        option_market = market["options"][underlying]
        time = _year_fraction(instrument["maturity"], market["valuation_date"])
        rate = market["risk_free"][currency]
        option_value, delta, gamma, vega = _black_scholes(
            instrument["option_type"], security["spot"], instrument["strike"], time,
            rate, option_market["dividend_yield"], option_market["volatility"],
        )
        value = float(instrument["quantity"] * option_value * fx)
        loading["equity"] = float(
            instrument["quantity"] * delta * security["spot"] * security["beta"] * fx
        )
        loading["volatility"] = float(instrument["quantity"] * vega * fx)
        quadratic = float(
            instrument["quantity"] * gamma * security["spot"] ** 2 * security["beta"] ** 2 * fx
        )
        if currency == "USD":
            loading["usd_gbp"] = value
    else:
        raise ValueError(f"unknown instrument kind {kind!r}")
    return {
        "instrument": key, "kind": kind, "asset_class": asset_class, "currency": currency,
        "value_base": float(value), "dv01": float(dv01), "quadratic_equity": float(quadratic),
        **loading,
    }


def price_book(book, market, base_currency="GBP"):
    """Price a JSON book in order, with labelled factor exposures in the base currency."""
    rows = [price_instrument(item, market, base_currency) for item in book]
    frame = pd.DataFrame(rows).set_index("instrument")
    frame.index.name = "instrument"
    columns = ["kind", "asset_class", "currency", "value_base", "dv01", *EXPOSURE_COLUMNS]
    result = frame[columns]
    if not np.isfinite(result["value_base"]).all() or float(result["value_base"].sum()) < 0:
        raise ValueError("the total portfolio value must be finite and non-negative")
    return result


def shock_market(market, shocks):
    """Return a copied market after applying relative and absolute factor shocks."""
    changed = copy.deepcopy(market)
    for ticker, security in changed["securities"].items():
        beta = security.get("beta", 1.0)
        security["spot"] *= 1.0 + beta * shocks.get("equity", 0.0)
        if ticker == "WRW":
            security["spot"] *= 1.0 + 0.70 * shocks.get("real_estate", 0.0)
    for fund in changed["funds"].values():
        loading = fund["loadings"]
        move = (
            loading.get("equity", 0.0) * shocks.get("equity", 0.0)
            + loading.get("rates", 0.0) * shocks.get("rates", 0.0)
            + loading.get("gold", 0.0) * shocks.get("gold", 0.0)
        )
        fund["nav"] *= 1.0 + move
    for currency in changed["risk_free"]:
        changed["risk_free"][currency] += shocks.get("rates", 0.0)
    for spread in changed["credit_spreads"]:
        changed["credit_spreads"][spread] += shocks.get("credit", 0.0)
    changed["fx_to_gbp"]["USD"] *= 1.0 + shocks.get("usd_gbp", 0.0)
    for option in changed["options"].values():
        option["volatility"] += shocks.get("volatility", 0.0)
    if any(item <= 0 for item in changed["fx_to_gbp"].values()):
        raise ValueError("an FX shock made a conversion non-positive")
    return changed


def scenario_pnl(book, market, shocks, base_currency="GBP"):
    """P&L by instrument from independently repricing the book after a factor shock."""
    before = price_book(book, market, base_currency)["value_base"]
    after = price_book(book, shock_market(market, shocks), base_currency)["value_base"]
    change = after - before
    if change.sum() < -before.sum() + 1e-8:
        raise ValueError("scenario would give a negative portfolio value")
    return change


import json

with open("cap05_book.json", encoding="utf-8") as handle:
    book = json.load(handle)
with open("cap05_market.json", encoding="utf-8") as handle:
    market = json.load(handle)
PRICED = price_book(book, market)
print(PRICED.to_string())
print(f"total GBP {PRICED['value_base'].sum():,.2f}")

# Part 2: build robust_covariance, portfolio_pnl and the three risk methods.

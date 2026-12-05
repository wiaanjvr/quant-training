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

# Part 2: robust covariance, VaR and Expected Shortfall.
from scipy.stats import norm


def _confidence(confidence):
    if not 0.0 < confidence < 1.0:
        raise ValueError("confidence must be strictly between 0 and 1")


def _match_labels(linear, covariance):
    linear = pd.Series(linear, dtype=float).copy()
    covariance = pd.DataFrame(covariance, copy=True, dtype=float)
    if not covariance.index.is_unique or not covariance.columns.is_unique:
        raise ValueError("covariance factor labels must be unique")
    unknown = set(linear.index) - set(covariance.index)
    if unknown or set(linear.index) - set(covariance.columns):
        raise ValueError(f"covariance is missing factors {sorted(unknown)}")
    matrix = covariance.reindex(index=linear.index, columns=linear.index).copy()
    if matrix.shape != (len(linear), len(linear)):
        raise ValueError("covariance must have one row and column per factor")
    return linear, matrix


def robust_covariance(returns, trim=0.025, min_pairs=30):
    """Winsorised pairwise covariance, repaired by eigenvalue clipping when it is not PSD."""
    if not 0.0 <= trim < 0.5:
        raise ValueError("trim must be in [0, 0.5)")
    if min_pairs < 2:
        raise ValueError("min_pairs must be at least 2")
    data = pd.DataFrame(returns, copy=True, dtype=float)
    for column in data:
        observed = data[column].dropna().to_numpy()
        if len(observed) == 0:
            raise ValueError(f"factor {column!r} has no observations")
        low, high = np.quantile(observed, [trim, 1 - trim])
        data[column] = data[column].clip(low, high)
    names = list(data.columns)
    raw = np.empty((len(names), len(names)), dtype=float)
    counts = np.empty_like(raw, dtype=int)
    for i, left in enumerate(names):
        for j, right in enumerate(names):
            pair = data[[left, right]].dropna()
            counts[i, j] = len(pair)
            if len(pair) < min_pairs:
                raise ValueError(f"pair {left!r}/{right!r} has {len(pair)} observations, below {min_pairs}")
            if left == right:
                raw[i, j] = data[left].dropna().var(ddof=1)
            else:
                raw[i, j] = pair[left].cov(pair[right], ddof=1)
    raw = (raw + raw.T) / 2
    values, vectors = np.linalg.eigh(raw)
    before = float(values.min())
    repaired = bool(before <= 0.0)
    fixed_values = values.copy()
    fixed_values[fixed_values <= 0.0] = 1e-12
    fixed = vectors @ np.diag(fixed_values) @ vectors.T
    fixed = (fixed + fixed.T) / 2
    covariance = pd.DataFrame(fixed, index=names, columns=names)
    return {
        "covariance": covariance,
        "repaired": repaired,
        "complete_rows": int(data.dropna().shape[0]),
        "minimum_pair_count": int(counts.min()),
        "min_eigen_before": before,
        "min_eigen_after": float(np.linalg.eigvalsh(fixed).min()),
    }


def portfolio_pnl(linear, quadratic_equity, returns):
    """Complete-case factor P&L in money, including the equity gamma term."""
    linear = pd.Series(linear, dtype=float).copy()
    unknown = set(linear.index) - set(pd.DataFrame(returns).columns)
    if unknown:
        raise KeyError(f"returns are missing factors {sorted(unknown)}")
    data = pd.DataFrame(returns, copy=True).reindex(columns=linear.index).dropna()
    pnl = data @ linear
    if quadratic_equity and "equity" not in linear.index:
        raise ValueError("quadratic equity P&L needs an equity factor")
    if quadratic_equity:
        pnl += 0.5 * float(quadratic_equity) * data["equity"] ** 2
    return pd.Series(pnl, name="pnl")


def historical_var_es(pnl, confidence=0.99):
    """Positive historical VaR and ES from money P&L."""
    _confidence(confidence)
    values = pd.Series(pnl, dtype=float).dropna()
    if values.empty:
        raise ValueError("at least one complete P&L is required")
    quantile = float(np.quantile(values, 1 - confidence))
    return {"var": -quantile, "es": float(-values[values <= quantile].mean())}


def parametric_var_es(linear, covariance, confidence=0.99, horizon_days=1):
    """Zero-mean delta-normal VaR and ES for independent square-root-of-time scaling."""
    _confidence(confidence)
    if horizon_days <= 0:
        raise ValueError("horizon_days must be positive")
    linear, covariance = _match_labels(linear, covariance)
    variance = float(linear @ covariance @ linear)
    if variance < -1e-12:
        raise ValueError("covariance gives negative variance")
    sigma = math.sqrt(max(variance, 0.0) * horizon_days)
    z = norm.ppf(confidence)
    return {"var": float(z * sigma), "es": float(norm.pdf(z) / (1 - confidence) * sigma)}


def monte_carlo_var_es(linear, quadratic_equity, covariance, confidence=0.99,
                       n_scenarios=100000, rng=None, nu=5, horizon_days=1):
    """Correlated Student t factor scenarios and money VaR and ES."""
    _confidence(confidence)
    if rng is None:
        raise ValueError("rng must be an np.random.Generator")
    if nu <= 2 or n_scenarios < 2 or horizon_days <= 0:
        raise ValueError("nu must exceed 2 and the scenario count and horizon must be positive")
    linear, covariance = _match_labels(linear, covariance)
    matrix = covariance.to_numpy(dtype=float)
    if not np.isfinite(matrix).all() or not np.allclose(matrix, matrix.T, atol=1e-12, rtol=0.0):
        raise ValueError("covariance must be finite and symmetric")
    if np.linalg.eigvalsh(matrix).min() < -1e-10:
        raise ValueError("covariance must be positive semidefinite")
    try:
        chol = np.linalg.cholesky(matrix)
    except np.linalg.LinAlgError:
        eigenvalues, eigenvectors = np.linalg.eigh(matrix)
        chol = eigenvectors @ np.diag(np.sqrt(np.maximum(eigenvalues, 0.0)))
    normal = rng.standard_normal((n_scenarios, len(linear))) @ chol.T
    chi = rng.chisquare(nu, size=(n_scenarios, 1))
    draws = normal * math.sqrt((nu - 2) / nu) / np.sqrt(chi / nu)
    draws *= math.sqrt(horizon_days)
    pnl = draws @ linear.to_numpy()
    if quadratic_equity:
        if "equity" not in linear.index:
            raise ValueError("quadratic equity P&L needs an equity factor")
        equity = list(linear.index).index("equity")
        pnl += 0.5 * float(quadratic_equity) * draws[:, equity] ** 2
    quantile = float(np.quantile(pnl, 1 - confidence))
    return {"var": -quantile, "es": float(-pnl[pnl <= quantile].mean())}


def risk_methods(book, market, returns, confidence=0.99, n_scenarios=100000,
                 rng=None, nu=5):
    """The complete one-day risk view, with method disagreements preserved."""
    if rng is None:
        raise ValueError("rng must be supplied for Monte Carlo")
    marked = price_book(book, market)
    linear = marked[list(FACTOR_NAMES)].sum()
    quadratic = float(marked["quadratic_equity"].sum())
    robust = robust_covariance(returns)
    pnl = portfolio_pnl(linear, quadratic, returns)
    value = float(marked["value_base"].sum())
    historical = historical_var_es(pnl, confidence)
    parametric = parametric_var_es(linear, robust["covariance"], confidence)
    simulated = monte_carlo_var_es(linear, quadratic, robust["covariance"], confidence,
                                   n_scenarios, rng, nu)
    return {
        "portfolio_value": value,
        "complete_rows": robust["complete_rows"],
        "minimum_pair_count": robust["minimum_pair_count"],
        "repaired": robust["repaired"],
        "historical": historical,
        "parametric": parametric,
        "monte_carlo": simulated,
        "historical_pct": {key: item / value for key, item in historical.items()},
        "parametric_pct": {key: item / value for key, item in parametric.items()},
        "monte_carlo_pct": {key: item / value for key, item in simulated.items()},
    }


RISK_RETURNS = pd.read_csv("cap05_factor_returns.csv", index_col="date")
RISK = risk_methods(book, market, RISK_RETURNS, rng=np.random.default_rng(20261205))
print(json.dumps(RISK, indent=2))

# Part 3: build backtest_var, risk_decomposition and concentration_liquidity.

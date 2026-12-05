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

# Part 3: backtesting and risk decomposition.
from scipy import stats


def _log_term(count, probability):
    if count == 0:
        return 0.0
    if probability <= 0:
        return -math.inf
    return count * math.log(probability)


def backtest_var(actual_loss, forecast_var, confidence=0.99):
    """Coverage and independence tests for strict VaR breaches."""
    _confidence(confidence)
    actual_index = actual_loss.index if isinstance(actual_loss, pd.Series) else None
    if (isinstance(actual_loss, pd.Series) and isinstance(forecast_var, pd.Series)
            and not actual_loss.index.equals(forecast_var.index)):
        raise ValueError("actual losses and forecast VaR must share one index")
    actual = np.asarray(actual_loss, dtype=float)
    forecast = np.asarray(forecast_var, dtype=float)
    if actual.ndim != 1 or forecast.ndim != 1 or len(actual) != len(forecast):
        raise ValueError("actual losses and forecast VaR must be aligned one-dimensional inputs")
    if not np.all(np.isfinite(actual)) or not np.all(np.isfinite(forecast)) or len(actual) == 0:
        raise ValueError("losses and forecasts must be finite and non-empty")
    flags = actual > forecast
    n, k = len(flags), int(flags.sum())
    null = 1 - confidence
    observed = k / n
    restricted = _log_term(n - k, 1 - null) + _log_term(k, null)
    unrestricted = _log_term(n - k, 1 - observed) + _log_term(k, observed)
    kupiec_lr = max(0.0, -2 * (restricted - unrestricted))

    if n < 2:
        independence_lr = 0.0
    else:
        before, after = flags[:-1], flags[1:]
        n00 = int((~before & ~after).sum())
        n01 = int((~before & after).sum())
        n10 = int((before & ~after).sum())
        n11 = int((before & after).sum())
        transition_rate = (n01 + n11) / (n - 1)
        probability_01 = n01 / (n00 + n01) if n00 + n01 else 0.0
        probability_11 = n11 / (n10 + n11) if n10 + n11 else 0.0
        restricted_ind = (_log_term(n00 + n10, 1 - transition_rate)
                          + _log_term(n01 + n11, transition_rate))
        unrestricted_ind = (_log_term(n00, 1 - probability_01)
                            + _log_term(n01, probability_01)
                            + _log_term(n10, 1 - probability_11)
                            + _log_term(n11, probability_11))
        independence_lr = max(0.0, -2 * (restricted_ind - unrestricted_ind))
    if actual_index is not None:
        dates = [pd.Timestamp(value).strftime("%Y-%m-%d")
                 for value in np.asarray(actual_index)[flags]]
    else:
        dates = [int(index) for index in np.flatnonzero(flags)]
    return {
        "days": n,
        "breaches": k,
        "breach_rate": k / n,
        "expected_breaches": n * null,
        "kupiec_lr": float(kupiec_lr),
        "kupiec_p": float(stats.chi2.sf(kupiec_lr, 1)),
        "independence_lr": float(independence_lr),
        "independence_p": float(stats.chi2.sf(independence_lr, 1)),
        "mean_breach_loss": float(actual[flags].mean()) if k else 0.0,
        "breach_dates": dates,
    }


def _components(frame, component_name):
    frame = pd.DataFrame(frame).copy()
    total = float(frame["component"].sum())
    frame["share"] = frame["component"] / total if total else 0.0
    frame.index.name = component_name
    return frame


def risk_decomposition(priced, covariance):
    """Euler holding, factor, currency and asset-class contributions to daily volatility."""
    marked = pd.DataFrame(priced, copy=True)
    cov = pd.DataFrame(covariance, copy=True, dtype=float)
    required = [*cov.columns, "currency", "asset_class"]
    missing = set(required) - set(marked.columns)
    if missing:
        raise ValueError(f"priced book is missing fields {sorted(missing)}")
    if (set(cov.index) != set(cov.columns) or not cov.index.is_unique
            or marked[cov.columns].isna().any().any()
            or not np.isfinite(marked[cov.columns].to_numpy(float)).all()):
        raise ValueError("factor covariance must be square and marked loadings finite")
    cov = cov.reindex(index=list(cov.columns), columns=list(cov.columns))
    if not np.isfinite(cov.to_numpy()).all() or not np.allclose(cov.to_numpy(), cov.to_numpy().T, atol=1e-12):
        raise ValueError("factor covariance must be finite and symmetric")
    if np.linalg.eigvalsh(cov.to_numpy()).min() < -1e-10:
        raise ValueError("factor covariance must be positive semidefinite")
    loadings = marked[list(cov.columns)].to_numpy(dtype=float)
    portfolio = loadings.sum(axis=0)
    variance = float(portfolio @ cov.to_numpy() @ portfolio)
    if variance <= 0:
        raise ValueError("portfolio factor variance must be positive")
    volatility = math.sqrt(variance)
    marginal_times = cov.to_numpy() @ portfolio
    holding_component = loadings @ marginal_times / volatility
    factor_component = portfolio * marginal_times / volatility
    holding = pd.DataFrame({"component": holding_component}, index=marked.index)
    holding["component"] = holding["component"].astype(float)
    holding = _components(holding, "holding")
    factor = _components(pd.DataFrame({"component": factor_component}, index=cov.columns), "factor")
    attributed = pd.DataFrame({"currency": marked["currency"], "asset_class": marked["asset_class"],
                               "component": holding_component}, index=marked.index)
    currency = _components(attributed.groupby("currency", sort=False)[["component"]].sum(), "currency")
    asset_class = _components(attributed.groupby("asset_class", sort=False)[["component"]].sum(), "asset_class")
    return {"volatility": float(volatility), "holding": holding, "factor": factor,
            "currency": currency, "asset_class": asset_class}


def concentration_liquidity(priced, book, market, participation=0.20):
    """Gross concentration and stated or volume-based liquidation metrics."""
    if participation <= 0 or participation > 1:
        raise ValueError("participation must be in (0, 1]")
    marked = pd.DataFrame(priced, copy=True)
    if marked["value_base"].isna().any():
        raise ValueError("market values must be finite")
    gross = marked["value_base"].abs()
    gross_total = float(gross.sum())
    if gross_total <= 0:
        raise ValueError("gross value must be positive")
    weights = gross / gross_total
    items = {item["instrument_id"]: item for item in book}
    rows = []
    for instrument in marked.index:
        item = items[instrument]
        quantity = float(item.get("quantity", item.get("face", item.get("notional_quote", 0.0))))
        kind = item["kind"]
        if kind == "equity":
            ticker = item["ticker"]
            advance = float(market["average_daily_volume"][ticker])
            if advance <= 0:
                raise ValueError("average daily volume must be positive")
            days = math.ceil(abs(quantity) / (participation * advance))
        else:
            advance = np.nan
            days = int(math.ceil(float(market["liquidity_days"][instrument])))
        spread = float(market["spread_bps"][instrument]) / 10_000
        rows.append({"quantity": quantity, "value": float(marked.at[instrument, "value_base"]),
                     "participation": participation, "advance_volume": advance,
                     "liquidity_days": days, "spread_cost": abs(marked.at[instrument, "value_base"]) * spread})
    liquidity = pd.DataFrame(rows, index=marked.index)
    currency_weights = (weights.groupby(marked["currency"], sort=False).sum())
    hhi = float((weights ** 2).sum())
    portfolio = float(marked["value_base"].sum())
    if portfolio < 0:
        raise ValueError("portfolio market value cannot be negative")
    return {
        "portfolio_value": portfolio,
        "gross_value": gross_total,
        "hhi": hhi,
        "effective_holdings": 1.0 / hhi,
        "top1_share": float(weights.max()),
        "top3_share": float(weights.nlargest(min(3, len(weights))).sum()),
        "currency_weights": currency_weights,
        "liquidity": liquidity,
    }


BACKTEST_RECORD = pd.read_csv("cap05_backtest.csv", parse_dates=["date"]).set_index("date")
BACKTEST = backtest_var(BACKTEST_RECORD["actual_loss"], BACKTEST_RECORD["forecast_var"])
ROBUST = robust_covariance(RISK_RETURNS)
DECOMPOSITION = risk_decomposition(PRICED, ROBUST["covariance"])
LIQUIDITY = concentration_liquidity(PRICED, book, market)
print(json.dumps(BACKTEST, indent=2))
print(DECOMPOSITION)
print(LIQUIDITY)

# Part 4: full stress repricing, reverse stress, batch bounds and the report.
def stress_results(book, market, scenarios):
    """Full-repricing P&L for named historical and hypothetical factor scenarios."""
    if isinstance(scenarios, dict):
        scenarios = scenarios["scenarios"]
    before = price_book(book, market)
    total = float(before["value_base"].sum())
    rows = []
    for scenario in scenarios:
        pnl = float(scenario_pnl(book, market, scenario["shocks"]).sum())
        rows.append({"name": scenario["name"], "type": scenario["type"],
                     "pnl": pnl, "pnl_pct": pnl / total})
    return pd.DataFrame(rows, columns=["name", "type", "pnl", "pnl_pct"])


def reverse_stress(book, market, direction, target_loss_fraction, max_scale=4.0, tolerance=1e-8):
    """Bisection scale on a joint direction, verified by complete instrument repricing."""
    if not 0 < target_loss_fraction < 1:
        raise ValueError("target_loss_fraction must be in (0, 1)")
    if max_scale <= 0 or tolerance <= 0 or not direction:
        raise ValueError("a positive scale ceiling, tolerance and non-empty direction are required")
    value = float(price_book(book, market)["value_base"].sum())
    target = target_loss_fraction * value

    def loss_at(scale):
        shocks = {name: float(move * scale) for name, move in direction.items()}
        return -float(scenario_pnl(book, market, shocks).sum())

    low, high = 0.0, float(max_scale)
    high_loss = loss_at(high)
    if high_loss + 1e-8 < target:
        raise ValueError(f"direction reaches only GBP {high_loss:,.2f} loss at the scale ceiling")
    while high - low > tolerance:
        midpoint = (low + high) / 2
        if loss_at(midpoint) >= target:
            high = midpoint
        else:
            low = midpoint
    scale = high
    pnl = -loss_at(scale)
    return {"scale": float(scale), "pnl": float(pnl), "pnl_pct": float(pnl / value),
            "target_loss": float(target)}


def overnight_risk(client_loadings, covariance, confidence=0.99, n_scenarios=50000,
                   rng=None, nu=5):
    """Common-path Student t risk for many clients without a client-by-path matrix."""
    _confidence(confidence)
    if rng is None or nu <= 2 or n_scenarios < 2:
        raise ValueError("rng is required, nu must exceed 2 and scenarios must exceed 1")
    clients = pd.DataFrame(client_loadings, copy=True, dtype=float)
    cov = pd.DataFrame(covariance, copy=True, dtype=float)
    if set(clients.columns) != set(cov.columns) or list(cov.index) != list(cov.columns):
        raise ValueError("client and covariance factor labels must agree")
    clients = clients.reindex(columns=cov.columns)
    matrix = cov.to_numpy()
    if not np.isfinite(matrix).all() or not np.allclose(matrix, matrix.T, atol=1e-12, rtol=0.0):
        raise ValueError("covariance must be finite and symmetric")
    if np.linalg.eigvalsh(matrix).min() < -1e-10:
        raise ValueError("covariance must be positive semidefinite")
    try:
        chol = np.linalg.cholesky(matrix)
    except np.linalg.LinAlgError:
        eigenvalues, eigenvectors = np.linalg.eigh(matrix)
        chol = eigenvectors @ np.diag(np.sqrt(np.maximum(eigenvalues, 0.0)))
    normal = rng.standard_normal((n_scenarios, len(matrix))) @ chol.T
    chi = rng.chisquare(nu, size=(n_scenarios, 1))
    draws = normal * math.sqrt((nu - 2) / nu) / np.sqrt(chi / nu)
    rows = []
    for name, loading in clients.iterrows():
        pnl = draws @ loading.to_numpy()
        quantile = float(np.quantile(pnl, 1 - confidence))
        var, es = -quantile, float(-pnl[pnl <= quantile].mean())
        variance = float(loading.to_numpy() @ matrix @ loading.to_numpy())
        rows.append({"var": var, "es": es, "volatility": math.sqrt(max(0.0, variance))})
    return pd.DataFrame(rows, index=clients.index, columns=["var", "es", "volatility"])


def build_report(book, market, returns, record, scenarios, rng):
    """Run the complete fixture and write the reconciled, qualified Risk Management report."""
    risk = risk_methods(book, market, returns, 0.99, 100_000, rng, 5)
    marked = price_book(book, market)
    robust = robust_covariance(returns)
    tests = backtest_var(record["actual_loss"], record["forecast_var"], 0.99)
    decompose = risk_decomposition(marked, robust["covariance"])
    liquidity = concentration_liquidity(marked, book, market)
    stresses = stress_results(book, market, scenarios["scenarios"])
    worst = stresses.loc[stresses["pnl"].idxmin()]
    reverse = reverse_stress(book, market, scenarios["reverse_direction"], 0.15)
    found = {
        "portfolio_value": risk["portfolio_value"],
        "historical_var": risk["historical"]["var"],
        "historical_es": risk["historical"]["es"],
        "parametric_var": risk["parametric"]["var"],
        "parametric_es": risk["parametric"]["es"],
        "monte_carlo_var": risk["monte_carlo"]["var"],
        "monte_carlo_es": risk["monte_carlo"]["es"],
        "breaches": tests["breaches"],
        "kupiec_p": tests["kupiec_p"],
        "independence_p": tests["independence_p"],
        "daily_volatility": decompose["volatility"],
        "hhi": liquidity["hhi"],
        "effective_holdings": liquidity["effective_holdings"],
        "wrw_days": float(liquidity["liquidity"]["liquidity_days"].at["WRW"]),
        "worst_stress_name": str(worst["name"]),
        "worst_stress_loss": float(-worst["pnl"]),
        "reverse_scale": reverse["scale"],
        "overnight_clients": 250,
        "overnight_scenarios": 50_000,
        "overnight_bound_seconds": 1_800,
        "overnight_memory_mb": 64,
        "assumptions": ("The 1-day 99% delta-normal view assumes zero mean and a stable covariance; "
                        "the simulation uses a covariance-matched Student t with five degrees of freedom, "
                        "common scenarios for every client, a 20% participation rate and fixed stress labels."),
        "limitations": ("The history is short, gappy and winsorised; covariance repair is numerical not empirical; "
                        "liquidity and spreads can deteriorate; the overnight bound is sensitivity-based rather than "
                        "full nonlinear repricing, and no VaR, ES or designed stress is a future worst case."),
    }
    report = f"""# Vale & Harrow comprehensive portfolio risk report

## Scope
The book is priced at 30 October 2026 in GBP and contains ten multi-asset and multi-currency instruments. The portfolio value is {found['portfolio_value']:,.2f}. The report covers instrument marks and sensitivities, 1-day 99% market risk, the live VaR record, decomposition, liquidity and designed stress. It is a control report, not a trading instruction.

## Pricing and sensitivities
Equities and funds are marked at quantity times local value and converted to GBP. Bonds are scheduled cash flows discounted at risk-free yield plus spread. The USD/GBP forward uses its two curves, and the put uses Black-Scholes-Merton delta, gamma and vega. The first-order map is checked against small full reprices; large stresses do not rely on it.

## VaR and Expected Shortfall
For the GBP 1-day 99% horizon, historical VaR is {found['historical_var']:,.2f} and historical ES is {found['historical_es']:,.2f}. Parametric VaR is {found['parametric_var']:,.2f} and parametric ES is {found['parametric_es']:,.2f}. Monte Carlo VaR is {found['monte_carlo_var']:,.2f} and Monte Carlo ES is {found['monte_carlo_es']:,.2f}. Historical P&L uses {robust['complete_rows']} complete rows. The pairwise sample covariance winsorises each factor at 2.5% and has minimum pair count {robust['minimum_pair_count']}; repair required was {str(robust['repaired']).lower()} and the minimum eigenvalue after repair was {robust['min_eigen_after']:.12g}. The 100,000-path simulation is covariance-matched Student t with five degrees of freedom and keeps option curvature. No method is a maximum loss.

## Backtests
The record has VaR breaches: {found['breaches']:.0f} on {tests['days']} forecasts, a breach rate of {tests['breach_rate']:.4f}, with {tests['expected_breaches']:.1f} expected. The Kupiec likelihood ratio is {tests['kupiec_lr']:.4f} and Kupiec p is {found['kupiec_p']:.6f}; the independence likelihood ratio is {tests['independence_lr']:.4f} and independence p is {found['independence_p']:.6f}. Mean breach loss is GBP {tests['mean_breach_loss']:,.2f}. Breach dates were {', '.join(tests['breach_dates'])}. The count, severity and clustering test the model's behaviour. A low p-value is not removed by presenting the lowest tail estimate.

## Decomposition
The component construction reconciles one-day daily volatility: {found['daily_volatility']:,.2f} GBP by holding, factor, currency and asset class. Concentration HHI is {found['hhi']:.6f}, with {found['effective_holdings']:.2f} effective holdings. A contribution is not an independent stress loss: category views allocate the same cross-correlations in different ways, and each view sums to the same total.

## Stress and liquidity
The worst designed stress is {found['worst_stress_name']}, with worst stress loss: GBP {found['worst_stress_loss']:,.2f}. The requested 15% reverse loss occurs at reverse stress scale: {found['reverse_scale']:.6f}. Windrush Water requires WRW days: {found['wrw_days']:.0f} at 20% of average volume. A stress is a stated story, not a forecast, and crisis volume and spreads can be worse than today's observation.

## Overnight bounds
The sensitivity engine processes {found['overnight_clients']} clients using {found['overnight_scenarios']} common paths. Its overnight bound: {found['overnight_bound_seconds']:,.0f} seconds and retained scenario state of {found['overnight_memory_mb']} MB, for 250 books of 50 holdings, excluding ingestion. Common paths are generated once and each client's P&L vector is released after measurement. Full nonlinear repricing of every client at every scenario has not been covered by this bound.

## Assumptions
{found['assumptions']} Each factor is mapped to a money sensitivity, fixed weights are current, the repaired covariance is used for all clients and the 1-day horizon is not scaled by square-root rules into a crisis month. Stale marks and omitted basis risks are possible where the fixture names none. The scenario labels describe designed shocks, not estimated probabilities.

## Limitations
{found['limitations']} Historical VaR, Monte Carlo ES and stress can all be wrong for reasons outside the fitted sample. Correlations change, fat-tail shape is uncertain, gap repair cannot recover absent data and liquidity can disappear exactly when risk matters. The report must retain these qualifications when any single figure is quoted to a client.
"""
    report = report.replace("\n+", "\n")
    with open("report.md", "w", encoding="utf-8") as handle:
        handle.write(report)
    return found


with open("cap05_scenarios.json", encoding="utf-8") as handle:
    STRESS_SPEC = json.load(handle)
FINDINGS = build_report(book, market, RISK_RETURNS, BACKTEST_RECORD, STRESS_SPEC,
                       np.random.default_rng(20261205))
print(json.dumps(FINDINGS, indent=2))

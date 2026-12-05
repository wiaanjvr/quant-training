# Part 1 (reference): the engine.
import numpy as np
import pandas as pd


def _holdings(positions, prices, fx_rates, base):
    """Each holding's daily return in the base currency, its value today, and its currency."""
    held = positions.groupby(["ticker", "currency"], as_index=False)["quantity"].sum()
    tickers = list(held["ticker"])
    closes = prices.pivot(index="date", columns="ticker", values="close")
    closes.index = pd.to_datetime(closes.index)
    closes = closes.sort_index()[tickers]
    usd = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
    in_base = usd.div(usd[base], axis=0).reindex(closes.index)
    levels = (closes * in_base[list(held["currency"])].to_numpy()).dropna()
    values = levels.iloc[-1] * held.set_index("ticker")["quantity"]
    return levels.pct_change().iloc[1:], values, held.set_index("ticker")["currency"]


def portfolio_returns(positions, prices, fx_rates, base):
    """Today's weights held constant: the daily portfolio return, the weights and the total value."""
    assets, values, _ = _holdings(positions, prices, fx_rates, base)
    weights = values / values.sum()
    return assets @ weights, weights, float(values.sum())


def ewma_volatility(returns, lam=0.94):
    """The firm's EWMA volatility, annualised: seeded with the first squared return, no mean, adjust=False."""
    return np.sqrt(252 * returns.pow(2).ewm(alpha=1 - lam, adjust=False).mean())


def historical_var(returns, confidence):
    return float(-np.quantile(np.asarray(returns, dtype=float), 1 - confidence))


def expected_shortfall(returns, confidence):
    r = np.asarray(returns, dtype=float)
    return float(-r[r <= np.quantile(r, 1 - confidence)].mean())


def max_drawdown(returns):
    """The deepest fall of the growth of 1, which starts at 1 before the first return."""
    growth = np.cumprod(np.r_[1.0, 1 + np.asarray(returns, dtype=float)])
    return float(np.min(growth / np.maximum.accumulate(growth) - 1))


def risk_pack(positions, prices, fx_rates, base):
    """The weekly figures for one client, in its base currency, today's weights over every return."""
    assets, values, currency = _holdings(positions, prices, fx_rates, base)
    w = values / values.sum()
    r = assets @ w
    growth = np.cumprod(np.r_[1.0, 1 + r.to_numpy()])
    month = growth[21:] / growth[:-21] - 1             # overlapping compounded 21-day returns
    cov = assets.cov()
    return {
        "value": float(values.sum()), "returns_used": int(len(r)), "volatility": float(r.std() * np.sqrt(252)),
        "ewma_volatility": float(ewma_volatility(r).iloc[-1]), "var_99": historical_var(r, 0.99),
        "es_99": expected_shortfall(r, 0.99), "var_95_month": historical_var(month, 0.95), "max_drawdown": max_drawdown(r),
        "hhi": float((w ** 2).sum()), "top5_share": float(w.nlargest(5).sum()),
        "currency_exposure": {c: float(v) for c, v in w.groupby(currency).sum().items()},
        "contributions": w * (cov @ w) / float(w @ cov @ w),
    }


# Part 2: var_backtest, scenario_pack, sensitivities and hypothetical.

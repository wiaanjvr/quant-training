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


def test_ewma_starts_from_the_first_squared_return():
    r = pd.Series([0.01, -0.02], index=pd.bdate_range("2026-01-05", periods=2))
    expected = np.sqrt(252 * np.array([0.01 ** 2, 0.94 * 0.01 ** 2 + 0.06 * 0.02 ** 2]))
    assert np.allclose(ewma_volatility(r).to_numpy(), expected)


def test_a_first_day_loss_is_a_drawdown():
    assert abs(max_drawdown(pd.Series([-0.10, 0.05])) + 0.10) < 1e-12


def test_shortfall_lies_beyond_var():
    r = pd.Series(np.linspace(-0.05, 0.05, 101))
    assert expected_shortfall(r, 0.95) > historical_var(r, 0.95)


def test_quantities_follow_their_tickers():
    days = pd.to_datetime(["2026-01-05", "2026-01-06"])
    prices = pd.DataFrame({"date": list(days) * 2, "ticker": ["AAA"] * 2 + ["BBB"] * 2, "close": [10.0, 11.0, 20.0, 20.0]})
    fx = pd.DataFrame({"date": days, "currency": "EUR", "usd_per_unit": 1.1})
    positions = pd.DataFrame({"ticker": ["BBB", "AAA"], "quantity": [1, 2], "currency": ["USD", "USD"]})
    returns, weights, value = portfolio_returns(positions, prices, fx, "USD")
    assert abs(value - 42.0) < 1e-9 and abs(weights["AAA"] - 22 / 42) < 1e-12


holdings = pd.read_csv("holdings.csv").merge(pd.read_csv("accounts.csv"), on="account_id")
prices = pd.read_csv("prices.csv", parse_dates=["date"])
fx_rates = pd.read_csv("fx_rates.csv", parse_dates=["date"])
abiodun = holdings[holdings["client_id"] == "C030"][["ticker", "quantity", "currency"]]
pack = risk_pack(abiodun, prices, fx_rates, "USD")
for key, value in pack.items():
    print(f"{key:16s} {value if not isinstance(value, float) else round(value, 6)}" if key != "contributions" else
          f"{key:16s} {value.round(3).to_dict()}")

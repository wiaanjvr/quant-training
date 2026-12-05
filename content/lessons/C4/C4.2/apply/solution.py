import numpy as np
import pandas as pd


def base_returns(nav, fx_rates, base):
    """Daily simple returns of dollar-priced funds for an investor whose currency is `base`."""
    fx = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit")
    fx["USD"] = 1.0
    price_of_dollar = 1 / fx[base].reindex(nav.index)            # base currency paid for one dollar
    factor = price_of_dollar / price_of_dollar.shift(1)
    return ((1 + nav.pct_change()).mul(factor, axis=0) - 1).iloc[1:]


def month_ends(dates):
    """The last date of each calendar month present in `dates`."""
    return list(pd.Series(dates, index=dates).groupby([dates.year, dates.month]).max())


def _simulate(returns, targets, rebalance_dates):
    target = targets.reindex(returns.columns).to_numpy(dtype=float)
    resets = set(pd.to_datetime(list(rebalance_dates)))
    w, growth = target.copy(), 1.0
    daily, contrib = [], np.zeros(len(target))
    for date, r in zip(returns.index, returns.to_numpy(dtype=float)):
        r_p = float(w @ r)
        daily.append(r_p)
        contrib += growth * w * r
        growth *= 1 + r_p
        w = w * (1 + r) / (1 + r_p)
        if date in resets:
            w = target.copy()
    return pd.Series(daily, index=returns.index, name="portfolio"), pd.Series(contrib, index=returns.columns)


def portfolio_returns(returns, targets, rebalance_dates):
    """Daily returns with drift between rebalances."""
    return _simulate(returns, targets, rebalance_dates)[0]


def contributions(returns, targets, rebalance_dates):
    """Each holding's gain over the starting value; they add up to the compound return."""
    return _simulate(returns, targets, rebalance_dates)[1]


def test_contributions_add_up():
    dates = pd.bdate_range("2026-01-05", periods=6)
    returns = pd.DataFrame({"A": [0.02, -0.01, 0.03, 0.00, -0.02, 0.01],
                            "B": [-0.01, 0.00, 0.01, 0.02, 0.01, -0.03]}, index=dates)
    targets = pd.Series({"A": 0.6, "B": 0.4})
    total = (1 + portfolio_returns(returns, targets, [dates[2]])).prod() - 1
    assert abs(contributions(returns, targets, [dates[2]]).sum() - total) < 1e-12


def test_flat_fund_earns_the_currency():
    dates = pd.to_datetime(["2026-01-05", "2026-01-06"])
    nav = pd.DataFrame({"FLAT": [10.0, 10.0]}, index=dates)
    fx = pd.DataFrame({"date": dates, "currency": "EUR", "usd_per_unit": [1.10, 1.00]})
    got = base_returns(nav, fx, "EUR")
    assert abs(got["FLAT"].iloc[0] - (1.10 / 1.00 - 1)) < 1e-12


nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
fx_rates = pd.read_csv("fx_rates.csv", parse_dates=["date"])
targets = pd.Series({"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10})
year = base_returns(nav[targets.index], fx_rates, "EUR").loc["2025-10-31":"2026-10-30"]
resets = month_ends(year.index)
balanced_eur = float((1 + portfolio_returns(year, targets, resets)).prod() - 1)
balanced_contributions = contributions(year, targets, resets)
print(f"balanced model, EUR, last year: {balanced_eur:.4f}")
print(balanced_contributions.round(4))

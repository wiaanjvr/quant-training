import numpy as np
import pandas as pd


def period_returns(prices, frequency):
    """Simple returns from the last close of each day, week (ending Friday) or calendar month, dated by that close."""
    if frequency == "daily":
        closes = prices
    elif frequency == "weekly":
        closes = prices.groupby(prices.index.to_period("W-FRI")).tail(1)
    else:
        closes = prices.groupby([prices.index.year, prices.index.month]).tail(1)
    return closes.pct_change().iloc[1:]


def annualised_covariance(returns, periods_per_year):
    """Sample covariance (ddof=1) on the rows without gaps, annualised."""
    return returns.dropna().cov() * periods_per_year


def portfolio_volatility(weights, cov):
    """Annualised volatility, weights matched to the covariance by name."""
    unknown = set(weights.index) - set(cov.index)
    if unknown:
        raise ValueError(f"no covariance for {sorted(unknown)}")
    w = weights.reindex(cov.index, fill_value=0.0).to_numpy(dtype=float)
    return float(np.sqrt(w @ cov.to_numpy() @ w))


def usd_closes(prices, fx_rates, securities, tickers):
    """Each share's close in dollars: close times the usd_per_unit of its listing currency on the same date."""
    closes = prices.pivot(index="date", columns="ticker", values="close")
    rates = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
    currency = securities.set_index("ticker")["currency"]
    return pd.DataFrame({t: closes[t] * rates[currency[t]].reindex(closes.index) for t in tickers})


def risk_table(closes, weights):
    """Annualised volatility, number of returns and standard error for four windows and frequencies."""
    daily = period_returns(closes, "daily")
    cases = {
        "daily, 3 years": (daily, 252),
        "daily, last year": (daily[daily.index > closes.index[-1] - pd.DateOffset(years=1)], 252),
        "weekly, 3 years": (period_returns(closes, "weekly"), 52),
        "monthly, 3 years": (period_returns(closes, "monthly"), 12),
    }
    rows = {}
    for name, (returns, per_year) in cases.items():
        vol = portfolio_volatility(weights, annualised_covariance(returns, per_year))
        n = len(returns.dropna())
        rows[name] = {"volatility": vol, "returns": n, "standard_error": vol / np.sqrt(2 * (n - 1))}
    return pd.DataFrame.from_dict(rows, orient="index")


weights = pd.read_csv("okafor_weights.csv").set_index("ticker")["weight"]
closes = usd_closes(pd.read_csv("prices.csv", parse_dates=["date"]), pd.read_csv("fx_rates.csv", parse_dates=["date"]),
                    pd.read_csv("securities.csv"), list(weights.index))
print(risk_table(closes, weights).round(4))

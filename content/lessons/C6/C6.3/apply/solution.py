import numpy as np
import pandas as pd
from scipy import stats


def base_returns(positions, prices, fx_rates, base):
    """Each holding's daily return in the base currency, and its value in the base currency on the last date."""
    closes = prices.pivot(index="date", columns="ticker", values="close")
    usd = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit")
    usd["USD"] = 1.0
    in_base = pd.DataFrame({row.ticker: closes[row.ticker] * usd[row.currency] / usd[base]
                            for row in positions.itertuples()})
    values = in_base.iloc[-1] * positions.set_index("ticker")["quantity"]
    return in_base.pct_change().iloc[1:], values


def historical(r, confidence):
    return float(-np.quantile(r, 1 - confidence))


def parametric(r, confidence, horizon=1):
    return float(stats.norm.ppf(confidence) * r.std() * np.sqrt(horizon))


prices = pd.read_csv("prices.csv", parse_dates=["date"])
fx_rates = pd.read_csv("fx_rates.csv", parse_dates=["date"])
holdings = pd.read_csv("holdings.csv").merge(pd.read_csv("accounts.csv"), on="account_id")
positions = holdings[holdings["client_id"] == "C022"].groupby(["ticker", "currency"], as_index=False)["quantity"].sum()

returns, values = base_returns(positions, prices, fx_rates, "USD")
total = float(values.sum())
portfolio = returns @ (values / total)[returns.columns]
month = (1 + portfolio).rolling(21).apply(np.prod, raw=True).dropna() - 1

FINDINGS = {
    "value": total,
    "day95_historical": historical(portfolio, 0.95),
    "day95_parametric": parametric(portfolio, 0.95),
    "day99_historical": historical(portfolio, 0.99),
    "day99_parametric": parametric(portfolio, 0.99),
    "month95_historical": historical(month, 0.95),
    "month95_parametric": parametric(portfolio, 0.95, 21),
    "day99_last_year": historical(portfolio.iloc[-261:], 0.99),
    "reason": "fat tails",
}
FINDINGS["month95_historical_usd"] = FINDINGS["month95_historical"] * total
FINDINGS["month95_parametric_usd"] = FINDINGS["month95_parametric"] * total
for key, value in FINDINGS.items():
    print(f"{key:24s} {value:,.4f}" if isinstance(value, float) else f"{key:24s} {value}")

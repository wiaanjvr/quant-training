import numpy as np
import pandas as pd


def currency_volatility(fx, window=63):
    """Annualised rolling volatility of each currency's daily change against the dollar."""
    rates = fx.copy()
    rates["date"] = pd.to_datetime(rates["date"])
    wide = rates.pivot(index="date", columns="currency", values="usd_per_unit").sort_index()
    returns = wide.pct_change(fill_method=None).iloc[1:]
    return returns.rolling(window).std() * np.sqrt(252)


fx = pd.read_csv("fx_rates.csv")
print(currency_volatility(fx).iloc[-1].round(4))

import numpy as np
import pandas as pd


def currency_volatility(fx, window=63):
    """Annualised rolling volatility of each currency's daily change against the dollar."""
    ...


fx = pd.read_csv("fx_rates.csv")
print(fx.head())

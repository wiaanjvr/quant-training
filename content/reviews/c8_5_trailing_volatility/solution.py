import numpy as np
import pandas as pd


def trailing_volatility(levels, window):
    """Annualised volatility of daily simple returns over the `window` returns ending on each date."""
    returns = levels.pct_change().iloc[1:]
    return (returns.rolling(window).std() * np.sqrt(252)).iloc[window - 1:]


index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
vol = trailing_volatility(index, 63)
print(f"Highest 63-day trailing volatility: {vol.max():.3f} on {vol.idxmax().date()}")

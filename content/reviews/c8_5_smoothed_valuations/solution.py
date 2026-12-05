import numpy as np
import pandas as pd


def autocorrelations(returns, max_lag):
    """Sample autocorrelations at lags 1 to max_lag, about the full-sample mean."""
    x = np.array(returns, dtype=float)
    d = x - x.mean()
    total = (d * d).sum()
    return pd.Series({k: (d[k:] * d[:-k]).sum() / total for k in range(1, max_lag + 1)})


halsey = pd.read_csv("halsey_monthly.csv")["return"]
acf = autocorrelations(halsey, 6)
band = 1.96 / np.sqrt(len(halsey))
print(acf.round(3).to_dict())
print(f"Lags outside +/-{band:.3f}: {[k for k, value in acf.items() if abs(value) > band]}")

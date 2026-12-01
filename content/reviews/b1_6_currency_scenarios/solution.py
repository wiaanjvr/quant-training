import numpy as np
import pandas as pd


def fx_scenarios(Sigma, n, rng):
    """n simulated days of EUR, GBP and ZAR returns against the dollar, with covariance Sigma."""
    L = np.linalg.cholesky(Sigma)
    return rng.standard_normal((n, Sigma.shape[0])) @ L.T


def dollar_pnl(scenarios, values_usd):
    """Each scenario's gain or loss in US dollars."""
    return scenarios @ np.asarray(values_usd, dtype=float)


rates = pd.read_csv("fx_rates.csv").pivot(index="date", columns="currency", values="usd_per_unit")[["EUR", "GBP", "ZAR"]]
Sigma = rates.pct_change(fill_method=None).iloc[1:].cov().to_numpy()
pnl = dollar_pnl(fx_scenarios(Sigma, 1000, np.random.default_rng(20261201)), [2_400_000, 1_900_000, 1_150_000])
print("one-day spread, USD:", round(float(pnl.std(ddof=1))), "| worst of 1,000:", round(float(pnl.min())))

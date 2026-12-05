import numpy as np
import pandas as pd


def shrink_to_constant_correlation(cov, intensity):
    """(1 - intensity) cov + intensity F, F with cov's variances and the average correlation everywhere else."""
    pass


securities = pd.read_csv("securities.csv")
gbp = sorted(securities.loc[securities["currency"] == "GBP", "ticker"])
prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
cov = prices[gbp].pct_change().iloc[-126:].cov() * 252
w = np.full(len(gbp), 1 / len(gbp))

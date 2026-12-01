import numpy as np
import pandas as pd


def pca(X):
    """(variances, components, scores) from the SVD of the centred returns; components as columns."""
    ...


def explained_ratio(variances):
    """Each component's share of the total variance."""
    ...


def components_needed(variances, threshold):
    """The smallest number of leading components whose shares reach the threshold."""
    ...


# Try your functions here. Run executes this file; Submit assesses the functions.
tickers = list(pd.read_csv("equity_sleeve.csv")["ticker"])
closes = pd.read_csv("prices.csv").pivot(index="date", columns="ticker", values="close")[tickers]
X = closes.pct_change(fill_method=None).iloc[1:].to_numpy()        # the forty names of the equity sleeve

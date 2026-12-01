import numpy as np
import pandas as pd


def pca(X):
    """(variances, components, scores) from the SVD of the centred returns; components as columns."""
    X = np.asarray(X, dtype=float)
    centred = X - X.mean(axis=0)
    _, singular, Vt = np.linalg.svd(centred, full_matrices=False)
    variances = singular**2 / (len(X) - 1)
    components = Vt.T * np.where(Vt.sum(axis=1) < 0, -1.0, 1.0)
    return variances, components, centred @ components


def explained_ratio(variances):
    """Each component's share of the total variance."""
    variances = np.asarray(variances, dtype=float)
    return variances / variances.sum()


def components_needed(variances, threshold):
    """The smallest number of leading components whose shares reach the threshold."""
    cumulative = np.cumsum(explained_ratio(variances))
    return int(np.argmax(cumulative >= threshold - 1e-12)) + 1


# Try your functions here. Run executes this file; Submit assesses the functions.
tickers = list(pd.read_csv("equity_sleeve.csv")["ticker"])
closes = pd.read_csv("prices.csv").pivot(index="date", columns="ticker", values="close")[tickers]
X = closes.pct_change(fill_method=None).iloc[1:].to_numpy()        # the forty names of the equity sleeve
variances, components, scores = pca(X)
print("first five shares:", explained_ratio(variances)[:5].round(3))
print("components for 80% and 90%:", components_needed(variances, 0.8), components_needed(variances, 0.9))

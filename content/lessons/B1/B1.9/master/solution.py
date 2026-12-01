# Assessment: which components survive a change of regime.
import numpy as np
import pandas as pd


def _pca(X):
    """Variances (ddof=1, largest first) and signed unit components (columns) of X's rows."""
    centred = X - X.mean(axis=0)
    _, singular, Vt = np.linalg.svd(centred, full_matrices=False)
    return singular**2 / (len(X) - 1), Vt.T * np.where(Vt.sum(axis=1) < 0, -1.0, 1.0)


def pca_by_regime(X, labels):
    """One (variances, components) pair per distinct label, from that label's days alone."""
    X, labels = np.asarray(X, dtype=float), np.asarray(labels)
    return {label: _pca(X[labels == label]) for label in np.unique(labels)}


def alignment(Va, Vb, k):
    """|va_i . vb_i| for each of the first k components."""
    return np.abs((Va[:, :k] * Vb[:, :k]).sum(axis=0))


def subspace_overlap(Va, Vb, columns):
    """The mean squared cosine of the principal angles between the spans of the chosen columns."""
    M = Va[:, columns].T @ Vb[:, columns]
    return float((M**2).sum() / len(columns))


tickers = list(pd.read_csv("equity_sleeve.csv")["ticker"])
closes = pd.read_csv("prices.csv").pivot(index="date", columns="ticker", values="close")[tickers]
returns = closes.pct_change(fill_method=None).iloc[1:]
labels = pd.read_csv("regimes.csv").set_index("date")["regime"].reindex(returns.index).to_numpy()
X = returns.to_numpy()

_, full = _pca(X)
for regime, (variances, components) in pca_by_regime(X, labels).items():
    print(f"{regime:>16}: {int((labels == regime).sum())} days, first component's share {variances[0] / variances.sum():.3f},",
          "alignment", alignment(full, components, 5).round(2), "| overlap of components 2 to 5:",
          round(subspace_overlap(full, components, [1, 2, 3, 4]), 2))

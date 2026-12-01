# Eleanor's page: explained_table, scree_chart, market_check and leading_names.
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def _components(X):
    """Signed components (columns), variances and scores from the SVD of the centred returns."""
    centred = X - X.mean(axis=0)
    _, singular, Vt = np.linalg.svd(centred, full_matrices=False)
    components = Vt.T * np.where(Vt.sum(axis=1) < 0, -1.0, 1.0)
    return components, singular**2 / (len(X) - 1), centred @ components


def explained_table(X):
    """Each component's daily variance, its share of the total, and the cumulative share."""
    _, variances, _ = _components(X)
    ratio = variances / variances.sum()
    labels = [f"PC{i}" for i in range(1, len(variances) + 1)]
    return pd.DataFrame({"variance": variances, "ratio": ratio, "cumulative": np.cumsum(ratio)}, index=labels)


def scree_chart(table, k=10):
    """The first k shares as bars and the cumulative share as a line, on an axis from zero."""
    fig, ax = plt.subplots(figsize=(7, 4))
    positions = np.arange(1, k + 1)
    ax.bar(positions, table["ratio"].iloc[:k], color="#4FA89A", label="share of variance")
    ax.plot(positions, table["cumulative"].iloc[:k], color="#C9A45C", marker="o", label="cumulative share")
    ax.set_ylim(0, 1.05)
    ax.set_xticks(positions)
    ax.set_title("Forty names: share of variance by principal component")
    ax.set_xlabel("Principal component")
    ax.set_ylabel("Share of total variance")
    ax.legend()
    return fig


def market_check(X, index_returns):
    """The first component's correlation with the index, and the share of its loadings that are positive."""
    components, _, scores = _components(X)
    return float(np.corrcoef(scores[:, 0], index_returns)[0, 1]), float((components[:, 0] > 0).mean())


def leading_names(X, tickers, component, m=5):
    """The m names with the largest loadings in absolute value on a component, with their signed loadings."""
    components, _, _ = _components(X)
    loadings = components[:, component - 1]
    order = np.argsort(-np.abs(loadings))[:m]
    return [(tickers[i], float(loadings[i])) for i in order]


tickers = list(pd.read_csv("equity_sleeve.csv")["ticker"])
closes = pd.read_csv("prices.csv").pivot(index="date", columns="ticker", values="close")[tickers]
returns = closes.pct_change(fill_method=None).iloc[1:]
index_returns = pd.read_csv("index.csv").set_index("date")["level"].pct_change().reindex(returns.index).to_numpy()
X = returns.to_numpy()

table = explained_table(X)
print(table.head().round(4))
print("components to 80%:", int((table["cumulative"] < 0.8 - 1e-12).sum() + 1))
print("market check:", market_check(X, index_returns))
for component in (2, 3, 5):
    print(f"PC{component}:", [(t, round(v, 3)) for t, v in leading_names(X, tickers, component, 4)])
scree_chart(table, 15)

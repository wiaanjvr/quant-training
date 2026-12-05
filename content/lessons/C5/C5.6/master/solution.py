import cvxpy as cp
import numpy as np
import pandas as pd

DELTA, CAP, TAU, LAMBDA, WINDOW = 4.0, 0.10, 0.02, 0.5, 252


def optimise(mu, S):
    """The firm's optimiser: maximise mu'w - delta/2 w'Sw, fully invested, long-only, each share at most 10%."""
    w = cp.Variable(len(mu))
    cp.Problem(cp.Maximize(mu @ w - DELTA / 2 * cp.quad_form(w, cp.psd_wrap(S))),
               [cp.sum(w) == 1, w >= 0, w <= CAP]).solve()
    return np.clip(w.value, 0.0, CAP)


def constant_correlation(S):
    sd = np.sqrt(np.diag(S))
    n = len(S)
    rbar = ((S / np.outer(sd, sd)).sum() - n) / (n * (n - 1))
    F = rbar * np.outer(sd, sd)
    np.fill_diagonal(F, np.diag(S))
    return F


def quarter_ends(index):
    """Last business day of each calendar quarter in the index, with at least WINDOW returns up to it."""
    dates = pd.Series(index, index=index)
    last = dates.groupby([index.year, index.quarter]).max()
    return [d for d in last if d == d + pd.offsets.BQuarterEnd(0) and index.get_loc(d) + 1 >= WINDOW]


def recommendations(returns, priors, method, rng=None, n_resamples=100):
    """One row of weights per quarter end, each from the 252 returns ending that day only."""
    rows = {}
    for q in quarter_ends(returns.index):
        window = returns.loc[:q].iloc[-WINDOW:]
        X = window.to_numpy(dtype=float)
        if method == "naive":
            w = optimise(X.mean(axis=0) * 252, np.cov(X, rowvar=False) * 252)
        elif method == "shrunk":
            mu = X.mean(axis=0) * 252
            se = X.std(axis=0, ddof=1) * np.sqrt(252) / np.sqrt(len(X) / 252)
            B = se ** 2 / (se ** 2 + TAU ** 2)
            prior = priors.loc[q].reindex(returns.columns).to_numpy(dtype=float)
            S = np.cov(X, rowvar=False) * 252
            w = optimise(B * prior + (1 - B) * mu, (1 - LAMBDA) * S + LAMBDA * constant_correlation(S))
        elif method == "resampled":
            total = np.zeros(X.shape[1])
            for _ in range(n_resamples):
                drawn = X[rng.integers(0, len(X), len(X))]
                total += optimise(drawn.mean(axis=0) * 252, np.cov(drawn, rowvar=False) * 252)
            w = total / n_resamples
        else:
            raise ValueError(f"unknown method {method!r}")
        rows[q] = w
    return pd.DataFrame.from_dict(rows, orient="index", columns=returns.columns)


def mean_turnover(recs):
    return float(recs.diff().abs().sum(axis=1).iloc[1:].mean())


securities = pd.read_csv("securities.csv")
tickers = sorted(securities.loc[securities["currency"] == "USD", "ticker"])
prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
returns = prices[tickers].pct_change().iloc[1:]
priors = pd.read_csv("equilibrium_quarterly.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="expected_return")

recs = {"naive": recommendations(returns, priors, "naive"),
        "shrunk": recommendations(returns, priors, "shrunk"),
        "resampled": recommendations(returns, priors, "resampled", rng=np.random.default_rng(20261201), n_resamples=100)}
turnover = {name: mean_turnover(r) for name, r in recs.items()}
FINDINGS = {
    "turnover_naive": turnover["naive"],
    "turnover_shrunk": turnover["shrunk"],
    "turnover_resampled": turnover["resampled"],
    "replaced_shrunk": turnover["shrunk"] / 2,
    "holdings_shrunk": int((recs["shrunk"].iloc[-1] > 1e-4).sum()),
    "most_stable": min(turnover, key=turnover.get),
    "advice": (
        "Shrinking the means towards the equilibrium prior and the covariance towards constant correlation cuts the "
        "quarterly churn to about a third of the naive optimiser's. It is stable because it rests mostly on the committee's "
        "prior and a covariance window; that is an assumption to state, not evidence of better returns."
    ),
}
print({k: v for k, v in FINDINGS.items() if k != "advice"})

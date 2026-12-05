# Explore: the firm's quarterly optimiser and its remedies. Nothing here is graded.
import cvxpy as cp
import numpy as np
import pandas as pd

quarter = "2026-09-30"   # a quarter end from 2024-12-31 to 2026-09-30
tau = None               # None: historical means; a number: shrink them towards equilibrium with this prior sd
intensity = 0.0          # covariance shrinkage towards constant correlation, 0 to 1
kappa = 0.0              # size of the ellipsoidal uncertainty set, in standard errors
perturb = 0.0            # move every historical mean by this many standard errors, up or down at random (seeded)
noise_corr = 0.0         # add symmetric noise of this size to the correlations, as a stitched matrix would
repair = False           # repair a broken correlation matrix by B1.6's eigenvalue clipping

securities = pd.read_csv("securities.csv")
tickers = sorted(securities.loc[securities["currency"] == "USD", "ticker"])
prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
returns = prices[tickers].pct_change().iloc[1:]
prior = pd.read_csv("equilibrium_quarterly.csv", parse_dates=["date"]).pivot(
    index="date", columns="ticker", values="expected_return")[tickers]
ends = list(prior.index)


def covariance(win):
    sd = win.std().to_numpy() * np.sqrt(252)
    R = win.corr().to_numpy()
    if noise_corr:
        rng = np.random.default_rng(20261201)
        E = rng.uniform(-noise_corr, noise_corr, R.shape)
        R = np.clip(R + (E + E.T) / 2, -1, 1)
        np.fill_diagonal(R, 1.0)
        if repair:
            values, vectors = np.linalg.eigh(R)
            R = vectors @ np.diag(np.maximum(values, 1e-6)) @ vectors.T
            R = R / np.sqrt(np.outer(np.diag(R), np.diag(R)))
    S = np.outer(sd, sd) * R
    rbar = (R.sum() - len(R)) / (len(R) * (len(R) - 1))
    F = rbar * np.outer(sd, sd)
    np.fill_diagonal(F, sd ** 2)
    return (1 - intensity) * S + intensity * F


def recommend(q, shake=perturb):
    win = returns.loc[:q].iloc[-252:]
    mu = win.mean() * 252
    se = win.std() * np.sqrt(252) / np.sqrt(len(win) / 252)
    if shake:
        mu = mu + shake * se * np.random.default_rng(20261202).choice([-1.0, 1.0], len(mu))
    if tau is not None:
        B = se ** 2 / (se ** 2 + tau ** 2)
        mu = B * prior.loc[q] + (1 - B) * mu
    S = covariance(win)
    smallest = np.linalg.eigvalsh(S).min()
    if smallest <= 0:
        print(f"{q.date()}: the covariance matrix has an eigenvalue of {smallest:.4f}; no set of returns could have it, "
              "and the problem is not convex. Set repair = True.")
        return None
    w = cp.Variable(len(tickers))
    objective = mu.to_numpy() @ w - 2.0 * cp.quad_form(w, cp.psd_wrap(S)) - kappa * cp.norm(cp.multiply(se.to_numpy(), w))
    cp.Problem(cp.Maximize(objective), [cp.sum(w) == 1, w >= 0, w <= 0.10]).solve(solver=cp.CLARABEL)
    return pd.Series(np.clip(w.value, 0, None), index=tickers)


q = pd.Timestamp(quarter)
now = recommend(q)
if now is not None:
    held = now[now > 1e-4].sort_values(ascending=False)
    print(f"{q.date()}: {len(held)} holdings: " + ", ".join(f"{t} {x:.1%}" for t, x in held.items()))
    if ends.index(q) > 0:
        before = recommend(ends[ends.index(q) - 1])
        if before is not None:
            print(f"turnover from the previous quarter end: {(now - before).abs().sum():.3f}")
    if perturb:
        print(f"turnover against the same quarter with unperturbed means: {(now - recommend(q, 0.0)).abs().sum():.3f}")

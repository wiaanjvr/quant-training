import cvxpy as cp
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import leaves_list, linkage
from scipy.spatial.distance import squareform


def hrp_weights(cov):
    """Hierarchical risk parity as the firm defines it."""
    S = cov.to_numpy(dtype=float)
    sd = np.sqrt(np.diag(S))
    d = np.sqrt(np.clip((1 - S / np.outer(sd, sd)) / 2, 0, None))
    np.fill_diagonal(d, 0.0)
    order = list(leaves_list(linkage(squareform(d, checks=False), method="single")))

    def part_variance(idx):
        iv = 1 / np.diag(S)[idx]
        iv = iv / iv.sum()
        return iv @ S[np.ix_(idx, idx)] @ iv

    w = np.ones(len(S))
    clusters = [order]
    while clusters:
        halves = []
        for c in clusters:
            if len(c) < 2:
                continue
            left, right = c[: len(c) // 2], c[len(c) // 2:]
            vl, vr = part_variance(left), part_variance(right)
            alpha = 1 - vl / (vl + vr)
            w[left] *= alpha
            w[right] *= 1 - alpha
            halves += [left, right]
        clusters = halves
    return pd.Series(w, index=cov.index)


def erc_weights(S):
    n = len(S)
    y = 1 / np.sqrt(np.diag(S))
    for _ in range(100):
        step = np.linalg.solve(S + np.diag(1 / (n * y ** 2)), S @ y - 1 / (n * y))
        t = 1.0
        while np.any(y - t * step <= 0):
            t /= 2
        y = y - t * step
        if np.abs(step).max() < 1e-15:
            break
    return y / y.sum()


def min_variance(S):
    w = cp.Variable(len(S))
    cp.Problem(cp.Minimize(cp.quad_form(w, cp.psd_wrap(S))), [cp.sum(w) == 1, w >= 0]).solve()
    return np.clip(w.value, 0.0, None)


def construction_table(returns, split):
    first, second = returns.iloc[:split], returns.iloc[split:]
    cov1 = first.cov() * 252
    S1, S2 = cov1.to_numpy(), second.cov().to_numpy() * 252
    n = len(S1)
    iv = 1 / np.sqrt(np.diag(S1))
    portfolios = {"equal": np.full(n, 1 / n), "inverse_vol": iv / iv.sum(), "erc": erc_weights(S1),
                  "hrp": hrp_weights(cov1).to_numpy(), "min_variance": min_variance(S1)}
    rows = {}
    for name, w in portfolios.items():
        g = S1 @ w
        rows[name] = {"in_sample_vol": np.sqrt(w @ g), "out_of_sample_vol": np.sqrt(w @ S2 @ w),
                      "effective_n": 1 / (w ** 2).sum(), "largest_share": (w * g / (w @ g)).max()}
    return pd.DataFrame(rows).T


securities = pd.read_csv("securities.csv").set_index("ticker")
closes = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
fx["USD"] = 1.0
usd = closes * fx[securities.loc[closes.columns, "currency"]].to_numpy()
returns = usd.pct_change().iloc[1:]

table = construction_table(returns, 391)
print(table.round(4))
held = min_variance(returns.iloc[:391].cov().to_numpy() * 252)

FINDINGS = {
    "equal_out": float(table.loc["equal", "out_of_sample_vol"]),
    "hrp_out": float(table.loc["hrp", "out_of_sample_vol"]),
    "min_variance_out": float(table.loc["min_variance", "out_of_sample_vol"]),
    "min_variance_holdings": int((held > 1e-6).sum()),
    "hrp_effective_n": float(table.loc["hrp", "effective_n"]),
    "advice": "Every method that uses the covariance was calmer than equal weight in the second half, and minimum "
              "variance calmest, but it held nineteen shares with nearly a fifth in one. One split of three years is a "
              "single test, and none of these methods looks at expected returns, so the comparison says nothing about "
              "which would have earned more.",
}
print(FINDINGS)

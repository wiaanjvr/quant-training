"""C5.6 (Robust optimisation): every figure the lesson quotes. The 24 USD-listed shares, quarterly re-estimation on
the 252 returns ending at each of the eight quarter ends 2024-12-31 to 2026-09-30 (c5_definitions.md section 8);
delta 4, long-only, 10% cap; priors from equilibrium_quarterly.csv (gen_c56.py); tau 0.02; lambda 0.5."""
import numpy as np
import pandas as pd

from c5b_common import (CAP, DELTA, LESSONS, estimates, quarter_ends, robust_objective, robust_qp, shrink_covariance,
                        shrink_means, standard_errors, usd_returns, utility_qp)

r = usd_returns()
T = list(r.columns)
qe = quarter_ends(r.index)
pri = pd.read_csv(LESSONS / "C5.6/files/equilibrium_quarterly.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="expected_return")[T]


def turnover_path(W):
    W = np.array(W)
    return np.abs(np.diff(W, axis=0)).sum(axis=1)


rows = {"naive": [], "shrunk_mu": [], "shrunk": [], "robust1": [], "robust2": [], "robust3": [], "equilibrium": []}
info = []
for q in qe:
    win = r.loc[:q].iloc[-252:]
    mu, S = estimates(win)
    se = standard_errors(win)
    post = shrink_means(mu, se, pri.loc[q], 0.02)
    m, Sv, sv = mu.to_numpy(), S.to_numpy(), se.to_numpy()
    rows["naive"].append(utility_qp(m, Sv))
    rows["shrunk_mu"].append(utility_qp(post.to_numpy(), Sv))
    rows["shrunk"].append(utility_qp(post.to_numpy(), shrink_covariance(Sv, 0.5)))
    for k in (1, 2, 3):
        rows[f"robust{k}"].append(robust_qp(m, Sv, sv, DELTA, k, CAP))
    rows["equilibrium"].append(utility_qp(pri.loc[q].to_numpy(), Sv))
    B = se ** 2 / (se ** 2 + 0.02 ** 2)
    info.append((q.date(), mu.min(), mu.max(), se.min(), se.max(), B.min(), B.max()))

print("quarter, mu range, se range, B range")
for x in info:
    print(x)
for k, W in rows.items():
    to = turnover_path(W)
    W = np.array(W)
    print(f"{k:12s} mean turnover {to.mean():.3f} (replaced {to.mean() / 2:.1%}) path {to.round(2)} holdings {(W > 1e-4).sum(axis=1)}")

last = qe[-1]
win = r.loc[:last].iloc[-252:]
mu, S = estimates(win)
se = standard_errors(win)
naive_last = pd.Series(rows["naive"][-1], index=T)
print("naive weights at", last.date(), naive_last[naive_last > 1e-4].round(4).to_dict())
print("naive previous", pd.Series(rows["naive"][-2], index=T)[lambda x: x > 1e-4].round(4).to_dict())
print("latest window: annual vol range", (win.std() * np.sqrt(252)).min(), (win.std() * np.sqrt(252)).max())
print("latest window: hist mean range", mu.min(), mu.max(), "median", mu.median())
print("prior range", pri.loc[last].min(), pri.loc[last].max())
post = shrink_means(mu, se, pri.loc[last], 0.02)
print("posterior range", post.min(), post.max())
B = se ** 2 / (se ** 2 + 0.02 ** 2)
print("weight on data 1 - B: range", (1 - B).min(), (1 - B).max())
# robust objective at kappa = 2 for the latest window
w2 = rows["robust2"][-1]
print("robust k=2 objective", robust_objective(w2, mu.to_numpy(), S.to_numpy(), se.to_numpy(), DELTA, 2), "holdings", (w2 > 1e-4).sum())
print("naive objective", robust_objective(rows["naive"][-1], mu.to_numpy(), S.to_numpy(), se.to_numpy(), DELTA, 0))
# a shrunk covariance's effect on minimum variance? and the constant correlation
Sv = S.to_numpy()
sd = np.sqrt(np.diag(Sv)); R = Sv / np.outer(sd, sd); n = len(R)
print("average pairwise correlation", (R.sum() - n) / (n * (n - 1)))
ev = np.linalg.eigvalsh(Sv); evs = np.linalg.eigvalsh(shrink_covariance(Sv, 0.5))
print("condition number sample", ev.max() / ev.min(), "shrunk", evs.max() / evs.min())

# Methods that use no expected returns, or only historical ones, for the comparison table (C5.2, C5.3)
from c5_common import hrp, max_sharpe_box  # noqa: E402
from c5b_common import usd_3m  # noqa: E402

y3 = usd_3m()
extra = {"equal weight": [], "HRP": [], "max Sharpe (historical)": []}
for q in qe:
    win = r.loc[:q].iloc[-252:]
    mu, S = estimates(win)
    extra["equal weight"].append(np.full(len(T), 1 / len(T)))
    extra["HRP"].append(hrp(S.to_numpy()))
    extra["max Sharpe (historical)"].append(max_sharpe_box(mu.to_numpy(), S.to_numpy(), float(y3.loc[q]), upper=CAP))
for k, W in extra.items():
    to = turnover_path(W)
    W = np.array(W)
    print(f"{k:24s} mean turnover {to.mean():.3f} (replaced {to.mean() / 2:.1%}) path {to.round(2)} holdings {(W > 1e-4).sum(axis=1)} max weight {W.max():.3f}")

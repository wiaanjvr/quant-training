import numpy as np
import pandas as pd
from scipy import stats

import c8bref as ref
from qcheck import walk_forward_splits

T = pd.read_csv(ref.HERE / "out" / "founder_variations.csv", parse_dates=["date"]).set_index("date")
IS, OOS = T.iloc[:33], T.iloc[33:]
sh = T.apply(ref.ann_sharpe); shi = IS.apply(ref.ann_sharpe); sho = OOS.apply(ref.ann_sharpe)
print(pd.DataFrame({"full": sh, "is": shi, "oos": sho}).round(3).to_string())
best = shi.idxmax(); print("best IS", best, round(shi[best], 4), "its OOS", round(sho[best], 4), "full", round(sh[best], 4))
print("IS-OOS rank corr", round(stats.spearmanr(shi, sho)[0], 3), "mean OOS of all", round(sho.mean(), 3))
print("IS sharpe mean", shi.mean(), "sd", shi.std())
# expected max of 30 independent t_{32} times sqrt(12/33)
n, N = 33, 30
x = np.linspace(-10, 10, 200001)
F = stats.t.cdf(x, n - 1); f = stats.t.pdf(x, n - 1)
dens = N * F ** (N - 1) * f
emax = np.trapezoid(x * dens, x); e2 = np.trapezoid(x ** 2 * dens, x)
scale = np.sqrt(12 / n)
print("E[max of 30 independent] annual", emax * scale, "sd", np.sqrt(e2 - emax ** 2) * scale)
# sign-flip permutation preserving correlation
rng = np.random.default_rng(20261216)
X = IS.to_numpy()
B = 5000
mx = np.empty(B)
for b in range(B):
    s = rng.choice([-1.0, 1.0], size=(n, 1))
    Y = X * s
    mx[b] = (Y.mean(0) / Y.std(0, ddof=1)).max() * np.sqrt(12)
print("sign-flip mean max", mx.mean(), "p of best", (mx >= shi[best]).mean())
# DSR
srs = shi / np.sqrt(12)
sr = srs[best]; V = srs.var(ddof=1); g = 0.5772156649015329
sr0 = np.sqrt(V) * ((1 - g) * stats.norm.ppf(1 - 1 / N) + g * stats.norm.ppf(1 - 1 / (N * np.e)))
r = IS[best]
sk = stats.skew(r); ku = stats.kurtosis(r, fisher=False)
dsr = stats.norm.cdf((sr - sr0) * np.sqrt(n - 1) / np.sqrt(1 - sk * sr + (ku - 1) / 4 * sr ** 2))
print("per-period best sr", sr, "V", V, "SR0", sr0, "annual SR0", sr0 * np.sqrt(12), "skew", sk, "kurt", ku, "DSR", dsr)
# PSR against 0 (single test)
psr = stats.norm.cdf(sr * np.sqrt(n - 1) / np.sqrt(1 - sk * sr + (ku - 1) / 4 * sr ** 2))
print("PSR vs 0", psr)
# walk-forward from qcheck
for train, test in ((24, 6), (24, 1), (12, 3)):
    oos = []
    for tr, te in walk_forward_splits(list(T.index), train, test):
        choice = T.loc[tr].apply(ref.ann_sharpe).idxmax()
        oos.append(T.loc[te, choice])
    o = pd.concat(oos)
    print("walk-forward", train, test, "months", len(o), "from", o.index[0].date(), "sharpe", round(ref.ann_sharpe(o), 4), "untested", len(T) - train - len(o))

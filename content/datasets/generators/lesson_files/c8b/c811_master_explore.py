import numpy as np
import pandas as pd
from scipy import stats
import c8bref as ref
from qcheck import walk_forward_splits

d, fx = ref.dual_listing()
disc = ref.parity_discount(d["HOPL"], d["HONV"], fx["GBP"], fx["EUR"])
usd = pd.DataFrame({"HOPL": d["HOPL"] * fx["GBP"].reindex(d.index), "HONV": d["HONV"] * fx["EUR"].reindex(d.index)})
G = ref.grid_returns(disc, usd, ref.pair_grid())
sh = G.apply(lambda c: ref.ann_sharpe(c, 252))
print(sh.sort_values().round(3).to_string())
best = sh.idxmax(); print("best", best, sh[best])
# DSR over full sample
srs = G.apply(lambda c: c.mean() / c.std(ddof=1)); N = len(srs); T = len(G)
sr = srs[best]; V = srs.var(ddof=1); g = 0.5772156649015329
sr0 = np.sqrt(V) * ((1 - g) * stats.norm.ppf(1 - 1 / N) + g * stats.norm.ppf(1 - 1 / (N * np.e)))
x = G[best]; sk = stats.skew(x); ku = stats.kurtosis(x, fisher=False)
dsr = stats.norm.cdf((sr - sr0) * np.sqrt(T - 1) / np.sqrt(1 - sk * sr + (ku - 1) / 4 * sr ** 2))
print("DSR", dsr, "SR0 annual", sr0 * np.sqrt(252), "skew", sk, "kurt", ku)
oos = []
for tr, te in walk_forward_splits(list(G.index), 252, 63):
    c = G.loc[tr].apply(lambda col: ref.ann_sharpe(col, 252)).idxmax()
    oos.append(G.loc[te, c])
o = pd.concat(oos)
print("wf sharpe", ref.ann_sharpe(o, 252), "days", len(o), "untested", len(G) - 252 - len(o))
pre, hold = G.iloc[:-126], G.iloc[-126:]
c = pre.apply(lambda col: ref.ann_sharpe(col, 252)).idxmax()
print("holdout choice", c, "pre sharpe", ref.ann_sharpe(pre[c], 252), "holdout sharpe", ref.ann_sharpe(hold[c], 252), "holdout from", hold.index[0].date())
print("zero cols?", (G.std() == 0).sum())

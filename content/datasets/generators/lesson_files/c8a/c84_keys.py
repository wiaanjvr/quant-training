"""C8.4 keys on signal_panel.parquet: IC statistics and decay (Implement), neutralisation and Fama-MacBeth (Apply), the
2x3 founder factor and its spanning test (Master)."""
import numpy as np, pandas as pd
from scipy import stats
import c8ref as R
P = pd.read_parquet("out/signal_panel.parquet")
F = pd.read_csv("/Users/wiaanjvr/Documents/quant-training/content/lessons/C4/C4.8/files/factors_monthly.csv", parse_dates=["date"]).set_index("date")
for col in ("signal", "score"):
    ic = R.ic_series(P, col)
    print(col, "IC mean %.5f sd %.5f icir %.4f t %.3f nw %.3f n %d" % (ic.mean(), ic.std(), ic.mean() / ic.std(), R.t_stat(ic), R.nw_t(ic), len(ic)))
dates = sorted(P.date.unique()); pos = {d: k for k, d in enumerate(dates)}
for h in (1, 2, 3, 6, 12):
    vals = []
    for d in dates:
        k = pos[d] + h - 1
        if k >= len(dates): continue
        g = P[(P.date == d) & P.signal.notna()][["company_id", "signal"]]
        later = P[P.date == dates[k]].set_index("company_id")["next_return"]
        g = g.assign(r=g.company_id.map(later)).dropna()
        vals.append(g.signal.corr(g.r, method="spearman"))
    vals = pd.Series(vals); print("h", h, round(vals.mean(), 5), round(R.t_stat(vals), 2), len(vals))
f = P.assign(size=np.log(P.mcap), value=np.log(P.bm), quality=P.roe)
P["neut"] = R.neutralise(P, "signal"); icn = R.ic_series(P, "neut")
print("neutral IC %.5f t %.3f nw %.3f n %d" % (icn.mean(), R.t_stat(icn), R.nw_t(icn), len(icn)))
coefs = []
for d, g in f[f.signal.notna()].groupby("date"):
    g = g.dropna(subset=["size", "value", "quality", "next_return"])
    if len(g) < 50: continue
    X = np.column_stack([np.ones(len(g)), g.signal] + [R.zscore(g[k]) for k in ("size", "value", "quality")])
    coefs.append(np.linalg.lstsq(X, g.next_return.to_numpy(), rcond=None)[0])
C = pd.DataFrame(coefs, columns=["const", "signal", "size", "value", "quality"])
print("FM means", C.mean().round(6).to_dict()); print("FM nw", C.apply(R.nw_t).round(3).to_dict(), len(C))
cc = f[f.signal.notna()].groupby("date").apply(lambda g: pd.Series({k: g.signal.corr(g[k], method="spearman") for k in ("size", "value", "quality")}), include_groups=False).mean()
print("signal corr", cc.round(3).to_dict())
def factor_2x3(frame, col):
    out = {}
    for d, g in frame.groupby("date"):
        size_bp = g.mcap.median(); s = g[g[col].notna()]
        lo, hi = s[col].quantile([0.3, 0.7]); row = {}
        for sn, sm in (("S", s.mcap <= size_bp), ("B", s.mcap > size_bp)):
            for cn, cm in (("L", s[col] <= lo), ("H", s[col] >= hi)):
                x = s[sm & cm]; row[sn + cn] = (x.next_return * x.mcap).sum() / x.mcap.sum()
        out[g.return_date.iloc[0]] = 0.5 * (row["SH"] + row["BH"]) - 0.5 * (row["SL"] + row["BL"])
    return pd.Series(out).sort_index()
fac = factor_2x3(P, "signal")
print("FOUNDER mean %.5f annual %.4f nw %.3f n %d" % (fac.mean(), 12 * fac.mean(), R.nw_t(fac), len(fac)))
cols = ["MKT_RF", "SMB", "HML", "QUAL", "MOM"]
data = pd.concat([fac.rename("y"), F[cols]], axis=1).dropna()
y = data.pop("y").to_numpy(); X = np.column_stack([np.ones(len(y)), data.to_numpy()])
b = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ b; g = X * e[:, None]; S = g.T @ g
for l in range(1, 4):
    G = g[l:].T @ g[:-l]; S += (1 - l / 4) * (G + G.T)
inv = np.linalg.inv(X.T @ X); se = np.sqrt(np.diag(inv @ S @ inv)); n, k = X.shape
q = stats.t.ppf(0.975, n - k)
print("alpha annual %.4f t %.3f ci [%.4f, %.4f] n %d k %d" % (12 * b[0], b[0] / se[0], 12 * (b[0] - q * se[0]), 12 * (b[0] + q * se[0]), n, k))
print({c: (round(b[i + 1], 4), round(b[i + 1] / se[i + 1], 2)) for i, c in enumerate(cols)}, "r2 %.4f" % (1 - e @ e / ((y - y.mean()) @ (y - y.mean()))))
print("contrib", {c: round(12 * b[i + 1] * data[c].mean(), 4) for i, c in enumerate(cols)}, "mean y annual", 12 * y.mean())

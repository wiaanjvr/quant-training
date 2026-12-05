"""C8.4: IC statistics, decay, Fama-MacBeth, neutralisation and the spanning test on the founder score."""
import numpy as np, pandas as pd
import c8ref as R
P = R.panel("founder_panel.parquet")
P["score"] = R.founder_score(P)
ic = R.ic_series(P, "score")
print("IC mean %.5f sd %.5f icir %.4f t %.3f nw %.3f n %d" % (ic.mean(), ic.std(), ic.mean()/ic.std(), R.t_stat(ic), R.nw_t(ic), len(ic)))
print("share positive months", (ic > 0).mean(), "autocorr lag1", ic.autocorr(1))
# decay: return earned h months later = next_return of the row dated h-1 months later
dates = sorted(P.date.unique()); pos = {d: k for k, d in enumerate(dates)}
nr = P.set_index(["date", "company_id"])["next_return"]
for h in (1, 2, 3, 6, 12):
    rows = []
    for d in dates:
        k = pos[d] + h - 1
        if k >= len(dates): continue
        g = P[(P.date == d) & P.score.notna()][["company_id", "score"]]
        later = P[P.date == dates[k]].set_index("company_id")["next_return"]
        g = g.assign(r=g.company_id.map(later)).dropna()
        rows.append(g.score.corr(g.r, method="spearman"))
    rows = pd.Series(rows); print("h", h, round(rows.mean(), 5), round(R.t_stat(rows), 2), len(rows))
# neutralised
P["neut"] = R.neutralise(P, "score"); icn = R.ic_series(P, "neut")
print("neut IC %.5f t %.3f nw %.3f n %d" % (icn.mean(), R.t_stat(icn), R.nw_t(icn), len(icn)))
P["neut4"] = R.neutralise(P, "score", ("size", "value", "quality", "momentum")); icn4 = R.ic_series(P, "neut4")
print("neut4 IC %.5f nw %.3f" % (icn4.mean(), R.nw_t(icn4)))
# FM: coefficients of all
f = P.assign(size=np.log(P.mcap), value=np.log(P.bm), quality=P.roe)
coefs = []
for d, g in f[f.score.notna()].groupby("date"):
    g = g.dropna(subset=["size", "value", "quality", "next_return"])
    X = np.column_stack([np.ones(len(g)), g.score] + [R.zscore(g[k]) for k in ("size", "value", "quality")])
    coefs.append(np.linalg.lstsq(X, g.next_return.to_numpy(), rcond=None)[0])
C = pd.DataFrame(coefs, columns=["const", "score", "size", "value", "quality"])
print("FM means", C.mean().round(5).to_dict()); print("FM t", C.apply(R.t_stat).round(2).to_dict()); print("FM nw", C.apply(R.nw_t).round(2).to_dict())
# FM score alone
c1 = []
for d, g in f[f.score.notna() & f.next_return.notna()].groupby("date"):
    X = np.column_stack([np.ones(len(g)), g.score]); c1.append(np.linalg.lstsq(X, g.next_return.to_numpy(), rcond=None)[0][1])
c1 = pd.Series(c1); print("FM score alone", c1.mean(), R.t_stat(c1), R.nw_t(c1))
# score correlation with controls
cc = f[f.score.notna()].groupby("date").apply(lambda g: pd.Series({k: g.score.corr(g[k], method="spearman") for k in ("size", "value", "quality")}), include_groups=False).mean()
print("score corr with controls", cc.round(3).to_dict())
# spanning
F = pd.read_csv("/Users/wiaanjvr/Documents/quant-training/content/lessons/C4/C4.8/files/factors_monthly.csv", parse_dates=["date"]).set_index("date")
sp = R.spread(P, "score")  # dated by month earned
def nw_reg(y, X, lags=3):
    data = pd.concat([y.rename("y"), X], axis=1).dropna()
    yv = data.pop("y").to_numpy(); Xm = np.column_stack([np.ones(len(yv)), data.to_numpy()])
    b = np.linalg.lstsq(Xm, yv, rcond=None)[0]; e = yv - Xm @ b; g = Xm * e[:, None]; n = len(yv)
    S = g.T @ g
    for l in range(1, lags + 1):
        G = g[l:].T @ g[:-l]; S += (1 - l / (lags + 1)) * (G + G.T)
    inv = np.linalg.inv(Xm.T @ Xm); se = np.sqrt(np.diag(inv @ S @ inv))
    return dict(zip(["alpha"] + list(data.columns), zip(b, b / se))), n, 1 - (e @ e) / ((yv - yv.mean()) @ (yv - yv.mean()))
for cols in (["MKT_RF", "SMB", "HML", "QUAL", "MOM"], ["MKT_RF", "SMB", "HML", "QUAL", "MOM", "LOWVOL"], ["MKT_RF"]):
    res, n, r2 = nw_reg(sp, F[cols]); print(cols, n, "r2 %.3f" % r2, {k: (round(v[0], 5), round(v[1], 2)) for k, v in res.items()}, "alpha annual", round(12 * res["alpha"][0], 4))
print("spread mean annual", 12 * sp.mean(), R.nw_t(sp), "months", len(sp), sp.index.min(), sp.index.max())
print("QUAL first", F.QUAL.first_valid_index(), "MOM first", F.MOM.first_valid_index())

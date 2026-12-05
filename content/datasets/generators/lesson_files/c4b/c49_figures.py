import numpy as np, pandas as pd
F = pd.read_csv("out/factors_monthly.csv", parse_dates=["date"]).set_index("date")
def nw_t(x, lags=3):
    x = x.dropna().to_numpy(); n = len(x); e = x - x.mean()
    s = e @ e
    for l in range(1, lags + 1): s += 2 * (1 - l / (lags + 1)) * (e[l:] @ e[:-l])
    return x.mean() / np.sqrt(s / n / n)
for c in ["MOM", "QUAL", "LOWVOL", "HML", "SMB", "MKT_RF"]:
    x = F[c].dropna()
    g = (1 + x).cumprod(); dd = (g / g.cummax() - 1).min()
    r12 = (1 + x).rolling(12).apply(np.prod, raw=True) - 1
    print(f"{c}: n {len(x)} start {x.index[0].date()} mean {12*x.mean():.4f} t {x.mean()/x.std()*np.sqrt(len(x)):.2f} nw_t {nw_t(x):.2f} worst {x.min():.4f} {x.idxmin().date()} worst12 {r12.min():.4f} {r12.idxmin().date()} best12 {r12.max():.4f} maxdd {dd:.4f} pos {(x>0).mean():.3f}")
print(F[["MOM","QUAL","LOWVOL","SMB","HML","MKT_RF"]].corr().round(2))

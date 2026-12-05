"""Every figure quoted in C4.7's prose, computed from the data (run with the sandbox Python)."""
import numpy as np, pandas as pd
from scipy import stats
D = "/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/"
idx = pd.read_csv(D + "market/index.csv", parse_dates=["date"]).set_index("date")["level"]
yc = pd.read_csv(D + "finance/yield_curves.csv", parse_dates=["date"])
y3 = yc[yc.tenor == "3M"].pivot(index="date", columns="currency", values="yield")
rf = y3["USD"] / 252
m = idx.pct_change().dropna()
fp = pd.read_csv(D + "finance/fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
corvid = pd.read_csv("out/corvid_nav.csv", parse_dates=["date"]).set_index("date")["nav"]

def fit(y, x):
    X = np.column_stack([np.ones(len(x)), x]); c = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ c
    n = len(y); inv = np.linalg.inv(X.T @ X); S = (X * e[:, None]).T @ (X * e[:, None])
    white = np.sqrt(np.diag(inv @ S @ inv)); cl = np.sqrt(np.diag(e @ e / (n - 2) * inv))
    return dict(a=c[0], b=c[1], white=white, cl=cl, r2=1 - e @ e / ((y - y.mean()) @ (y - y.mean())), n=n, e=e)

def capm(asset):
    r = asset.pct_change().dropna()
    df = pd.concat([r.rename("p"), m.rename("m"), rf.rename("f")], axis=1).dropna()
    f = fit((df.p - df.f).to_numpy(), (df.m - df.f).to_numpy())
    raw = fit(df.p.to_numpy(), df.m.to_numpy())
    t = f["a"] / f["white"][0]
    print(f"n {f['n']} alpha {252*f['a']:.4f} white {252*f['white'][0]:.4f} classical {252*f['cl'][0]:.4f} t {t:.2f} p {2*stats.t.sf(abs(t), f['n']-2):.3f} beta {f['b']:.4f} beta se white {f['white'][1]:.4f} cl {f['cl'][1]:.4f} r2 {f['r2']:.4f} raw-intercept {252*raw['a']:.4f}")
    out = 252 * (df.p - df.m).mean(); mkt = 252 * (df.m - df.f).mean()
    print(f"   outperformance {out:.4f} = alpha {252*f['a']:.4f} + (beta-1) mkt excess {(f['b']-1)*mkt:.4f}; mkt excess {mkt:.4f}; rf mean {252*df.f.mean():.4f}")
    print(f"   compound fund {(1+df.p).prod()**(252/len(df))-1:.4f} index {(1+df.m).prod()**(252/len(df))-1:.4f}; vol fund {df.p.std()*np.sqrt(252):.4f}")
    return f
print("HAEF"); capm(fp["HAEF"])
print("MWEF"); capm(fp["MWEF"])
print("CORVID"); fc = capm(corvid)

print("\nAPPLY: beta table")
px = pd.read_csv(D + "market/prices.csv", parse_dates=["date"]); sec = pd.read_csv(D + "market/securities.csv").set_index("ticker")
fx = pd.read_csv(D + "market/fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit"); fx["USD"] = 1.0
fu = pd.read_csv(D + "market/fundamentals.csv"); sh = fu[fu.fiscal_year == 2025].set_index("ticker")["shares_m"]
P = px.pivot(index="date", columns="ticker", values="close")
PU = P * fx.reindex(P.index)[sec.currency.reindex(P.columns).to_numpy()].to_numpy()
rl = P.pct_change().iloc[1:]; ru = PU.pct_change().iloc[1:]
cap = PU * sh.reindex(P.columns).to_numpy()
w = cap.div(cap.sum(axis=1), axis=0).shift(1).iloc[1:]
cc = (w * rl).sum(axis=1); usd_idx = (w * ru).sum(axis=1)
print("max |w.ru - index return|", (usd_idx - m.reindex(usd_idx.index)).abs().max())
ex_m = m - rf.reindex(m.index)
rows = []
for t in P.columns:
    b_usd = fit((ru[t] - rf.reindex(ru.index)).to_numpy(), ex_m.reindex(ru.index).to_numpy())
    b_cc = fit(rl[t].to_numpy(), cc.to_numpy())
    b_old = fit(rl[t].to_numpy(), m.reindex(rl.index).to_numpy())
    me_ = 252 * (ru[t] - rf.reindex(ru.index)).mean()
    rows.append(dict(ticker=t, currency=sec.loc[t, "currency"], vendor=sec.loc[t, "beta"], beta_usd=b_usd["b"], beta_cc=b_cc["b"], beta_local_usdindex=b_old["b"], mean_excess=me_))
T = pd.DataFrame(rows).set_index("ticker")
rf_now = y3["USD"].iloc[-1]; print("rf now", rf_now, y3.index[-1])
T["required"] = rf_now + 0.05 * T.beta_usd
print(T.round(3).head(8))
print("mean abs gap to vendor: cc", (T.beta_cc - T.vendor).abs().mean(), "usd", (T.beta_usd - T.vendor).abs().mean(), "local-on-usd-index", (T.beta_local_usdindex - T.vendor).abs().mean())
print("mean gap cc", (T.beta_cc - T.vendor).mean(), "corr", T[["vendor","beta_cc","beta_usd","beta_local_usdindex"]].corr().round(3).to_string())
print(T.groupby("currency")[["vendor","beta_cc","beta_usd"]].mean().round(3))
sl = stats.linregress(T.beta_usd, T.mean_excess); print("empirical SML slope", sl.slope, "se", sl.stderr, "intercept", sl.intercept, "mkt excess", 252*ex_m.mean())
print("required range", T.required.min(), T.required.max())

print("\nPROSE CHECKS")
print("local-on-usd-index below vendor:", int((T.beta_local_usdindex < T.vendor).sum()), "of", len(T))
r = corvid.pct_change().dropna(); df = pd.concat([r.rename("p"), m.rename("m"), rf.rename("f")], axis=1).dropna()
cf = fit((df.p - df.f).to_numpy(), (df.m - df.f).to_numpy())
print("corvid residual vol", np.sqrt(cf["e"] @ cf["e"] / (cf["n"] - 2)) * np.sqrt(252), "years", cf["n"] / 252)

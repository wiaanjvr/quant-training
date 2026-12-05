"""Every figure quoted in C8.5's prose, dialogue, acceptance bullets and debriefs. Run gen_c85.py out first."""
import numpy as np
import pandas as pd
import tsref

V1 = "/Users/wiaanjvr/Documents/quant-training/content/datasets/v1"
idx = pd.read_csv(f"{V1}/market/index.csv", parse_dates=["date"]).set_index("date")["level"]
lp = np.log(idx)
lr = lp.diff().dropna()
print("index days", len(idx))
print("DF log level", tsref.dickey_fuller(lp.to_numpy()))
print("DF log return", tsref.dickey_fuller(lr.to_numpy()))
print("acf level lag1", tsref.acf(lp, 1), "lag 20", tsref.acf(lp, 20))
print("acf return lag1", tsref.acf(lr, 1), "lag 5", tsref.acf(lr, 5))
print("pandas autocorr return lag1", lr.autocorr(1))

pairs = pd.read_csv("out/pairs.csv", parse_dates=["date"]).set_index("date")
gold = pd.read_csv(f"{V1}/finance/commodities.csv", parse_dates=["date"])
gold = gold[gold.commodity == "gold"].set_index("date")["price_usd"]
for y, x, name in ((pairs.SELW, pairs.BRKL, "SELW~BRKL"), (pairs.PLBK, gold, "PLBK~gold")):
    d = pd.concat([np.log(y), np.log(x)], axis=1).dropna()
    eg = tsref.engle_granger(d.iloc[:, 0].to_numpy(), d.iloc[:, 1].to_numpy())
    r = d.diff().dropna()
    b, se, e, r2 = tsref.ols(np.column_stack([np.ones(len(r)), r.iloc[:, 1]]), r.iloc[:, 0])
    print(name, {k: round(v, 4) for k, v in eg.items() if k != "resid"}, "returns slope", round(b[1], 4), "r2", round(r2, 4),
          "resid acf1", round(tsref.acf(eg["resid"], 1), 4), "half-life", round(np.log(0.5) / np.log(1 + tsref.dickey_fuller(eg["resid"], False)[0]), 1))
    roll = []
    for end in range(126, len(r) + 1):
        w = r.iloc[end - 126:end]
        bb = tsref.ols(np.column_stack([np.ones(126), w.iloc[:, 1]]), w.iloc[:, 0])[0][1]
        roll.append((w.index[-1], bb))
    roll = pd.Series(dict(roll))
    print("   rolling 126 hedge ratio: first", roll.index[0].date(), "min", round(roll.min(), 3), "max", round(roll.max(), 3), "last", round(roll.iloc[-1], 3))
    for k, v in (("DF y", tsref.dickey_fuller(d.iloc[:, 0])), ("DF x", tsref.dickey_fuller(d.iloc[:, 1]))):
        print("  ", k, round(v[1], 3))

adv = pd.read_csv("out/adviser_pair.csv", parse_dates=["date"]).set_index("date")
la, lb = np.log(adv.WYVN), np.log(adv.GLNM)
eg = tsref.engle_granger(la.to_numpy(), lb.to_numpy())
print("ADVISER", {k: round(v, 4) for k, v in eg.items() if k != "resid"})
b, se, e, r2p = tsref.ols(np.column_stack([np.ones(len(adv)), adv.GLNM]), adv.WYVN)
print("  R2 on closes", round(r2p, 4))
ra, rb = la.diff().dropna(), lb.diff().dropna()
b, se, e, r2r = tsref.ols(np.column_stack([np.ones(len(rb)), rb]), ra)
print("  returns slope", round(b[1], 4), "t", round(b[1] / se[1], 3), "r2", round(r2r, 5), "corr", round(np.corrcoef(ra, rb)[0, 1], 4))
print("  resid acf1", round(tsref.acf(eg["resid"], 1), 4), "DF a", round(tsref.dickey_fuller(la)[1], 3), "DF b", round(tsref.dickey_fuller(lb)[1], 3))
w = 250
rr = []
for end in range(w, len(adv) + 1):
    rr.append(tsref.engle_granger(la.iloc[end - w:end].to_numpy(), lb.iloc[end - w:end].to_numpy())["r2"])
print("  rolling 250 R2 min", round(min(rr), 4), "max", round(max(rr), 4), "first date", adv.index[w - 1].date())
# Newey-West on the levels regression (B4.8), 20 lags
X = np.column_stack([np.ones(len(la)), lb]); bb = np.linalg.solve(X.T @ X, X.T @ la.to_numpy()); u = la.to_numpy() - X @ bb
Xe = X * u[:, None]; S = Xe.T @ Xe
for l in range(1, 21):
    G = Xe[l:].T @ Xe[:-l]; S += (1 - l / 21) * (G + G.T)
inv = np.linalg.inv(X.T @ X); print("  NW20 slope t", round(bb[1] / np.sqrt((inv @ S @ inv)[1, 1]), 2))

# Explore (the playground's own draws) and the drill R.c8_5_trailing_volatility.
ns = {}
exec(open("/Users/wiaanjvr/Documents/quant-training/content/lessons/C8/C8.5/explore.py").read(), ns)
a, b, ar1 = ns["a"], ns["b"], ns["ar1"]
print("explore r2 changes", ns["ols_fit"](np.diff(b), np.diff(a))[2], "df", ns["df_t"](a), ns["df_t"](ar1),
      "acf", ns["acf"](a, 1), ns["acf"](np.diff(a), 1))
r = idx.pct_change().dropna()
trail, centred = r.rolling(63).std() * np.sqrt(252), r.rolling(63, center=True).std() * np.sqrt(252)
print("trailing vol first", trail.dropna().index[0].date(), "max", round(trail.max(), 4), trail.idxmax().date(),
      "centred max dated", centred.idxmax().date())

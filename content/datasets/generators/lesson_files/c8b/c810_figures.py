"""Every figure C8.10 quotes."""
import numpy as np
import pandas as pd

import c8bref as ref

rf = ref.daily_rf()
lv, lab = ref.market_and_labels("v1")
r = lv.pct_change().iloc[1:]
print("index by label (x252)", (r.groupby(lab.reindex(r.index)).mean() * 252).round(4).to_dict(), r.groupby(lab.reindex(r.index)).size().to_dict())
ind = ref.regime_indicators(lv)
print("first indicator date", ind.index[0].date(), "rows", len(ind))
f = ind["stress"]
st = lab.reindex(f.index).isin(ref.STRESS).astype(int)
print("flag share", round(f.mean(), 4), "precision", round(st[f == 1].mean(), 4), "recall", round(f[st == 1].mean(), 4), "agreement", round((f == st).mean(), 4))
nxt = r.reindex(f.index).shift(-1)  # return the day after each close
print("ret after flag", round(nxt[f == 1].mean() * 252, 4), "after no flag", round(nxt[f == 0].mean() * 252, 4))
print("vol-only flag share", round((ind["vol"] > 0.2).mean(), 4), "trend-only", round((ind["trend"] < 0).mean(), 4))
w = pd.DataFrame({"INDEX": 1 - f.astype(float)})
rr = r[r.index > f.index[0]].to_frame("INDEX")
sw = ref.backtest(w, rr, 0.0, risk_free=rf.reindex(rr.index))
hold = ref.backtest(pd.DataFrame({"INDEX": [1.0]}, index=[f.index[0]]), rr, 0.0, risk_free=rf.reindex(rr.index))
for name, res in (("switch", sw), ("hold", hold)):
    print(name, {k: round(res[k], 4) for k in ("annual_return", "volatility", "sharpe", "max_drawdown", "average_turnover")})
print("switch trades", int((sw["turnover"] > 0).sum()))
lags = ref.detection_lags(f, lab)
print(lags)
# all markets
allrows = []
pooled_f, pooled_s = [], []
better = 0
smaller = 0
for env in ("v1", "bear", "calm_bull", "high_volatility", "regime_change", "rate_shock", "liquidity_crisis"):
    lv2, lab2 = ref.market_and_labels(env)
    ind2 = ref.regime_indicators(lv2)
    f2 = ind2["stress"]
    st2 = lab2.reindex(f2.index).isin(ref.STRESS).astype(int)
    pooled_f.append(f2); pooled_s.append(st2)
    L = ref.detection_lags(f2, lab2).assign(market=env)
    allrows.append(L)
    r2 = lv2.pct_change().iloc[1:]
    rr2 = r2[r2.index > f2.index[0]].to_frame("INDEX")
    a = ref.backtest(pd.DataFrame({"INDEX": 1 - f2.astype(float)}), rr2, 0.0, risk_free=rf.reindex(rr2.index))
    b = ref.backtest(pd.DataFrame({"INDEX": [1.0]}, index=[f2.index[0]]), rr2, 0.0, risk_free=rf.reindex(rr2.index))
    better += a["sharpe"] > b["sharpe"]
    smaller += a["max_drawdown"] > b["max_drawdown"]
    print(env, "switch sharpe", round(a["sharpe"], 3), "hold", round(b["sharpe"], 3), "mdd", round(a["max_drawdown"], 3), round(b["max_drawdown"], 3))
A = pd.concat(allrows, ignore_index=True)
print(A)
F, S = pd.concat(pooled_f), pd.concat(pooled_s)
print("spells", len(A), "detected", A["lag"].notna().sum(), "median lag", A["lag"].median(), "undetected", A["lag"].isna().sum(),
      "false alarm share", round(1 - S[F == 1].mean(), 4), "switch better sharpe in", better, "smaller drawdown in", smaller, "max lag", A["lag"].max())

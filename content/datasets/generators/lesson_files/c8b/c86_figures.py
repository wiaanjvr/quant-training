"""Every figure C8.6 quotes: the founder portfolio, the equal-weighted sixty shares, the low-volatility rotation."""
import numpy as np
import pandas as pd

import c8bref as ref

P = ref.panel()
R = ref.returns_table(P)
RF = ref.monthly_rf(R.index)

port = ref.backtest(ref.long_to_wide(ref.quintile_top(P, "score")), R, 0.0, risk_free=RF, periods_per_year=12)
bench = ref.backtest(ref.long_to_wide(ref.equal_weight_all(P)), R, 0.0, risk_free=RF, periods_per_year=12)
print("== founder portfolio (gross, monthly, RF from factors_monthly)")
for name, res in (("founder", port), ("benchmark", bench)):
    print(name, {k: round(res[k], 4) for k in ("annual_return", "volatility", "sharpe", "max_drawdown", "average_turnover")})
    print("   turnover after first month", round(res["turnover"].iloc[1:].mean(), 4))
a = ref.active_stats(port["net"], bench["net"])
print("active", {k: round(v, 4) for k, v in a.items()})
tq = ref.quintile_top(P, "score")
print("names per month", tq.groupby("date").size().describe().round(1).to_dict())
neg = (port["net"] - bench["net"] < 0).sum()
print("months active negative", neg, "of", len(R))
# Sharpe from annualised mean: arithmetic
print("founder mean monthly *12", port["net"].mean() * 12, "bench", bench["net"].mean() * 12)
# with 25 bps flat cost
c25 = ref.backtest(ref.long_to_wide(tq), R, 25.0, risk_free=RF, periods_per_year=12)
print("founder at 25bps", round(c25["annual_return"], 4), "active", round(ref.active_stats(c25["net"], bench["net"])["active"], 4))
# year-end dating trap: does the effective_on panel exist? Survivors-only universe
surv = P[P["survivor"]]
ps = ref.backtest(ref.long_to_wide(ref.quintile_top(surv, "score")), R, 0.0, risk_free=RF, periods_per_year=12)
bs = ref.backtest(ref.long_to_wide(ref.equal_weight_all(surv)), R, 0.0, risk_free=RF, periods_per_year=12)
print("survivors only (score as computed on all)", round(ps["annual_return"], 4), round(bs["annual_return"], 4))

print("== sixty shares, daily, USD")
px = ref.usd_prices()
rf = ref.daily_rf()
r = px.pct_change(fill_method=None).iloc[1:]
me = ref.month_ends(px.index)
ew = pd.DataFrame(1 / 60, index=me, columns=px.columns)
for cost in (0.0, 10.0):
    res = ref.backtest(ew, r, cost, risk_free=rf.reindex(r.index))
    print("EW monthly, cost", cost, {k: round(res[k], 4) for k in ("annual_return", "volatility", "sharpe", "max_drawdown", "average_turnover")})
ewd = pd.DataFrame(1 / 60, index=r.index, columns=px.columns)
res = ref.backtest(ewd, r, 10.0, risk_free=rf.reindex(r.index))
print("EW daily, 10bps", {k: round(res[k], 4) for k in ("annual_return", "volatility", "sharpe", "max_drawdown", "average_turnover")})
# same-day (look-ahead) version: targets earn their own decision day's return: lag=0 emulation by shifting dates back one row
print("== low-volatility rotation (Master)")
for lag in (1, 2):
    for cost in (0.0, 10.0):
        res = ref.evaluate_low_vol(px, rf, lag=lag, cost_bps=cost)
        print("lag", lag, "cost", cost, {k: round(res[k], 4) for k in ("annual_return", "volatility", "sharpe", "max_drawdown", "average_turnover")})
w = ref.low_vol_targets(px)
rr = r[r.index > w.index[0]]
bres = ref.backtest(pd.DataFrame(1 / 60, index=me[me >= w.index[0]], columns=px.columns), rr, 10.0, risk_free=rf.reindex(rr.index))
print("benchmark EW same window 10bps lag1", {k: round(bres[k], 4) for k in ("annual_return", "volatility", "sharpe", "max_drawdown", "average_turnover")})
print("first decision", w.index[0].date(), "decisions", len(w), "first return", rr.index[0].date(), "rows", len(rr))
# look-ahead version: decide at month end using that day's close but earn that same day's return (peeking)
wl = w.copy(); idx = list(r.index)
wl.index = [idx[idx.index(d) - 1] for d in w.index]  # decision moved one row earlier = earns the decision day's return
res = ref.backtest(wl, rr, 10.0, risk_free=rf.reindex(rr.index))
print("peeking version sharpe", round(res["sharpe"], 4), round(res["annual_return"], 4))
for env in ("bear", "calm_bull", "high_volatility"):
    epx, _ = ref.environment(env)
    res = ref.evaluate_low_vol(epx, rf, lag=1, cost_bps=10.0)
    print(env, {k: round(res[k], 4) for k in ("annual_return", "volatility", "sharpe", "max_drawdown", "average_turnover")})

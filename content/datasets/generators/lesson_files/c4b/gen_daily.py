"""The daily layer for C4.P1, C4.P2 and C4.B1 (v1/market and v1/finance world, USD).

model_portfolios_daily.csv: daily simple returns of the firm's five model portfolios (definitions sheet, section 3:
  weights drift between rebalances and are reset to target at the close of the last business day of each month), from
  NAV returns, so net of fund charges and gross of the firm's fee. `income` launches on 2026-02-02 (first return the
  next business day). Cross-checked against the C4.2/C4.5 author's simulation.
asset_factors_daily.csv: daily excess returns of three asset-class factors and the risk-free return:
  RF      the USD 3M yield dated t over 252 (section 7)
  EQUITY  index.csv's return minus RF
  BOND    a constant-maturity 10-year US government par bond: y_{t-1}/252 - D_{t-1} (y_t - y_{t-1}), with
          D = (1 - (1 + y/2)^-20) / y the modified duration of a 10-year par bond with semi-annual coupons; minus RF
  GOLD    the gold price's return (commodities.csv) minus RF"""
import sys
import numpy as np, pandas as pd
D = "/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/"
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
MODELS = {"cautious": ({"MWEI": 0.30, "SGBE": 0.60, "KGLD": 0.10}, "2023-11-01"),
          "income": ({"MWEI": 0.40, "SGBE": 0.55, "KGLD": 0.05}, "2026-02-02"),
          "balanced": ({"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10}, "2023-11-01"),
          "growth": ({"MWEI": 0.85, "SGBE": 0.10, "KGLD": 0.05}, "2023-11-01"),
          "flagship": ({"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10}, "2023-11-01")}
nav = pd.read_csv(D + "finance/fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
fr = nav.pct_change()
dates = nav.index
s = pd.Series(dates, index=dates)
month_end = set(s.groupby([dates.year, dates.month]).max())
out = {}
for name, (target, launch) in MODELS.items():
    funds = list(target); w0 = np.array([target[f] for f in funds])
    rets = pd.Series(np.nan, index=dates)
    w = None
    for d in dates:
        if d < pd.Timestamp(launch):
            continue
        if w is None:
            w = w0.copy(); continue                      # invested at the launch close
        r = fr.loc[d, funds].to_numpy()
        rp = float(w @ r); rets[d] = rp
        w = w * (1 + r) / (1 + rp)
        if d in month_end:
            w = w0.copy()
    out[name] = rets
models = pd.DataFrame(out)
models.index.name = "date"
models.iloc[1:].to_csv(f"{OUT}/model_portfolios_daily.csv", float_format="%.12f", date_format="%Y-%m-%d")
# cross-check against the C4.2 author's simulation, when its script is beside this folder
try:
    ns = {}; exec(open("../c4a/models.py").read(), ns)
    for name, (target, launch) in MODELS.items():
        r = fr.loc[fr.index > pd.Timestamp(launch)]
        ref, _, _ = ns["simulate"](r, pd.Series(target), ns["month_ends"](nav.index))
        print(name, float((models[name].dropna() - ref).abs().max()))
except FileNotFoundError:
    pass
# asset factors
yc = pd.read_csv(D + "finance/yield_curves.csv", parse_dates=["date"])
usd = yc[yc.currency == "USD"].pivot(index="date", columns="tenor", values="yield")
rf = usd["3M"] / 252
y = usd["10Y"]; yp = y.shift(1)
dur = (1 - (1 + yp / 2) ** -20) / yp
bond = yp / 252 - dur * (y - yp)
idx = pd.read_csv(D + "market/index.csv", parse_dates=["date"]).set_index("date")["level"]
com = pd.read_csv(D + "finance/commodities.csv", parse_dates=["date"])
gold = com[com.commodity == "gold"].set_index("date")["price_usd"]
af = pd.DataFrame({"EQUITY": idx.pct_change() - rf, "BOND": bond - rf, "GOLD": gold.pct_change() - rf, "RF": rf}).iloc[1:]
af.index.name = "date"
af.to_csv(f"{OUT}/asset_factors_daily.csv", float_format="%.12f", date_format="%Y-%m-%d")
print(af.describe().T)

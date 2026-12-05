"""The firm's three direct-equity strategies (C4.9 master, C4.P2), monthly, USD, gross of costs, from the screening
database. At each month end from 2022-03-31 (the first with trailing-twelve-month profitability), among the 500
largest companies by market cap that day:
  Vale Quality Equity    the 50 with the highest ROE (definitions sheet, section 10), equal-weighted
  Vale Core Equity       the 100 largest, weighted by market cap
  Vale Defensive Equity  the 50 with the lowest volatility of their last 12 monthly returns, equal-weighted
Returns are the holdings' USD returns over the following month, delisting returns included."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, ".")
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
ch = pd.read_parquet(f"{OUT}/chars.parquet"); rets = pd.read_parquet(f"{OUT}/rets.parquet"); rets.columns = rets.columns.astype(int)
dates = sorted(ch.date.unique())
rows, holds = [], []
for k in range(len(dates) - 1):
    t, nxt = dates[k], dates[k + 1]
    if t < pd.Timestamp("2022-03-31"):
        continue
    d = ch[(ch.date == t) & (ch.mcap > 0)].set_index("company_id")
    top = d.nlargest(500, "mcap")
    picks = {
        "Vale Quality Equity": (top[top.roe.notna()].nlargest(50, "roe").index, "equal"),
        "Vale Core Equity": (top.nlargest(100, "mcap").index, "cap"),
        "Vale Defensive Equity": (top[top.vol.notna()].nsmallest(50, "vol").index, "equal"),
    }
    r = rets.loc[nxt]
    for name, (ids, how) in picks.items():
        w = np.ones(len(ids)) / len(ids) if how == "equal" else (top.loc[ids, "mcap"] / top.loc[ids, "mcap"].sum()).to_numpy()
        rows.append((nxt.strftime("%Y-%m-%d"), name, float(np.sum(w * r.reindex(ids).to_numpy()))))
        holds += [(t.strftime("%Y-%m-%d"), name, int(c), round(float(x), 8)) for c, x in zip(ids, w)]
out = pd.DataFrame(rows, columns=["date", "strategy", "return"])
out["return"] = out["return"].round(8)
out.to_csv(f"{OUT}/strategies_returns.csv", index=False)
pd.DataFrame(holds, columns=["date", "strategy", "company_id", "weight"]).to_csv(f"{OUT}/strategies_holdings.csv", index=False)
F = pd.read_csv(f"{OUT}/factors_monthly.csv", parse_dates=["date"]).set_index("date")
def reg(y, X, lags=3):
    X = np.column_stack([np.ones(len(y)), X]); c = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ c
    inv = np.linalg.inv(X.T @ X); g = X * e[:, None]; S = g.T @ g
    for l in range(1, lags + 1):
        G = g[l:].T @ g[:-l]; S = S + (1 - l / (lags + 1)) * (G + G.T)
    return c, np.sqrt(np.diag(inv @ S @ inv)), 1 - e @ e / ((y - y.mean()) @ (y - y.mean()))
cols = ["MKT_RF", "SMB", "HML", "MOM", "QUAL", "LOWVOL"]
for name, g in out.groupby("strategy"):
    s = g.set_index(pd.to_datetime(g.date))["return"]
    df = pd.concat([s.rename("p"), F], axis=1).dropna()
    c, se, r2 = reg((df.p - df.RF).to_numpy(), df[cols].to_numpy())
    print(name, len(df), "alpha", round(12 * c[0], 4), round(c[0] / se[0], 2), "r2", round(r2, 3))
    print("   ", {k: (round(v, 2), round(v / s_, 1)) for k, v, s_ in zip(cols, c[1:], se[1:])})

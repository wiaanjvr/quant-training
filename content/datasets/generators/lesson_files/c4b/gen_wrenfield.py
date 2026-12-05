"""Wrenfield Smaller Companies Fund (C4.8 master, C4.P2): monthly holdings and NAV returns from the screening database.

At each month end from 2021-04-30 the fund holds, equal-weighted, the companies that are small (market cap at or
below the median), cheap (book-to-market at or above the 60th percentile of all companies that have one) and
profitable (positive net income in the latest known quarter), all point in time. Its NAV return for the next month is
the holdings' USD return (delisting returns included), less a 1.0% annual charge (one twelfth a month), plus a little
noise for dealing and cash (seeded)."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, ".")
import flib
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
companies, filings, closes, fx = flib.load()
me = flib.month_ends(closes)
ch = pd.read_parquet(f"{OUT}/chars.parquet"); rets = pd.read_parquet(f"{OUT}/rets.parquet"); rets.columns = rets.columns.astype(int)
F = pd.read_csv(f"{OUT}/factors_monthly.csv", parse_dates=["date"]).set_index("date")
ni = {}
for t in me:
    q = flib.known_quarters(filings, t).groupby("company_id").tail(1).set_index("company_id")
    ni[t] = q["net_income_m"]
hold_rows, ret = [], {}
for k in range(len(me) - 1):
    t, nxt = me[k], me[k + 1]
    d = ch[(ch.date == t) & (ch.mcap > 0)].set_index("company_id")
    if d.bm.notna().sum() < 50:
        continue
    small = d.mcap <= d.mcap.median()
    cheap = d.bm >= d.bm.dropna().quantile(0.6)
    prof = ni[t].reindex(d.index) > 0
    pick = d.index[small & cheap & prof]
    w = 1.0 / len(pick)
    hold_rows += [(t.strftime("%Y-%m-%d"), int(c), round(w, 8)) for c in sorted(pick)]
    ret[nxt] = rets.loc[nxt].reindex(pick).mean()
gross = pd.Series(ret)

def reg(y, X, lags=3):
    X = np.column_stack([np.ones(len(y)), X]); c = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ c
    inv = np.linalg.inv(X.T @ X); Xe = X * e[:, None]; S = Xe.T @ Xe
    for l in range(1, lags + 1):
        G = Xe[l:].T @ Xe[:-l]; S = S + (1 - l / (lags + 1)) * (G + G.T)
    se = np.sqrt(np.diag(inv @ S @ inv)); return c, se, 1 - e @ e / ((y - y.mean()) @ (y - y.mean()))
for seed in range(20261220, 20261420):
    rng = np.random.default_rng(seed)
    nav = gross - 0.010 / 12 + rng.normal(0, 0.004, len(gross))
    df = pd.concat([nav.rename("p"), F], axis=1).dropna(subset=["p", "MKT_RF", "SMB", "HML"])
    y = (df.p - df.RF).to_numpy()
    c1, s1, r1 = reg(y, df[["MKT_RF"]].to_numpy()); c3, s3, r3 = reg(y, df[["MKT_RF", "SMB", "HML"]].to_numpy())
    if c1[0] / s1[0] > 2.3 and abs(c3[0] / s3[0]) < 0.8 and 0.04 < 12 * c1[0] < 0.07:
        break
print("seed", seed, "n", len(y), f"capm a {12*c1[0]:.4f} t {c1[0]/s1[0]:.2f} b {c1[1]:.3f} r2 {r1:.3f} | ff3 a {12*c3[0]:.4f} t {c3[0]/s3[0]:.2f} b {c3[1:].round(3)} r2 {r3:.3f}")
print("holdings per month", pd.Series([h[0] for h in hold_rows]).value_counts().describe())
pd.DataFrame(hold_rows, columns=["date", "company_id", "weight"]).to_csv(f"{OUT}/wrenfield_holdings.csv", index=False)
pd.DataFrame({"date": nav.index.strftime("%Y-%m-%d"), "return": np.round(nav.to_numpy(), 6)}).to_csv(f"{OUT}/wrenfield_returns.csv", index=False)

"""Reference factor library (C4.8, C4.9): the definitions sheet, section 11, in plain pandas.

Independent of the player-facing solutions: written as loops over month ends with explicit filters."""
import sqlite3
import numpy as np
import pandas as pd

DB = "/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/screening/screening.db"


def load(db=DB):
    con = sqlite3.connect(db)
    companies = pd.read_sql("SELECT * FROM companies", con, parse_dates=["listed_on", "delisted_on"]).set_index("company_id")
    filings = pd.read_sql("SELECT * FROM filings", con, parse_dates=["period_end", "published_on"])
    prices = pd.read_sql("SELECT * FROM prices", con, parse_dates=["date"])
    fx = pd.read_sql("SELECT * FROM fx_rates", con, parse_dates=["date"])
    con.close()
    fxw = fx.pivot(index="date", columns="currency", values="usd_per_unit")
    fxw["USD"] = 1.0
    local = prices.pivot(index="date", columns="company_id", values="close").sort_index()
    cur = companies["listing_currency"].reindex(local.columns)
    rate = fxw.reindex(local.index)[cur.to_numpy()].to_numpy()
    closes = pd.DataFrame(local.to_numpy() * rate, index=local.index, columns=local.columns)
    return companies, filings, closes, fxw


def month_ends(closes):
    d = closes.index.to_series()
    return pd.DatetimeIndex(d.groupby([d.index.year, d.index.month]).max().to_numpy())


def monthly_returns(closes):
    me = month_ends(closes)
    rows = {}
    for k in range(1, len(me)):
        a, b = me[k - 1], me[k]
        start = closes.loc[a]
        inside = closes[(closes.index >= a) & (closes.index <= b)]
        end = inside.ffill().iloc[-1]
        rows[b] = end / start - 1
    out = pd.DataFrame(rows).T
    out.index.name = "date"
    return out


def known_quarters(filings, t):
    """Latest version, published on or before t, of every quarter known at t."""
    known = filings[filings["published_on"] <= t]
    known = known.sort_values(["published_on", "filing_id"])
    return known.groupby(["company_id", "period_end"], as_index=False).tail(1).sort_values(["company_id", "period_end"])


def characteristics(companies, filings, closes, fxw):
    me = month_ends(closes)
    rets = monthly_returns(closes)
    out = []
    for k, t in enumerate(me):
        q = known_quarters(filings, t)
        last = q.groupby("company_id").tail(1).set_index("company_id")
        price = closes.loc[t].dropna()
        ids = price.index
        last = last.reindex(ids)
        mcap = price * last["shares_m"]
        rep = companies["reporting_currency"].reindex(ids)
        book = last["total_equity_m"] * fxw.loc[t, rep.to_numpy()].to_numpy()
        bm = (book / mcap).where(last["total_equity_m"] > 0)
        # TTM net income: latest known quarter and the three before it, consecutive, all non-null
        tail = q.groupby("company_id").tail(4)
        g = tail.groupby("company_id")
        n = g.size()
        span = (g["period_end"].max() - g["period_end"].min()).dt.days
        ni = g["net_income_m"].sum(min_count=4)
        nonnull = g["net_income_m"].count()
        ttm = ni.where((n == 4) & (nonnull == 4) & span.between(270, 276)).reindex(ids)
        roe = (ttm / last["total_equity_m"]).where(last["total_equity_m"] > 0)
        mom = closes.loc[me[k - 1]].reindex(ids) / closes.loc[me[k - 12]].reindex(ids) - 1 if k >= 12 else pd.Series(np.nan, index=ids)
        if k >= 12:
            window = rets.loc[me[k - 11]:t].reindex(columns=ids)
            vol = window.std(ddof=1).where(window.notna().sum() == 12)
        else:
            vol = pd.Series(np.nan, index=ids)
        out.append(pd.DataFrame({"date": t, "company_id": ids, "mcap": mcap.to_numpy(), "bm": bm.to_numpy(),
                                 "roe": roe.to_numpy(), "mom": mom.to_numpy(), "vol": vol.to_numpy()}))
    return pd.concat(out, ignore_index=True)


def six_portfolios(ch, rets, signal):
    """Value-weighted 2x3 portfolios formed at each month end on size and `signal`; returns indexed by the
    month in which they are earned. Columns SL SM SH BL BM BH."""
    me = list(rets.index)
    dates = sorted(ch["date"].unique())
    out = {}
    for k in range(len(dates) - 1):
        t, nxt = dates[k], dates[k + 1]
        d = ch[(ch["date"] == t) & (ch["mcap"] > 0)]
        if d.empty:
            continue
        size_bp = d["mcap"].median()
        d = d[d[signal].notna()]
        if len(d) < 30:
            continue
        lo, hi = d[signal].quantile(0.3), d[signal].quantile(0.7)
        r = rets.loc[nxt].reindex(d["company_id"]).to_numpy()
        d = d.assign(r=r)
        row = {}
        for s_name, s_mask in (("S", d["mcap"] <= size_bp), ("B", d["mcap"] > size_bp)):
            for c_name, c_mask in (("L", d[signal] <= lo), ("M", (d[signal] > lo) & (d[signal] < hi)), ("H", d[signal] >= hi)):
                x = d[s_mask & c_mask]
                row[s_name + c_name] = float((x["r"] * x["mcap"]).sum() / x["mcap"].sum())
        out[nxt] = row
    return pd.DataFrame(out).T


def market(ch, rets):
    dates = sorted(ch["date"].unique())
    out = {}
    for k in range(len(dates) - 1):
        t, nxt = dates[k], dates[k + 1]
        d = ch[(ch["date"] == t) & (ch["mcap"] > 0)]
        r = rets.loc[nxt].reindex(d["company_id"]).to_numpy()
        out[nxt] = float((r * d["mcap"].to_numpy()).sum() / d["mcap"].sum())
    return pd.Series(out)


def factors(companies, filings, closes, fxw):
    rets = monthly_returns(closes)
    ch = characteristics(companies, filings, closes, fxw)
    bm6 = six_portfolios(ch, rets, "bm")
    f = pd.DataFrame({"MKT": market(ch, rets)})
    f["SMB"] = bm6[["SL", "SM", "SH"]].mean(axis=1) - bm6[["BL", "BM", "BH"]].mean(axis=1)
    f["HML"] = (bm6["SH"] + bm6["BH"]) / 2 - (bm6["SL"] + bm6["BL"]) / 2
    m6 = six_portfolios(ch, rets, "mom")
    f["MOM"] = (m6["SH"] + m6["BH"]) / 2 - (m6["SL"] + m6["BL"]) / 2
    q6 = six_portfolios(ch, rets, "roe")
    f["QUAL"] = (q6["SH"] + q6["BH"]) / 2 - (q6["SL"] + q6["BL"]) / 2
    v6 = six_portfolios(ch, rets, "vol")
    f["LOWVOL"] = (v6["SL"] + v6["BL"]) / 2 - (v6["SH"] + v6["BH"]) / 2
    f.index.name = "date"
    return f, ch, rets


if __name__ == "__main__":
    import time
    t0 = time.time()
    companies, filings, closes, fxw = load()
    f, ch, rets = factors(companies, filings, closes, fxw)
    print(time.time() - t0)
    print(f.describe().T)
    f.to_csv("flib_factors.csv")
    ch.to_parquet("flib_chars.parquet")
    rets.to_parquet("flib_rets.parquet")

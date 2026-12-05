import numpy as np, pandas as pd
import c8ref as R
exec(open("c84_figures.py").read().split("# spanning")[1].split("for cols in")[0].replace("sp = R.spread(P, \"score\")  # dated by month earned", ""))
P = R.panel("founder_panel.parquet")
P["raw"] = P.founder_stake.where(P.founder_stake > 0)
inc = pd.read_parquet("out/quarterly_income.parquet")
def latest_income(dates):
    out = []
    for d in dates:
        known = inc[inc.published_on <= d].sort_values(["published_on", "filing_id"])
        v = known.drop_duplicates(["company_id", "period_end"], keep="last").sort_values("period_end").drop_duplicates("company_id", keep="last")
        out.append(v.assign(date=d)[["date", "company_id", "net_income_m"]])
    return pd.concat(out)
P = P.merge(latest_income(sorted(P.date.unique())), on=["date", "company_id"], how="left")
E = P[(P.founder_stake > 0) & (P.net_income_m > 0)].copy(); E["pscore"] = R.founder_score(E)
P = P.merge(E[["date", "company_id", "pscore"]], on=["date", "company_id"], how="left")
for col in ("raw", "pscore"):
    sp = R.spread(P, col)
    for cols in (["MKT_RF", "SMB", "HML", "QUAL", "MOM"], ["MKT_RF", "SMB", "HML"], ["MKT_RF"]):
        res, n, r2 = nw_reg(sp, F[cols]); print(col, cols, n, "r2 %.3f" % r2, {k: (round(v[0], 4), round(v[1], 2)) for k, v in res.items()}, "alpha annual", round(12 * res["alpha"][0], 4))
    P["n_" + col] = R.neutralise(P, col); icn = R.ic_series(P, "n_" + col); ic = R.ic_series(P, col)
    print(col, "IC", round(ic.mean(), 5), round(R.nw_t(ic), 2), "neutral IC", round(icn.mean(), 5), round(R.nw_t(icn), 2), len(icn))

def factor_2x3(frame, col):
    out = {}
    for d, g in frame.groupby("date"):
        size_bp = g.mcap.median()
        s = g[g[col].notna()]
        lo, hi = s[col].quantile([0.3, 0.7])
        row = {}
        for sn, sm in (("S", s.mcap <= size_bp), ("B", s.mcap > size_bp)):
            for cn, cm in (("L", s[col] <= lo), ("H", s[col] >= hi)):
                x = s[sm & cm]; row[sn + cn] = (x.next_return * x.mcap).sum() / x.mcap.sum()
        out[g.return_date.iloc[0]] = 0.5 * (row["SH"] + row["BH"]) - 0.5 * (row["SL"] + row["BL"])
    return pd.Series(out)
for col in ("pscore",):
    fac = factor_2x3(P, col)
    print("2x3 factor mean annual", 12 * fac.mean(), R.nw_t(fac))
    for cols in (["MKT_RF", "SMB", "HML", "QUAL", "MOM"], ["MKT_RF", "SMB", "HML", "QUAL"], ["MKT_RF"]):
        res, n, r2 = nw_reg(fac, F[cols]); print(col, cols, n, "r2 %.3f" % r2, {k: (round(v[0], 4), round(v[1], 2)) for k, v in res.items()}, "alpha annual", round(12 * res["alpha"][0], 4))

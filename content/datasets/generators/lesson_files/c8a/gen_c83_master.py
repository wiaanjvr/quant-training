"""C8.3 Master: quarterly_income.parquet (every filing version's net income, from screening.db) and the keys for the
profitable-founder signal."""
import sqlite3
import numpy as np, pandas as pd
import c8ref as R
con = sqlite3.connect(f"file:{R.V1 / 'screening' / 'screening.db'}?mode=ro", uri=True)
income = pd.read_sql("SELECT filing_id, company_id, fiscal_year, fiscal_quarter, period_end, published_on, net_income_m FROM filings",
                     con, parse_dates=["period_end", "published_on"])
income.to_parquet("out/quarterly_income.parquet", index=False, compression="zstd", compression_level=19)
P = R.panel(); F = R.founders()
S = R.state(P, F)
def latest_income(dates):
    out = []
    for d in dates:
        known = income[income.published_on <= d].sort_values(["published_on", "filing_id"])
        v = known.drop_duplicates(["company_id", "period_end"], keep="last").sort_values("period_end").drop_duplicates("company_id", keep="last")
        out.append(v.assign(date=d)[["date", "company_id", "net_income_m"]])
    return pd.concat(out)
S = S.merge(latest_income(sorted(P.date.unique())), on=["date", "company_id"], how="left")
fam = S[S.founder_stake > 0].copy()
fam["profitable"] = fam.net_income_m > 0
print("family rows", len(fam), "excluded share", 1 - fam.profitable.mean(), "null income", fam.net_income_m.isna().sum())
elig = fam[fam.profitable].copy()
elig["score"] = R.founder_score(elig)
ic = R.ic_series(elig, "score"); sp = R.spread(elig, "score")
print("signal IC", ic.mean(), R.t_stat(ic), R.nw_t(ic), "spread", 12 * sp.mean(), R.t_stat(sp))
S["score"] = R.founder_score(S); ic0 = R.ic_series(S, "score")
print("plain IC", ic0.mean(), R.nw_t(ic0))
print("scored", elig.score.notna().sum())

"""C8.4: signal_panel.parquet = founder_panel.parquet plus `score` (the founder score, c8_definitions.md section 3) and
`signal` (Eleanor's version from C8.3's Master: the same score among family companies whose latest known quarter shows a
profit). And every figure the lesson quotes."""
import numpy as np, pandas as pd
import c8ref as R
P = R.panel("founder_panel.parquet")
inc = pd.read_parquet("out/quarterly_income.parquet")


def latest_income(dates):
    out = []
    for d in dates:
        known = inc[inc.published_on <= d].sort_values(["published_on", "filing_id"])
        v = known.drop_duplicates(["company_id", "period_end"], keep="last").sort_values("period_end", kind="stable").drop_duplicates("company_id", keep="last")
        out.append(v.assign(date=d)[["date", "company_id", "net_income_m"]])
    return pd.concat(out)


P["score"] = R.founder_score(P)
L = P.merge(latest_income(sorted(P.date.unique())), on=["date", "company_id"], how="left")
E = L[(L.founder_stake > 0) & (L.net_income_m > 0)].copy()
E["signal"] = R.founder_score(E)
P = P.merge(E[["date", "company_id", "signal"]], on=["date", "company_id"], how="left")
P.to_parquet("out/signal_panel.parquet", index=False, compression="zstd", compression_level=19)
print(P.shape, P.signal.notna().sum(), P.score.notna().sum())

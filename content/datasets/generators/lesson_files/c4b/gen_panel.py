"""C4.8 Explore: panel.parquet, one row per company and month end: point-in-time market cap and book-to-market (the
definitions sheet, section 10), the USD return over the following month (delisting returns included), and whether the
company survived to 2026-10-30."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, ".")
import flib
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
companies, filings, closes, fx = flib.load()
ch = pd.read_parquet(f"{OUT}/chars.parquet"); rets = pd.read_parquet(f"{OUT}/rets.parquet"); rets.columns = rets.columns.astype(int)
me = flib.month_ends(closes)
nxt = dict(zip(me[:-1], me[1:]))
long = rets.stack().rename("r").reset_index().rename(columns={"level_0": "date", "level_1": "company_id"})
long.columns = ["ret_date", "company_id", "next_return"]
ch["ret_date"] = ch["date"].map(nxt)
panel = ch[["date", "company_id", "mcap", "bm", "ret_date"]].merge(long, on=["ret_date", "company_id"], how="left").drop(columns="ret_date")
panel = panel[panel["date"] < me[-1]]
panel["survivor"] = panel["company_id"].map(companies["delisted_on"].isna())
panel = panel[panel["mcap"].notna()].reset_index(drop=True)
panel["company_id"] = panel["company_id"].astype("int64")
panel.to_parquet(f"{OUT}/panel.parquet", index=False)
print(panel.shape, panel.head(), panel.next_return.isna().sum())

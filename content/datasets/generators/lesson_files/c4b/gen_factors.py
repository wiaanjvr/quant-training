"""factors_monthly.csv: the firm's factor library (definitions sheet, section 10) on the screening database."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, ".")
import flib
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
companies, filings, closes, fx = flib.load()
f, ch, rets = flib.factors(companies, filings, closes, fx)
me = flib.month_ends(closes)
bills = pd.read_csv(f"{OUT}/usd_bills_monthly.csv", parse_dates=["date"]).set_index("date")["yield_3m"]
rf = pd.Series(bills.shift(1).to_numpy() / 12, index=bills.index)
out = pd.DataFrame({"MKT_RF": f["MKT"] - rf.reindex(f.index), "SMB": f["SMB"], "HML": f["HML"], "MOM": f["MOM"],
                    "QUAL": f["QUAL"], "LOWVOL": f["LOWVOL"], "RF": rf.reindex(f.index)})
out = out.loc[out[["MKT_RF", "SMB", "HML"]].notna().all(axis=1).idxmax():]
out.index = out.index.strftime("%Y-%m-%d"); out.index.name = "date"
out.to_csv(f"{OUT}/factors_monthly.csv", float_format="%.10f")
ch.to_parquet(f"{OUT}/chars.parquet"); rets.to_parquet(f"{OUT}/rets.parquet")
print(out.head(3)); print(out.tail(2)); print(out.count())

"""usd_bills_monthly.csv: the USD 3-month government yield on every screening month end, 2021-01-29 to 2026-10-30.

From 2023-11-30 the values are yield_curves.csv's USD 3M yield on that date, exactly. yield_curves.csv begins on
2023-11-01, so the earlier month ends (the firm's cash-desk record) follow a fictional path: near zero through 2021,
a hiking cycle through 2022 and 2023, joining the first yield in yield_curves.csv. Seeded; five decimal places."""
import sys
import numpy as np, pandas as pd
D = "/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/"
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
sys.path.insert(0, ".")
import flib
companies, filings, closes, fx = flib.load()
me = flib.month_ends(closes)
yc = pd.read_csv(D + "finance/yield_curves.csv", parse_dates=["date"])
u = yc[(yc.currency == "USD") & (yc.tenor == "3M")].set_index("date")["yield"]
anchors = {"2021-01-29": 0.0007, "2021-12-31": 0.0006, "2022-02-28": 0.0032, "2022-06-30": 0.0165, "2022-09-30": 0.0331,
           "2022-12-30": 0.0442, "2023-03-31": 0.0485, "2023-06-30": 0.0528, "2023-08-31": 0.0546, "2023-10-31": 0.0547}
a = pd.Series(anchors); a.index = pd.to_datetime(a.index)
early = me[me < "2023-11-01"]
path = np.interp(early.asi8, a.index.asi8, a.to_numpy())
rng = np.random.default_rng(20261201)
path = np.round(np.maximum(path + rng.normal(0, 0.00015, len(path)), 0.0002), 5)
late = me[me >= "2023-11-01"]
values = np.concatenate([path, u.reindex(late).to_numpy()])
assert not np.isnan(values).any()
pd.DataFrame({"date": me.strftime("%Y-%m-%d"), "yield_3m": values}).to_csv(f"{OUT}/usd_bills_monthly.csv", index=False, float_format="%.5f")
print(pd.read_csv(f"{OUT}/usd_bills_monthly.csv").to_string())

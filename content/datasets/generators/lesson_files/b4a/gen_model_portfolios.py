"""Generator for B4.1's model_portfolios.csv: the firm's four model portfolios built from the frozen fund NAVs in
v1/finance/fund_prices.csv, starting at 100 and rebalanced to fixed weights on the last business day of each month.
`income` launches on 2026-02-02 and is empty before that."""
import numpy as np, pandas as pd, sys
from pathlib import Path
D = Path("/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/")
fp = pd.read_csv(D / "finance/fund_prices.csv", parse_dates=["date"])
nav = fp.pivot(index="date", columns="fund_id", values="nav")
fr = nav.pct_change()
MODELS = {"cautious": ({"MWEI": 0.30, "SGBE": 0.60, "KGLD": 0.10}, "2023-11-01"),
          "balanced": ({"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10}, "2023-11-01"),
          "growth": ({"MWEI": 0.85, "SGBE": 0.10, "KGLD": 0.05}, "2023-11-01"),
          "income": ({"MWEI": 0.40, "SGBE": 0.55, "KGLD": 0.05}, "2026-02-02")}
dates = nav.index
month_end = set(pd.Series(dates, index=dates).resample("ME").last().tolist())
out = {}
for name, (w, launch) in MODELS.items():
    funds = list(w); weights = np.array([w[f] for f in funds])
    vals = []
    value = None
    for d, date in enumerate(dates):
        if date < pd.Timestamp(launch):
            vals.append(np.nan); continue
        if value is None:
            value = 100.0; hold = value * weights
        else:
            hold = hold * (1 + fr[funds].iloc[d].to_numpy()); value = hold.sum()
            if date in month_end: hold = value * weights
        vals.append(round(value, 4))
    out[name] = vals
df = pd.DataFrame(out, index=dates); df.index.name = "date"
L = Path("/Users/wiaanjvr/Documents/quant-training/content/lessons/B4/B4.1")
for sub in ["files", "implement/files", "apply/files", "master/files"]:
    (L / sub).mkdir(parents=True, exist_ok=True)
    df.to_csv(L / sub / "model_portfolios.csv", float_format="%.4f")
print(df.head(3)); print(df.tail(3)); print(df.income.first_valid_index(), df.income.count())

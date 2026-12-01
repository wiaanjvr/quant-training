"""Ingrid's stress history for B1.6: daily NAV returns of five USD funds as her sheet holds them.

MWEF joined the approved list for trust accounts on 17 June 2026, so her sheet has it only from then.
A few days are missing where her price feed failed (KGLD five days, HAEF three days).
"""
import numpy as np, pandas as pd
D = "/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/"
navs = pd.read_csv(D + "finance/fund_prices.csv").pivot(index="date", columns="fund_id", values="nav")
funds = ["MWEI", "MWEF", "HAEF", "SGBE", "KGLD"]
R = navs[funds].pct_change(fill_method=None).iloc[1:].round(10)
R.loc[:"2026-06-16", "MWEF"] = np.nan
for d in ["2024-03-12", "2024-09-05", "2025-02-18", "2025-11-04", "2026-08-20"]:
    R.loc[d, "KGLD"] = np.nan
for d in ["2024-07-01", "2025-06-10", "2026-09-29"]:
    R.loc[d, "HAEF"] = np.nan
R.index.name = "date"
out = "/Users/wiaanjvr/Documents/quant-training/content/lessons/B1/B1.6/files/stress_history.csv"
R.to_csv(out, float_format="%.10f")
print(R.notna().sum().to_dict(), len(R))

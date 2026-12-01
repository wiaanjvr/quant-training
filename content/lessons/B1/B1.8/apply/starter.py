# Halberd's style analysis: style_betas, weakest_direction, truncated_betas and share_kept.
import numpy as np
import pandas as pd

navs = pd.read_csv("fund_prices.csv").pivot(index="date", columns="fund_id", values="nav")
returns = navs.pct_change(fill_method=None).iloc[1:]
products = ["MWEI", "MWEF", "SGBE", "KGLD", "CPIT"]
F = returns[products].to_numpy()
y = returns["HAEF"].to_numpy()

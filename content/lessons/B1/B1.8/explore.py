# Explore: Halberd on five products, two of them the same index. Nothing here is graded.
import numpy as np
import pandas as pd

navs = pd.read_csv("fund_prices.csv").pivot(index="date", columns="fund_id", values="nav")
returns = navs.pct_change(fill_method=None).iloc[1:]
products = ["MWEI", "MWEF", "SGBE", "KGLD", "CPIT"]


def fit_on(rows):
    """Centred drivers and Halberd's centred returns over the given rows."""
    F = returns[products].to_numpy()[rows]
    y = returns["HAEF"].to_numpy()[rows]
    return F - F.mean(axis=0), y - y.mean()


Fc, yc = fit_on(slice(None))                      # (782, 5) and (782,): every column minus its mean
half = len(Fc) // 2
for label, rows in [("whole history", slice(None)), ("first half", slice(0, half)), ("second half", slice(half, None))]:
    F_part, y_part = fit_on(rows)
    beta, *_ = np.linalg.lstsq(F_part, y_part, rcond=None)
    print(f"{label:>13}:", dict(zip(products, beta.round(3))))

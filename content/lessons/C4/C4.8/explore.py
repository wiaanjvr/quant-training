# Explore: one long-short value spread, built four ways. Nothing here is graded.
import numpy as np
import pandas as pd

panel = pd.read_parquet("panel.parquet")         # date, company_id, mcap, bm, next_return, survivor
factors = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")


def spread(panel, signal="bm", weight="value"):
    """Long the top 30% on `signal`, short the bottom 30%, at each month end; returns dated by formation month."""
    out = {}
    for date, month in panel.dropna(subset=[signal, "next_return"]).groupby("date"):
        low, high = month[signal].quantile([0.3, 0.7])

        def leg(x):
            weights = x["mcap"] if weight == "value" else np.ones(len(x))
            return np.average(x["next_return"], weights=weights)

        out[date] = leg(month[month[signal] >= high]) - leg(month[month[signal] <= low])
    return pd.Series(out)


value = spread(panel)
print(f"value-weighted value spread: {12 * value.mean():.4f} a year over {len(value)} months, "
      f"t = {value.mean() / value.std() * np.sqrt(len(value)):.2f}")
print(factors[["MKT_RF", "SMB", "HML"]].describe().round(4))

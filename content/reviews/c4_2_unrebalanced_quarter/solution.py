import pandas as pd


def quarter_drift(nav, weights, start, end):
    """Buy-and-hold from `start` to `end`: the return, the drifted weights and each fund's contribution."""
    growth = nav.loc[end, weights.index] / nav.loc[start, weights.index]
    value = float((weights * growth).sum())
    return {"return": value - 1, "weights": weights * growth / value, "contributions": weights * (growth - 1)}


nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
result = quarter_drift(nav, pd.Series({"MWEF": 0.60, "SGBE": 0.40}), pd.Timestamp("2026-06-30"), pd.Timestamp("2026-09-30"))
print(round(result["return"], 4), result["weights"].round(4).to_dict(), result["contributions"].round(4).to_dict())

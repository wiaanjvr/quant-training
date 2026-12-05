"""Every figure in C7.5's prose, questions and dialogue (run from the repository root, sandbox python)."""
import math

import pandas as pd

ROOT = "content/datasets/v1"
fx = pd.read_csv(f"{ROOT}/market/fx_rates.csv")
yc = pd.read_csv(f"{ROOT}/finance/yield_curves.csv")
fut = pd.read_csv("content/lessons/C7/C7.5/apply/files/usdzar_futures.csv")
D = "2026-10-30"
zar = 1 / fx[fx.currency == "ZAR"].set_index("date")["usd_per_unit"]
mm = yc[yc.tenor.isin(["3M", "6M"])].pivot_table(index=["date", "currency"], columns="tenor", values="yield")


def fwd(date, delivery, tenor="6M"):
    days = (pd.Timestamp(delivery) - pd.Timestamp(date)).days
    return zar[date] * (1 + mm.loc[(date, "ZAR"), tenor] * days / 365) / (1 + mm.loc[(date, "USD"), tenor] * days / 360)


S, F = zar[D], fwd(D, "2027-04-30")
print("spot", round(S, 4), "6M forward", round(F, 4), "points", round((F - S) * 1e4, 1), "premium", round(F / S - 1, 5))
print("USD 4.5m: locked", round(4_500_000 * F, 2), "at spot", round(4_500_000 * S, 2))
print("growth factors", 1 + 0.06859 * 182 / 365, 1 + 0.03343 * 182 / 360, "cc", math.log(1 + 0.06859 * 182 / 365) / (182 / 365), math.log(1 + 0.03343 * 182 / 360) / (182 / 365))
print("3M forward", round(fwd(D, "2027-01-29", "3M"), 4))
for months, tenor in ((6, "6M"), (3, "3M")):
    dates = list(zar.index)
    ends = pd.Series(dates, index=pd.to_datetime(dates)).groupby(pd.Grouper(freq="ME")).last()
    above = total = 0
    for start in ends:
        later = [d for d in dates if pd.Timestamp(d) >= pd.Timestamp(start) + pd.DateOffset(months=months)]
        if not later:
            break
        total += 1
        above += fwd(start, later[0], tenor) > zar[later[0]]
    print(f"{months}M forward above later spot in {above} of {total} months")
first, last = fut.iloc[0], fut.iloc[-1]
print("futures hedge: F0", first.settlement, "close spot", last.spot, "close futures", last.settlement, "effective", round(first.settlement + last.spot - last.settlement, 4))
print("margin on USD 4.5m short", round((last.settlement - first.settlement) * 4_500_000, 2))
print("gold 1y forward", round(1888.28 * math.exp(0.033953 + 0.0012), 4))

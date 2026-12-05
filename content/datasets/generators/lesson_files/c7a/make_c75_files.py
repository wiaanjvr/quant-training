"""Purpose-built files for C7.5.

    backend/sandbox/.venv/bin/python content/datasets/generators/lesson_files/c7a/make_c75_files.py <out dir>

usdzar_futures.csv  date, spot (ZAR per USD from v1/market/fx_rates.csv), settlement: the daily settlement price of a
                    fictional exchange's USD/ZAR future (contract USD 10,000) expiring Tuesday 15 December 2026, from
                    30 April to 30 October 2026. The exchange publishes covered-interest-parity prices: spot times
                    (1 + y_ZAR tau / 365) / (1 + y_USD tau / 360), tau the days to expiry, each money-market yield
                    interpolated linearly in days between 3M (91 days) and 6M (182 days) from v1/finance/yield_curves.csv
                    and held at the 6M yield beyond; rounded to 4 dp.
dealer_quotes.csv   a dealer's sheet on 30 October 2026: forwards and futures with the inputs the no-arbitrage price
                    needs, all rates continuously compounded. Planted: EUR/USD 1Y below fair (reverse cash and carry),
                    gold Dec 2027 above fair (cash and carry), Brent Jun 2027 above full carry (cash and carry), the
                    equity index future below fair (reverse cash and carry); Brent Mar 2027 and Dec 2027 sit below full
                    carry (backwardation-like: a convenience yield, not an arbitrage).
"""
import csv
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path("content/datasets/v1")
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
OUT.mkdir(parents=True, exist_ok=True)
fx = pd.read_csv(ROOT / "market/fx_rates.csv")
yc = pd.read_csv(ROOT / "finance/yield_curves.csv")
cm = pd.read_csv(ROOT / "finance/commodities.csv")
idx = pd.read_csv(ROOT / "market/index.csv")

zar = fx[fx.currency == "ZAR"].set_index("date")["usd_per_unit"]
mm = yc[yc.tenor.isin(["3M", "6M"])].pivot_table(index=["date", "currency"], columns="tenor", values="yield")
EXPIRY = pd.Timestamp("2026-12-15")
rows = []
for day in sorted(d for d in zar.index if "2026-04-30" <= d <= "2026-10-30"):
    tau = (EXPIRY - pd.Timestamp(day)).days
    def y(cur):
        a, b = mm.loc[(day, cur), "3M"], mm.loc[(day, cur), "6M"]
        return float(np.interp(tau, [91, 182], [a, b]))
    spot = 1 / zar[day]
    rows.append([day, f"{spot:.4f}", f"{spot * (1 + y('ZAR') * tau / 365) / (1 + y('USD') * tau / 360):.4f}"])
with open(OUT / "usdzar_futures.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["date", "spot", "settlement"])
    w.writerows(rows)

# ---- dealer sheet ------------------------------------------------------------------------------------------
sys.path.insert(0, str(Path(__file__).parent))
from ref import bootstrap, curve_quotes, discount  # noqa: E402

D = "2026-10-30"
zero = {}
for c in ("USD", "GBP", "EUR", "ZAR"):
    ts, dfs = bootstrap(curve_quotes(c, D), c)
    zero[c] = lambda t, ts=ts, dfs=dfs: float(-math.log(discount(ts, dfs, t)) / t)
usd_per = fx[fx.date == D].set_index("currency")["usd_per_unit"]
gold = float(cm[(cm.date == D) & (cm.commodity == "gold")].price_usd.iloc[0])
brent = float(cm[(cm.date == D) & (cm.commodity == "brent")].price_usd.iloc[0])
level = float(idx[idx.date == D].level.iloc[0])


def fair(s, t, r, q=0.0, u=0.0):
    return s * math.exp((r + u - q) * t)


sheet = []
def add(name, asset, spot, years, rate, income, storage, cost, tweak):
    f = fair(spot, years, rate, income, storage)
    sheet.append([name, asset, round(spot, 4), round(f * (1 + tweak), 4), round(years, 6), round(rate, 6), round(income, 6), round(storage, 6), cost])

t6, t1y, t2 = 182 / 365, 1.0, 1.0
add("USD/ZAR 6M forward", "fx", 1 / usd_per["ZAR"], t6, zero["ZAR"](t6), zero["USD"](t6), 0.0, 0.0005, 0.0001)
add("USD/ZAR 1Y forward", "fx", 1 / usd_per["ZAR"], 1.0, zero["ZAR"](1.0), zero["USD"](1.0), 0.0, 0.0005, -0.0003)
add("GBP/USD 6M forward", "fx", usd_per["GBP"], t6, zero["USD"](t6), zero["GBP"](t6), 0.0, 0.0005, 0.0002)
add("EUR/USD 1Y forward", "fx", usd_per["EUR"], 1.0, zero["USD"](1.0), zero["EUR"](1.0), 0.0, 0.0005, -0.0040)
tj, td = (pd.Timestamp("2027-06-28") - pd.Timestamp(D)).days / 365, (pd.Timestamp("2027-12-29") - pd.Timestamp(D)).days / 365
add("Gold Jun 2027 future", "investment", gold, tj, zero["USD"](tj), 0.0, 0.0012, 0.001, 0.0004)
add("Gold Dec 2027 future", "investment", gold, td, zero["USD"](td), 0.0, 0.0012, 0.001, 0.0065)
tm, tju, tdc = (pd.Timestamp("2027-02-26") - pd.Timestamp(D)).days / 365, (pd.Timestamp("2027-05-28") - pd.Timestamp(D)).days / 365, (pd.Timestamp("2027-11-30") - pd.Timestamp(D)).days / 365
add("Brent Mar 2027 future", "consumption", brent, tm, zero["USD"](tm), 0.0, 0.05, 0.002, -0.006)
add("Brent Jun 2027 future", "consumption", brent, tju, zero["USD"](tju), 0.0, 0.05, 0.002, 0.009)
add("Brent Dec 2027 future", "consumption", brent, tdc, zero["USD"](tdc), 0.0, 0.05, 0.002, -0.035)
add("Index Mar 2027 future", "investment", level, tm, zero["USD"](tm), 0.022, 0.0, 0.0008, -0.004)
with open(OUT / "dealer_quotes.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["instrument", "asset", "spot", "quote", "years", "rate", "income", "storage", "cost"])
    w.writerows(sheet)
print("wrote", OUT / "usdzar_futures.csv", OUT / "dealer_quotes.csv")

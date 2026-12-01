"""Generator for B4.3's thursley_record.csv: 36 month-end returns, November 2023 to October 2026, of the Thursley
Global Equity Fund and its benchmark (the firm's universe index, month-end levels, November 2023 measured from the
first close on 1 November). The fund's monthly active return is drawn N(0.02/12, 0.06/sqrt(12)); the seed is the
first in a fixed range whose sample gives an annualised mean active return of 0.020 +- 0.0005 and a tracking error
of 0.060 +- 0.002, so that the record matches the manager's pitch."""
import sys
import numpy as np, pandas as pd
from pathlib import Path
from scipy import stats
D = Path("/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/market/index.csv")
lv = pd.read_csv(D, parse_dates=["date"]).set_index("date")["level"]
me = lv.resample("ME").last()
bench = pd.concat([pd.Series([lv.iloc[0]], index=[lv.index[0]]), me]).pct_change().dropna().round(4)
assert len(bench) == 36
for seed in range(20261201, 20263000):
    rng = np.random.default_rng(seed)
    act = rng.normal(0.02 / 12, 0.06 / np.sqrt(12), 36)
    fund = (bench.to_numpy() + act).round(4)
    a = fund - bench.to_numpy()
    if abs(a.mean() * 12 - 0.020) < 0.0005 and abs(a.std(ddof=1) * np.sqrt(12) - 0.060) < 0.002:
        break
print(seed, a.mean() * 12, a.std(ddof=1) * np.sqrt(12), stats.skew(a), stats.kurtosis(a))
lo, hi = stats.t.interval(0.95, 35, loc=a.mean(), scale=a.std(ddof=1) / 6)
print("95% annual", lo * 12, hi * 12, "z", (a.mean() - 1.96 * a.std(ddof=1) / 6) * 12)
df = pd.DataFrame({"month": me.index.strftime("%Y-%m"), "fund_return": fund, "benchmark_return": bench.to_numpy()})
if "--write" in sys.argv:
    L = Path("/Users/wiaanjvr/Documents/quant-training/content/lessons/B4/B4.3")
    for sub in ["files", "implement/files", "master/files"]:
        (L / sub).mkdir(parents=True, exist_ok=True)
        df.to_csv(L / sub / "thursley_record.csv", index=False, float_format="%.4f")
print(df.head(3)); print(df.tail(2))

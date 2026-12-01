"""Generator for B4.10's dividend_cohorts.csv: Tobias's dividend-raiser cohorts for FY2023 and FY2024, built by
B4.4's rules from v1/market/fundamentals.csv, prices.csv and securities.csv. The cohort for fiscal year Y is every
company whose dividend per share for Y - 1 was above zero; it raised if its FY Y dividend is above the FY Y - 1 one.
Its next-year return is the price return in the listing currency from the close on the first trading day on or after
1 March of Y + 1 to the close on the last trading day before 1 March of Y + 2. Returns are written to 6 places."""
import sys
from pathlib import Path

import pandas as pd

D = Path("/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/market")
fund = pd.read_csv(D / "fundamentals.csv")
closes = pd.read_csv(D / "prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
sectors = pd.read_csv(D / "securities.csv").set_index("ticker")["sector"]
dps = fund.pivot(index="ticker", columns="fiscal_year", values="dividend_per_share")
frames = []
for year in (2023, 2024):
    payers = dps.index[dps[year - 1] > 0]
    start = closes.index[closes.index >= f"{year + 1}-03-01"][0]
    end = closes.index[closes.index < f"{year + 2}-03-01"][-1]
    frames.append(pd.DataFrame({"fiscal_year": year, "ticker": payers, "sector": sectors[payers].to_numpy(),
                                "raised": (dps.loc[payers, year] > dps.loc[payers, year - 1]).to_numpy(),
                                "next_year_return": (closes.loc[end, payers] / closes.loc[start, payers] - 1).round(6).to_numpy()}))
out = pd.concat(frames, ignore_index=True)
if "--write" in sys.argv:
    for target in sys.argv[sys.argv.index("--write") + 1:]:
        Path(target).mkdir(parents=True, exist_ok=True)
        out.to_csv(Path(target) / "dividend_cohorts.csv", index=False)
print(out.groupby("fiscal_year").agg(n=("ticker", "size"), raisers=("raised", "sum")))
print(out.head())

"""C8.2 to C8.4: the clean monthly research panel and the founder panel, built from screening.db and founders.csv
by the same functions that measured the founder traps (build_founders.py), so lesson figures and the manifest agree.

    research_panel.parquet  one row per company and formation month end (2021-05-31 to 2026-09-30) with a market cap:
                            date, company_id, ticker, sector, mcap (USD m), bm, roe, mom, next_return (USD, the month
                            ending at the next month end, delisting return included), return_date (that next month
                            end: the month in which next_return is earned), survivor (still listed on 2026-10-30)
    founder_panel.parquet   the same rows plus founder_ceo and founder_stake in force on `date` (published dating;
                            NaN when nothing about the company is published yet)

Run from this folder with the sandbox Python: ../../../../../backend/sandbox/.venv/bin/python gen_panels.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import build_founders as bf  # noqa: E402

OUT = Path(__file__).resolve().parent / "out"


def build():
    companies, filings, closes, fxw = bf.load()
    rets = bf.monthly_returns(closes)
    me = bf.month_ends(closes)
    nxt = dict(zip(me[:-1], me[1:]))
    ch = bf.characteristics(companies, filings, closes, fxw)
    ch["ret_date"] = ch["date"].map(nxt)
    long = rets.stack().rename("next_return").rename_axis(["ret_date", "company_id"]).reset_index()
    panel = ch[ch["mcap"].notna() & (ch["date"] >= "2021-05-31") & (ch["date"] < me[-1])]
    panel = panel.merge(long, on=["ret_date", "company_id"], how="left").rename(columns={"ret_date": "return_date"})
    panel = panel.merge(companies[["ticker", "sector", "delisted_on"]], left_on="company_id", right_index=True)
    panel["survivor"] = panel["delisted_on"].isna()
    panel = panel[["date", "company_id", "ticker", "sector", "mcap", "bm", "roe", "mom", "next_return", "return_date", "survivor"]]
    panel = panel.sort_values(["date", "company_id"]).reset_index(drop=True)
    panel["company_id"] = panel["company_id"].astype("int64")
    # Rounded so the files compress: market caps to the nearest USD 10,000, ratios and returns to 6 decimal places.
    panel["mcap"] = panel["mcap"].round(2)
    for column in ("bm", "roe", "mom", "next_return"):
        panel[column] = panel[column].round(6)
    founders = pd.read_csv(bf.OUT / "founders.csv", parse_dates=["effective_on", "published_on"])
    state = bf.state(founders, sorted(panel["date"].unique()), "published_on")
    fp = panel.merge(state, on=["date", "company_id"], how="left")
    return panel, fp, founders


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    panel, fp, founders = build()
    panel.to_parquet(OUT / "research_panel.parquet", index=False, compression="zstd", compression_level=19)
    fp.to_parquet(OUT / "founder_panel.parquet", index=False, compression="zstd", compression_level=19)
    print(panel.shape, fp.shape, panel["next_return"].isna().sum(), fp["founder_stake"].isna().sum())
    print(panel.dtypes)

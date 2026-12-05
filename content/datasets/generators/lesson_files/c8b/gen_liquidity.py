"""C8.7 onwards: the dealing desk's liquidity estimates for every company-month of the research panel
(docs/briefs/c8_definitions.md section 10). A stated function of what was known at each formation date:

    daily_vol   sample sd (ddof=1) of the company's USD monthly returns over the (up to) 12 months ending at the date,
                over sqrt(21); at least 3 returns, otherwise that date's median daily_vol
    adv_usd_m   0.005 x mcap (USD millions a day)
    spread_bps  15 x (mcap / 1000) ** -0.45 x (daily_vol / 0.02), clipped to [2, 300]

Writes out/liquidity.parquet (copy to content/datasets/lessons/C8/). Run with the sandbox Python.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import build_founders as bf  # noqa: E402

LESSON_DATA = HERE.parents[2] / "lessons" / "C8"


def build():
    _, _, closes, _ = bf.load()
    monthly = bf.monthly_returns(closes)  # rows: month ends from the second, returns earned over each month
    panel = pd.read_parquet(LESSON_DATA / "research_panel.parquet")[["date", "company_id", "mcap"]]
    rows = []
    for d in sorted(panel["date"].unique()):
        window = monthly[monthly.index <= d].tail(12)
        count = window.notna().sum()
        vol = window.std(ddof=1).where(count >= 3) / np.sqrt(21)
        day = panel[panel["date"] == d].copy()
        day["daily_vol"] = vol.reindex(day["company_id"]).to_numpy()
        day["daily_vol"] = day["daily_vol"].fillna(day["daily_vol"].median())
        rows.append(day)
    out = pd.concat(rows, ignore_index=True)
    out["daily_vol"] = out["daily_vol"].round(6)
    out["adv_usd_m"] = (0.005 * out["mcap"]).round(4)
    out["spread_bps"] = (15 * (out["mcap"] / 1000) ** -0.45 * (out["daily_vol"] / 0.02)).clip(2, 300).round(1)
    return out[["date", "company_id", "daily_vol", "adv_usd_m", "spread_bps"]].sort_values(["date", "company_id"]).reset_index(drop=True)


if __name__ == "__main__":
    out = build()
    (HERE / "out").mkdir(exist_ok=True)
    out.to_parquet(HERE / "out" / "liquidity.parquet", index=False, compression="zstd", compression_level=19)
    print(out.shape)
    print(out.describe().round(4))

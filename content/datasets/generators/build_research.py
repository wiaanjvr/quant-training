"""Build the v1 research exports: the screening universe as a careless data vendor would sell it.

    backend/sandbox/.venv/bin/python content/datasets/generators/build_research.py

Reads ``v1/screening/screening.db`` (never writes it) and writes ``v1/research/``:

    vendor_prices.csv        month-end closes, but only for the companies still listed at the end of the data:
                             every company that was delisted has vanished from history (survivorship bias)
    vendor_fundamentals.csv  one row per company and fiscal quarter, stamped with the period end, holding the
                             latest restated figures: no publication date, so a backtest that joins on the
                             period end uses numbers before anyone could have read them (look-ahead bias),
                             and restated numbers before they were restated
    manifest.json            what each trap hides, measured

The clean data, with delisted companies, publication dates and every version of every filing, is the
screening database itself. Deterministic: no randomness at all.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

import pandas as pd

V1 = Path(__file__).resolve().parent.parent / "v1"
DB = V1 / "screening" / "screening.db"
OUT = V1 / "research"


def main() -> None:
    with sqlite3.connect(f"file:{DB}?mode=ro", uri=True) as connection:
        companies = pd.read_sql("SELECT * FROM companies", connection)
        prices = pd.read_sql("SELECT company_id, date, close FROM prices", connection)
        filings = pd.read_sql("SELECT * FROM filings", connection)

    last_date = prices["date"].max()
    survivors = set(companies.loc[companies["delisted_on"].isna(), "company_id"])
    prices = prices.merge(companies[["company_id", "ticker"]], on="company_id")
    vendor_prices = prices[prices["company_id"].isin(survivors)][["date", "ticker", "close"]].sort_values(["date", "ticker"])

    latest = filings.sort_values("published_on").groupby(["company_id", "fiscal_year", "fiscal_quarter"]).tail(1)
    latest = latest.merge(companies[["company_id", "ticker"]], on="company_id")
    columns = ["ticker", "fiscal_year", "fiscal_quarter", "period_end", "revenue_m", "ebitda_m", "net_income_m",
               "free_cash_flow_m", "dividends_m", "total_equity_m", "total_debt_m", "cash_m", "shares_m"]
    vendor_fundamentals = latest[latest["company_id"].isin(survivors)][columns].sort_values(["ticker", "fiscal_year", "fiscal_quarter"])

    # Measure the traps, so that lessons can quote them and checks can rely on them.
    ordered = prices.sort_values(["company_id", "date"])
    monthly = ordered.groupby("company_id")["close"].pct_change()
    all_mean = float(monthly.mean())
    survivor_mean = float(monthly[ordered["company_id"].isin(survivors)].mean())
    dead_mean = float(monthly[~ordered["company_id"].isin(survivors)].mean())
    first_versions = filings.sort_values("published_on").groupby(["company_id", "fiscal_year", "fiscal_quarter"]).head(1)
    lag_days = (pd.to_datetime(filings["published_on"]) - pd.to_datetime(filings["period_end"])).dt.days
    restated = filings.groupby(["company_id", "fiscal_year", "fiscal_quarter"]).size()
    first = first_versions.set_index(["company_id", "fiscal_year", "fiscal_quarter"])["net_income_m"]
    last = latest.set_index(["company_id", "fiscal_year", "fiscal_quarter"])["net_income_m"]
    changed = (first - last).abs() > 1e-9

    OUT.mkdir(parents=True, exist_ok=True)
    files = {}
    for name, frame in (("vendor_prices.csv", vendor_prices), ("vendor_fundamentals.csv", vendor_fundamentals)):
        text = frame.to_csv(index=False, lineterminator="\n", float_format="%.6g")
        (OUT / name).write_text(text, encoding="utf-8")
        files[name] = dict(rows=len(frame), bytes=len(text.encode()), sha256=hashlib.sha256(text.encode()).hexdigest())
    manifest = dict(
        dataset="research", version="v1", generator="content/datasets/generators/build_research.py",
        source="../screening/screening.db",
        description="The screening universe exported the way a careless vendor sells it. The clean data is the screening database.",
        traps={
            "survivorship": dict(
                companies_in_database=int(len(companies)), companies_in_vendor_prices=int(vendor_prices["ticker"].nunique()),
                delisted_and_missing=int(len(companies) - len(survivors)),
                mean_monthly_return_all_companies=round(all_mean, 6), mean_monthly_return_survivors_only=round(survivor_mean, 6),
                mean_monthly_return_delisted_only=round(dead_mean, 6),
                note="Simple monthly returns averaged over every company-month, each company's own month-end to month-end. Dropping the delisted companies changes the average: any backtest on the vendor file inherits that.",
            ),
            "look_ahead": dict(
                stamped_with="period_end", missing_column="published_on",
                publication_lag_days=dict(minimum=int(lag_days.min()), median=float(lag_days.median()), maximum=int(lag_days.max())),
                quarters_restated=int((restated > 1).sum()), quarters_whose_net_income_changed=int(changed.sum()),
                note="Every figure is the final restated version, dated at the end of its quarter: a join on period_end uses it weeks before publication, and restated before the restatement.",
            ),
        },
        frequency="prices are month-end closes in each company's listing currency (each company's month end; dates differ by a few days between companies); fundamentals are quarterly, millions of the reporting currency",
        last_date=last_date,
        files=files,
    )
    # Other generators (build_founders.py) add their own files and sections to this manifest: keep them.
    path = OUT / "manifest.json"
    if path.exists():
        earlier = json.loads(path.read_text(encoding="utf-8"))
        manifest["files"] = {**earlier.get("files", {}), **files}  # earlier order kept, this generator's entries updated
        for key, value in earlier.items():
            manifest.setdefault(key, value)
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(manifest["traps"], indent=1))


if __name__ == "__main__":
    main()

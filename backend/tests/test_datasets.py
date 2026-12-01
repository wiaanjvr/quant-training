"""The shared datasets are frozen: lessons hard-code values computed from them.

If a dataset must change, regenerate it with its generator, update the manifest, and expect to
re-verify every lesson whose checks read it.
"""

from __future__ import annotations

import hashlib
import json

import pytest

from app import config

V1 = config.CONTENT_DIR / "datasets" / "v1"
MANIFEST = json.loads((V1 / "market" / "manifest.json").read_text())
FILES = sorted(MANIFEST["files"])


@pytest.mark.parametrize("name", FILES)
def test_market_file_matches_its_manifest(name):
    entry = MANIFEST["files"][name]
    digest = hashlib.sha256((V1 / "market" / name).read_bytes()).hexdigest()
    assert digest == entry["sha256"], f"{name} has changed since the manifest was written"


def test_firm_database_matches_its_manifest():
    digest = hashlib.sha256((V1 / "firm.db").read_bytes()).hexdigest()
    assert digest == MANIFEST["database"]["sha256"]


FINANCE = json.loads((V1 / "finance" / "manifest.json").read_text())


@pytest.mark.parametrize("name", sorted(FINANCE["files"]))
def test_finance_file_matches_its_manifest(name):
    digest = hashlib.sha256((V1 / "finance" / name).read_bytes()).hexdigest()
    assert digest == FINANCE["files"][name]["sha256"], f"{name} has changed since the manifest was written"


def test_statements_hold_together_as_read_from_disk():
    """An independent check of what lessons rely on, on the files as a player reads them."""
    import csv

    def table(path):
        with open(path, newline="", encoding="utf-8") as handle:
            return {(r["ticker"], int(r["fiscal_year"])): {k: (float(v) if k not in ("ticker", "currency") else v) for k, v in r.items()} for r in csv.DictReader(handle)}

    income = table(V1 / "finance" / "income_statement.csv")
    balance = table(V1 / "finance" / "balance_sheet.csv")
    cash = table(V1 / "finance" / "cash_flow.csv")
    fundamentals = table(V1 / "market" / "fundamentals.csv")
    close = lambda a, b: abs(a - b) < 0.005
    assert len(income) == len(cash) == len(fundamentals) == 300 and len(balance) == 360
    for key, i in income.items():
        b, c, f = balance[key], cash[key], fundamentals[key]
        assert close(b["total_assets_m"], b["total_liabilities_m"] + b["total_equity_m"])
        assert close(i["net_income_m"], i["revenue_m"] - i["cost_of_sales_m"] - i["operating_expenses_m"] + i["other_operating_income_m"]
                     - i["depreciation_amortisation_m"] - i["impairment_m"] - i["interest_expense_m"] - i["tax_expense_m"])
        assert close(c["free_cash_flow_m"], c["cash_from_operations_m"] + c["capital_expenditure_m"] + c["capitalised_development_m"])
        assert close(c["cash_end_m"], b["cash_m"]) and close(c["cash_start_m"], balance[(key[0], key[1] - 1)]["cash_m"])
        for column in ("revenue_m", "ebitda_m", "net_income_m", "free_cash_flow_m"):
            assert close(i.get(column, c.get(column)), f[column]), (key, column)
        assert close(b["total_assets_m"], f["total_assets_m"]) and close(b["total_equity_m"], f["total_equity_m"])
        assert close(b["short_term_debt_m"] + b["long_term_debt_m"], f["total_debt_m"])
    dso = balance[("BWS", 2025)]["receivables_m"] / income[("BWS", 2025)]["revenue_m"] * 365
    assert 82 < dso < 84  # the Brightwater story


SCREENING = json.loads((V1 / "screening" / "manifest.json").read_text())


@pytest.mark.parametrize("name", sorted(SCREENING["files"]))
def test_screening_file_matches_its_manifest(name):
    digest = hashlib.sha256((V1 / "screening" / name).read_bytes()).hexdigest()
    assert digest == SCREENING["files"][name]["sha256"], f"{name} has changed since the manifest was written"


def test_screening_rates_agree_with_the_market_file():
    """CAP01 converts currencies with screening.db; lessons on the market data use fx_rates.csv. They must agree."""
    import csv
    import sqlite3

    with open(V1 / "market" / "fx_rates.csv", newline="", encoding="utf-8") as handle:
        market = {(r["date"], r["currency"]): float(r["usd_per_unit"]) for r in csv.DictReader(handle)}
    conn = sqlite3.connect(f"file:{V1 / 'screening' / 'screening.db'}?mode=ro", uri=True)
    try:
        ours = {(d, c): v for d, c, v in conn.execute("SELECT date, currency, usd_per_unit FROM fx_rates")}
        counts = dict(conn.execute("SELECT 'companies', COUNT(*) FROM companies UNION ALL SELECT 'filings', COUNT(*) FROM filings"))
        late = conn.execute("SELECT COUNT(*) FROM filings WHERE published_on > '2026-10-30' OR published_on <= period_end").fetchone()[0]
    finally:
        conn.close()
    assert all(ours[key] == value for key, value in market.items())
    assert counts["companies"] == 2000 and counts["filings"] == SCREENING["tables"]["filings"]["rows"]
    assert late == 0

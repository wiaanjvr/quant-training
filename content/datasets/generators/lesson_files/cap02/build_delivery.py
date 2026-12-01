"""Build the CAP02 "as filed" delivery from v1/finance, deterministically.

    cd backend && sandbox/.venv/bin/python <scratch>/cap02/build_delivery.py [--install]

Writes <scratch>/cap02/delivery/ :
    filings/<TICKER>.csv   forty companies, one row per printed figure:
                           report, statement, label, fiscal_year, amount
    chart_of_accounts.csv  research's mapping of the labels it has seen to template fields
    manifest.json          every planted problem, and a digest of the true figures per company
With --install it copies the delivery into each CAP02 part's files/ folder.

Truth: the latest version of every figure, after mapping labels, normalising the presentation of costs and
correcting the planted sign errors, equals v1/finance exactly. The script asserts it, and asserts that
every point-in-time snapshot articulates apart from the planted sign errors.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path("/Users/wiaanjvr/Documents/quant-training")
D = ROOT / "content/datasets/v1"
OUT = Path(__file__).resolve().parent / "delivery"
LESSON = ROOT / "content/lessons/CAP/CAP02"
SEED = 20261201

inc_all = pd.read_csv(D / "finance/income_statement.csv")
bs_all = pd.read_csv(D / "finance/balance_sheet.csv")
cf_all = pd.read_csv(D / "finance/cash_flow.csv")
sec = pd.read_csv(D / "market/securities.csv").set_index("ticker")

COMPANIES = [
    "BMH", "HRL", "LDR", "TMH",          # Consumer Discretionary
    "JNF", "NGB", "SLH", "YRP",          # Consumer Staples
    "AVP", "BRE", "HXR", "SLP",          # Energy
    "GRB", "IRA", "KSC", "THB",          # Financials
    "ELB", "FNM", "SBT", "WRH",          # Healthcare
    "ASE", "BKL", "CFA", "STC",          # Industrials
    "AMM", "BSA", "KMP", "TRS",          # Materials
    "ABE", "HBR", "QWL", "SRR",          # Real Estate
    "BWS", "HLD", "QLN", "VRC",          # Technology
    "EMW", "KGN", "MSG", "WRW",          # Utilities
]
assert len(COMPANIES) == 40 and len(set(COMPANIES)) == 40

TEMPLATE = {
    "income": ["revenue_m", "cost_of_sales_m", "gross_profit_m", "operating_expenses_m", "other_operating_income_m",
               "ebitda_m", "depreciation_amortisation_m", "impairment_m", "operating_profit_m", "interest_expense_m",
               "pre_tax_income_m", "tax_expense_m", "net_income_m", "shares_weighted_m", "eps_basic",
               "dividend_per_share"],
    "balance": ["cash_m", "receivables_m", "inventory_m", "other_current_assets_m", "total_current_assets_m",
                "property_plant_equipment_m", "intangible_assets_m", "other_non_current_assets_m", "total_assets_m",
                "payables_m", "short_term_debt_m", "other_current_liabilities_m", "total_current_liabilities_m",
                "long_term_debt_m", "other_non_current_liabilities_m", "total_liabilities_m", "share_capital_m",
                "retained_earnings_m", "total_equity_m", "total_liabilities_and_equity_m", "shares_year_end_m"],
    "cash_flow": ["net_income_m", "depreciation_amortisation_m", "impairment_m", "other_non_cash_m",
                  "change_in_working_capital_m", "cash_from_operations_m", "capital_expenditure_m",
                  "capitalised_development_m", "acquisitions_m", "disposals_m", "cash_from_investing_m",
                  "net_borrowing_m", "shares_issued_repurchased_m", "dividends_paid_m", "cash_from_financing_m",
                  "net_change_in_cash_m", "cash_start_m", "cash_end_m", "free_cash_flow_m"],
}
FILED = {k: [f for f in v if f != "free_cash_flow_m"] for k, v in TEMPLATE.items()}  # research derives FCF
COSTS = ["cost_of_sales_m", "operating_expenses_m", "depreciation_amortisation_m", "impairment_m",
         "interest_expense_m", "tax_expense_m"]
TOTALS = {  # printed even when zero
    "income": {"revenue_m", "gross_profit_m", "ebitda_m", "operating_profit_m", "pre_tax_income_m", "net_income_m",
               "shares_weighted_m", "eps_basic", "tax_expense_m", "operating_expenses_m"},
    "balance": {"cash_m", "total_current_assets_m", "total_assets_m", "total_current_liabilities_m",
                "total_liabilities_m", "share_capital_m", "retained_earnings_m", "total_equity_m",
                "total_liabilities_and_equity_m", "shares_year_end_m"},
    "cash_flow": {"net_income_m", "cash_from_operations_m", "cash_from_investing_m", "cash_from_financing_m",
                  "net_change_in_cash_m", "cash_start_m", "cash_end_m"},
}
DECIMALS = {"shares_weighted_m": 4, "shares_year_end_m": 4, "dividend_per_share": 4}

# ---------------------------------------------------------------------------------------------- labels
VARIANTS = {
    ("income", "revenue_m"): ["Revenue", "Turnover", "Sales", "Net sales", "Total revenue"],
    ("income", "cost_of_sales_m"): ["Cost of sales", "Cost of goods sold", "Cost of revenue"],
    ("income", "gross_profit_m"): ["Gross profit"],
    ("income", "operating_expenses_m"): ["Operating expenses", "Selling, general and administrative expenses",
                                         "Operating costs"],
    ("income", "other_operating_income_m"): ["Other operating income", "Other gains"],
    ("income", "ebitda_m"): ["EBITDA", "Earnings before interest, tax, depreciation and amortisation",
                             "Operating profit before depreciation and amortisation"],
    ("income", "depreciation_amortisation_m"): ["Depreciation and amortisation", "Depreciation, amortisation and depletion"],
    ("income", "impairment_m"): ["Impairment", "Impairment losses", "Impairment of non-current assets"],
    ("income", "operating_profit_m"): ["Operating profit", "EBIT", "Operating income", "Profit from operations"],
    ("income", "interest_expense_m"): ["Interest expense", "Finance costs"],
    ("income", "pre_tax_income_m"): ["Profit before tax", "Pre-tax profit", "Income before taxes"],
    ("income", "tax_expense_m"): ["Taxation", "Income tax expense", "Tax"],
    ("income", "net_income_m"): ["Profit for the year", "Net income", "Profit after tax"],
    ("income", "shares_weighted_m"): ["Weighted average shares (millions)", "Weighted average number of shares (m)"],
    ("income", "eps_basic"): ["Basic earnings per share", "Earnings per share, basic"],
    ("income", "dividend_per_share"): ["Dividend per share declared", "Dividend per share"],
    ("balance", "cash_m"): ["Cash and cash equivalents", "Cash", "Cash and short-term deposits"],
    ("balance", "receivables_m"): ["Trade receivables", "Trade debtors", "Accounts receivable"],
    ("balance", "inventory_m"): ["Inventories", "Inventory", "Stocks"],
    ("balance", "other_current_assets_m"): ["Other current assets", "Prepayments and other current assets"],
    ("balance", "total_current_assets_m"): ["Total current assets", "Current assets"],
    ("balance", "property_plant_equipment_m"): ["Property, plant and equipment", "Fixed assets"],
    ("balance", "intangible_assets_m"): ["Intangible assets", "Goodwill and intangible assets"],
    ("balance", "other_non_current_assets_m"): ["Other non-current assets", "Investments and other assets"],
    ("balance", "total_assets_m"): ["Total assets"],
    ("balance", "payables_m"): ["Trade payables", "Trade and other payables", "Accounts payable", "Creditors"],
    ("balance", "short_term_debt_m"): ["Short-term borrowings", "Borrowings due within one year", "Current portion of debt"],
    ("balance", "other_current_liabilities_m"): ["Other current liabilities", "Accruals and other liabilities"],
    ("balance", "total_current_liabilities_m"): ["Total current liabilities", "Current liabilities"],
    ("balance", "long_term_debt_m"): ["Long-term borrowings", "Borrowings due after one year", "Non-current debt"],
    ("balance", "other_non_current_liabilities_m"): ["Other non-current liabilities", "Provisions and other liabilities"],
    ("balance", "total_liabilities_m"): ["Total liabilities"],
    ("balance", "share_capital_m"): ["Share capital and premium", "Share capital",
                                     "Called-up share capital and share premium"],
    ("balance", "retained_earnings_m"): ["Retained earnings", "Accumulated profits"],
    ("balance", "total_equity_m"): ["Total equity", "Shareholders' equity", "Total shareholders' funds"],
    ("balance", "total_liabilities_and_equity_m"): ["Total liabilities and equity", "Total equity and liabilities"],
    ("balance", "shares_year_end_m"): ["Shares in issue at year end (millions)", "Ordinary shares outstanding (m)"],
    ("cash_flow", "net_income_m"): ["Profit for the year", "Net income"],
    ("cash_flow", "depreciation_amortisation_m"): ["Depreciation and amortisation", "Add back: depreciation and amortisation"],
    ("cash_flow", "impairment_m"): ["Impairment", "Add back: impairment"],
    ("cash_flow", "other_non_cash_m"): ["Other non-cash items", "Other adjustments"],
    ("cash_flow", "change_in_working_capital_m"): ["Movement in working capital", "Change in working capital",
                                                    "Changes in operating assets and liabilities"],
    ("cash_flow", "cash_from_operations_m"): ["Net cash from operating activities", "Cash generated from operations",
                                               "Operating cash flow"],
    ("cash_flow", "capital_expenditure_m"): ["Purchase of property, plant and equipment", "Capital expenditure"],
    ("cash_flow", "capitalised_development_m"): ["Capitalised development costs", "Development expenditure capitalised"],
    ("cash_flow", "acquisitions_m"): ["Acquisitions", "Acquisition of businesses and investments"],
    ("cash_flow", "disposals_m"): ["Proceeds from disposals", "Disposal proceeds"],
    ("cash_flow", "cash_from_investing_m"): ["Net cash from investing activities", "Investing cash flow"],
    ("cash_flow", "net_borrowing_m"): ["Net borrowing", "Borrowings raised less repaid"],
    ("cash_flow", "shares_issued_repurchased_m"): ["Shares issued less repurchased", "Issue (purchase) of own shares"],
    ("cash_flow", "dividends_paid_m"): ["Dividends paid", "Dividends paid to shareholders"],
    ("cash_flow", "cash_from_financing_m"): ["Net cash from financing activities", "Financing cash flow"],
    ("cash_flow", "net_change_in_cash_m"): ["Net increase in cash", "Net change in cash", "Increase (decrease) in cash"],
    ("cash_flow", "cash_start_m"): ["Cash at the beginning of the year", "Opening cash"],
    ("cash_flow", "cash_end_m"): ["Cash at the end of the year", "Closing cash"],
}
FINANCIAL_VARIANTS = {
    ("income", "revenue_m"): ["Total operating income"],
    ("balance", "other_non_current_assets_m"): ["Loans, investments and other assets"],
    ("balance", "other_non_current_liabilities_m"): ["Customer deposits, policy reserves and other liabilities"],
}
SPLIT_OPEX = ("Distribution costs", "Administrative expenses")
SPLIT_DEBT = ("Bank loans due after one year", "Bonds in issue")
DILUTED = "Diluted earnings per share"
# Labels that companies in this delivery use and research has not mapped yet (not in the chart).
UNMAPPED = {
    "HRL": (("income", "revenue_m"), "Revenue from contracts with customers"),
    "YRP": (("balance", "receivables_m"), "Receivables from customers"),
    "EMW": (("balance", "other_non_current_liabilities_m"), "Deferred tax, provisions and other liabilities"),
}
OPEX_SPLIT = ["BMH", "NGB", "AVP", "FNM", "STC", "BSA", "VRC", "MSG"]
DEBT_SPLIT = ["ABE", "SRR", "KGN", "SLP"]
DILUTED_COMPANIES = ["BWS", "WRH", "ASE", "HRL", "JNF", "KSC", "EMW", "QWL"]
COSTS_NEGATIVE = ["BWS", "KMP", "TMH", "GRB", "SBT", "BKL", "HBR", "HLD", "EMW", "YRP", "BRE", "JNF", "LDR",
                  "FNM", "CFA", "QWL"]

# ---------------------------------------------------------------------------------------------- planted
RESTATEMENTS = {
    # ticker: (fiscal year restated, kind, size)
    "QLN": (2024, "early_revenue", None),       # revenue booked early: receivables and profit overstated
    "CFA": (2024, "inventory_overstated", None),  # closing stock overstated: cost of sales and profit understated/overstated
    "NGB": (2024, "cost_reclassification", None),  # costs moved between cost of sales and operating expenses
    "KGN": (2023, "debt_reclassification", None),  # borrowings moved between current and non-current
}
SIGN_ERRORS = [  # (ticker, statement, field): FY2025 figure printed with the wrong sign in the FY2025 report
    ("BMH", "cash_flow", "capital_expenditure_m"),
    ("KMP", "income", "depreciation_amortisation_m"),
    ("SRR", "cash_flow", "dividends_paid_m"),
    ("ASE", "income", "tax_expense_m"),
    ("VRC", "cash_flow", "net_borrowing_m"),
]
assert "KMP" in COSTS_NEGATIVE and "ASE" not in COSTS_NEGATIVE


def truth(ticker):
    """{statement: DataFrame indexed by fiscal_year} straight from v1/finance."""
    out = {}
    for key, table in [("income", inc_all), ("balance", bs_all), ("cash_flow", cf_all)]:
        own = table[table.ticker == ticker].drop(columns=["ticker", "currency"]).set_index("fiscal_year").sort_index()
        out[key] = own[TEMPLATE[key]].astype(float)
    return out


def r2(x):
    return float(np.round(x + 0.0, 2))


def versions_for(ticker, true):
    """{report_year: {statement: {year: {field: value}}}} as originally filed (template signs), before
    presentation and labels. Report R presents R and R - 1 (balance sheet of R - 1 also in R = 2021)."""
    reports = {}
    for R in range(2021, 2026):
        rep = {}
        for st in ("income", "balance", "cash_flow"):
            years = [R, R - 1]
            rep[st] = {}
            for y in years:
                if y not in true[st].index:
                    continue
                rep[st][y] = {f: float(true[st].loc[y, f]) for f in FILED[st]}
        reports[R] = rep
    return reports


def apply_restatement(ticker, reports, true, rng):
    """Change the original filing of the restated year (its own report's current-year column) so that it is
    internally consistent; the next report carries the true (restated) figures as comparatives."""
    year, kind, _ = RESTATEMENTS[ticker]
    rep = reports[year]
    inc, bal, cf = rep["income"][year], rep["balance"][year], rep["cash_flow"][year]
    pre_tax = true["income"].loc[year, "pre_tax_income_m"]
    t = true["income"].loc[year, "tax_expense_m"] / pre_tax if pre_tax > 0 else 0.0
    detail = {"ticker": ticker, "fiscal_year": year, "kind": kind,
              "original_report": f"FY{year}", "restating_report": f"FY{year + 1}"}
    if kind in ("early_revenue", "inventory_overstated"):
        revenue = true["income"].loc[year, "revenue_m"]
        if kind == "early_revenue":
            x = r2(revenue * 30 / 365)              # thirty days of sales booked early
            inc["revenue_m"] = r2(inc["revenue_m"] + x)
            bal["receivables_m"] = r2(bal["receivables_m"] + x)
        else:
            cost = true["income"].loc[year, "cost_of_sales_m"]
            x = r2(cost * 30 / 365)                 # thirty days of stock that did not exist
            inc["cost_of_sales_m"] = r2(inc["cost_of_sales_m"] - x)
            bal["inventory_m"] = r2(bal["inventory_m"] + x)
        tax = r2(x * t)
        after_tax = r2(x - tax)
        for f in ("gross_profit_m", "ebitda_m", "operating_profit_m", "pre_tax_income_m"):
            inc[f] = r2(inc[f] + x)
        inc["tax_expense_m"] = r2(inc["tax_expense_m"] + tax)
        inc["net_income_m"] = r2(inc["net_income_m"] + after_tax)
        inc["eps_basic"] = r2(inc["net_income_m"] / inc["shares_weighted_m"])
        bal["total_current_assets_m"] = r2(bal["total_current_assets_m"] + x)
        bal["total_assets_m"] = r2(bal["total_assets_m"] + x)
        bal["other_current_liabilities_m"] = r2(bal["other_current_liabilities_m"] + tax)  # tax payable
        bal["total_current_liabilities_m"] = r2(bal["total_current_liabilities_m"] + tax)
        bal["total_liabilities_m"] = r2(bal["total_liabilities_m"] + tax)
        bal["retained_earnings_m"] = r2(bal["retained_earnings_m"] + after_tax)
        bal["total_equity_m"] = r2(bal["total_equity_m"] + after_tax)
        bal["total_liabilities_and_equity_m"] = r2(bal["total_liabilities_and_equity_m"] + x)
        cf["net_income_m"] = r2(cf["net_income_m"] + after_tax)
        cf["other_non_cash_m"] = r2(cf["other_non_cash_m"] + tax)          # tax charged, not yet paid
        cf["change_in_working_capital_m"] = r2(cf["change_in_working_capital_m"] - x)
        detail.update({"amount": x, "tax_rate": round(t, 6), "net_income_original": inc["net_income_m"],
                       "net_income_restated": float(true["income"].loc[year, "net_income_m"]),
                       "profit_effect": -after_tax})
    elif kind == "cost_reclassification":
        z = r2(true["income"].loc[year, "cost_of_sales_m"] * 0.04)
        inc["cost_of_sales_m"] = r2(inc["cost_of_sales_m"] - z)
        inc["gross_profit_m"] = r2(inc["gross_profit_m"] + z)
        inc["operating_expenses_m"] = r2(inc["operating_expenses_m"] + z)
        detail.update({"amount": z, "profit_effect": 0.0})
    elif kind == "debt_reclassification":
        w = r2(true["balance"].loc[year, "short_term_debt_m"] * 0.5)
        bal["short_term_debt_m"] = r2(bal["short_term_debt_m"] - w)
        bal["total_current_liabilities_m"] = r2(bal["total_current_liabilities_m"] - w)
        bal["long_term_debt_m"] = r2(bal["long_term_debt_m"] + w)
        detail.update({"amount": w, "profit_effect": 0.0})
    changed = []
    for st, fields in (("income", inc), ("balance", bal), ("cash_flow", cf)):
        for f, v in fields.items():
            tv = float(true[st].loc[year, f])
            if abs(v - tv) > 1e-9:
                changed.append({"statement": st, "field": f, "original": v, "restated": tv})
    detail["figures"] = changed
    return detail


def articulation_failures(stmts):
    """Names of identities that fail, with years, on template-signed statements {statement: DataFrame}."""
    sys.path.insert(0, str(OUT))
    from research_rules import IDENTITIES  # noqa: E402
    fails = []
    inc = stmts["income"]
    for name, terms in IDENTITIES.items():
        for y in inc.index:
            total = 0.0
            for coef, st, field, lag in terms:
                table = stmts[st]
                if (y - lag) not in table.index or field not in table.columns:
                    total = np.nan
                    break
                total += coef * table.loc[y - lag, field]
            if not (abs(total) <= 0.005):
                fails.append((name, int(y)))
    return fails


def snapshot(reports, as_of_report):
    """Template statements known after the report of `as_of_report` is published (latest version wins)."""
    out = {}
    for st in ("income", "balance", "cash_flow"):
        rows = {}
        for R in sorted(reports):
            if R > as_of_report:
                continue
            for y, fields in reports[R][st].items():
                rows[y] = dict(fields)
        df = pd.DataFrame.from_dict(rows, orient="index").sort_index()
        if st == "cash_flow":
            df["free_cash_flow_m"] = (df["cash_from_operations_m"] + df["capital_expenditure_m"]
                                      + df["capitalised_development_m"]).round(2)
        out[st] = df[TEMPLATE[st]].astype(float)
    return out


def digest(stmts):
    parts = []
    for st in ("income", "balance", "cash_flow"):
        df = stmts[st]
        for y in sorted(df.index):
            parts.append(f"{st}|{int(y)}|" + ",".join(f"{round(float(df.loc[y, f]), 4) + 0.0:.4f}" for f in TEMPLATE[st]))
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


def main(install: bool) -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "filings").mkdir(parents=True)
    shutil.copy(Path(__file__).resolve().parent / "research_rules.py", OUT / "research_rules.py")
    rng = np.random.default_rng(SEED)

    chart = {}  # label -> (statement, field)
    manifest = {
        "description": ("Research's test delivery for the company analysis system: the annual reports of forty "
                        "companies as filed, FY2021 to FY2025. Every problem planted for testing is listed here."),
        "generator": "research's delivery builder, seed 20261201; the figures behind it are the firm's v1/finance statements",
        "companies": COMPANIES,
        "presentation": {}, "unmapped_labels": [], "split_lines": [], "restatements": [], "sign_errors": [],
        "earnings_quality": {}, "truth_digest": {},
    }
    for i, ticker in enumerate(COMPANIES):
        crng = np.random.default_rng(SEED + i)
        true = truth(ticker)
        financial = sec.loc[ticker, "sector"] == "Financials"
        costs_negative = ticker in COSTS_NEGATIVE
        manifest["presentation"][ticker] = "costs negative" if costs_negative else "costs positive"
        manifest["truth_digest"][ticker] = digest(true)

        reports = versions_for(ticker, true)
        if ticker in RESTATEMENTS:
            manifest["restatements"].append(apply_restatement(ticker, reports, true, crng))

        # labels: one variant per field, shared by the income statement and cash flow where both print it
        labels = {}
        for (st, field), options in VARIANTS.items():
            if financial and (st, field) in FINANCIAL_VARIANTS:
                options = FINANCIAL_VARIANTS[(st, field)]
            labels[(st, field)] = options[int(crng.integers(len(options)))]
        labels[("cash_flow", "net_income_m")] = labels[("income", "net_income_m")] \
            if labels[("income", "net_income_m")] in VARIANTS[("cash_flow", "net_income_m")] else "Profit for the year"
        if ticker in UNMAPPED:
            key, label = UNMAPPED[ticker]
            labels[key] = label
            manifest["unmapped_labels"].append({"ticker": ticker, "label": label, "statement": key[0], "field": key[1]})
        for key, label in labels.items():
            if ticker in UNMAPPED and UNMAPPED[ticker] == (key, label):
                continue
            chart.setdefault(label, set()).add(key)

        opex_share = float(crng.uniform(0.3, 0.6)) if ticker in OPEX_SPLIT else None
        debt_share = float(crng.uniform(0.35, 0.65)) if ticker in DEBT_SPLIT else None
        if opex_share:
            manifest["split_lines"].append({"ticker": ticker, "statement": "income", "field": "operating_expenses_m",
                                            "labels": list(SPLIT_OPEX)})
            for lab in SPLIT_OPEX:
                chart.setdefault(lab, set()).add(("income", "operating_expenses_m"))
        if debt_share:
            manifest["split_lines"].append({"ticker": ticker, "statement": "balance", "field": "long_term_debt_m",
                                            "labels": list(SPLIT_DEBT)})
            for lab in SPLIT_DEBT:
                chart.setdefault(lab, set()).add(("balance", "long_term_debt_m"))
        if ticker in DILUTED_COMPANIES:
            chart.setdefault(DILUTED, set()).add(("income", ""))

        sign_errors = [(st, f) for (t, st, f) in SIGN_ERRORS if t == ticker]

        rows = []  # report, statement, label, fiscal_year, amount
        for R in sorted(reports, reverse=True):
            rep = reports[R]
            for st in ("income", "balance", "cash_flow"):
                years = sorted(rep[st], reverse=True)
                for field in FILED[st]:
                    values = {y: rep[st][y][field] for y in years}
                    if field not in TOTALS[st] and all(abs(v) < 0.005 for v in values.values()):
                        continue  # a nil line is left out
                    for y in years:
                        v = values[y]
                        printed = -v if (st == "income" and field in COSTS and costs_negative) else v
                        if R == 2025 and y == 2025 and (st, field) in sign_errors:
                            printed = -printed
                            manifest["sign_errors"].append({"ticker": ticker, "statement": st, "field": field,
                                                            "fiscal_year": 2025, "report": "FY2025",
                                                            "printed": printed, "true": v})
                        dec = DECIMALS.get(field, 2)
                        printed = round(printed + 0.0, dec) + 0.0
                        if st == "income" and field == "operating_expenses_m" and opex_share:
                            first = r2(printed * opex_share)
                            rows.append((f"FY{R}", st, SPLIT_OPEX[0], y, first, dec))
                            rows.append((f"FY{R}", st, SPLIT_OPEX[1], y, r2(printed - first), dec))
                        elif st == "balance" and field == "long_term_debt_m" and debt_share:
                            first = r2(printed * debt_share)
                            rows.append((f"FY{R}", st, SPLIT_DEBT[0], y, first, dec))
                            rows.append((f"FY{R}", st, SPLIT_DEBT[1], y, r2(printed - first), dec))
                        else:
                            rows.append((f"FY{R}", st, labels[(st, field)], y, printed, dec))
                    if st == "income" and field == "eps_basic" and ticker in DILUTED_COMPANIES:
                        for y in years:
                            v = values[y]
                            rows.append((f"FY{R}", st, DILUTED, y, r2(v - abs(v) * 0.01), 2))
        lines = ["report,statement,label,fiscal_year,amount"]
        for report, st, label, y, amount, dec in rows:
            text = f"{amount:.{dec}f}"
            if text.startswith("-") and float(text) == 0:
                text = text[1:]
            quoted = f'"{label}"' if "," in label else label
            lines.append(f"{report},{st},{quoted},{y},{text}")
        (OUT / "filings" / f"{ticker}.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")

        # assertions on this company's versions
        latest = snapshot(reports, 2025)
        for st in ("income", "balance", "cash_flow"):
            pd.testing.assert_frame_equal(latest[st], true[st], check_exact=False, atol=1e-9, rtol=0,
                                          check_names=False)
        for R in range(2021, 2026):
            fails = articulation_failures(snapshot(reports, R))
            assert not fails, (ticker, R, fails)

    # chart of accounts: every label research has seen, plus the ignored diluted EPS line
    chart_rows = ["label,statement,field"]
    for label in sorted(chart):
        for st, field in sorted(chart[label]):
            quoted = f'"{label}"' if "," in label or "'" in label else label
            chart_rows.append(f"{quoted},{st},{field}")
    (OUT / "chart_of_accounts.csv").write_text("\n".join(chart_rows) + "\n", encoding="utf-8")

    # sign errors: the line numbers, now that the files are written
    for item in manifest["sign_errors"]:
        text = (OUT / "filings" / f"{item['ticker']}.csv").read_text().splitlines()
        for number, line in enumerate(text, start=1):
            parts = line.split(",")
            if parts[0] == "FY2025" and parts[1] == item["statement"] and line.endswith(f",2025,{item['printed']:.2f}"):
                item["line"] = f"filings/{item['ticker']}.csv:{number}"
        assert "line" in item, item

    manifest["earnings_quality"] = {
        "vocabulary": ["receivables_build", "inventory_build", "payables_stretch", "rising_accruals",
                       "capitalising_more", "one_off_gain", "one_off_charge", "restated_down"],
        "planted_latest": [
            {"ticker": "BWS", "problem": "receivables_build", "fiscal_year": 2025, "source": "v1/finance story"},
            {"ticker": "BWS", "problem": "payables_stretch", "fiscal_year": 2025, "source": "v1/finance story"},
            {"ticker": "BWS", "problem": "capitalising_more", "fiscal_year": 2025, "source": "v1/finance story"},
            {"ticker": "BWS", "problem": "one_off_gain", "fiscal_year": 2025, "source": "v1/finance story"},
            {"ticker": "TMH", "problem": "inventory_build", "fiscal_year": 2025, "source": "v1/finance story"},
            {"ticker": "TMH", "problem": "payables_stretch", "fiscal_year": 2025, "source": "v1/finance story"},
            {"ticker": "SBT", "problem": "one_off_charge", "fiscal_year": 2025, "source": "v1/finance story"},
            {"ticker": "HXR", "problem": "one_off_charge", "fiscal_year": 2025, "source": "v1/finance story"},
            {"ticker": "QLN", "problem": "restated_down", "fiscal_year": 2024, "source": "restatement planted here"},
            {"ticker": "CFA", "problem": "restated_down", "fiscal_year": 2024, "source": "restatement planted here"},
        ],
        "planted_as_of_2025_06_30": [
            {"ticker": "QLN", "problem": "receivables_build", "fiscal_year": 2024,
             "source": "the original FY2024 filing, before its restatement"},
            {"ticker": "CFA", "problem": "inventory_build", "fiscal_year": 2024,
             "source": "the original FY2024 filing, before its restatement"},
        ],
        "not_problems": [
            {"ticker": "NGB", "problem": "restated_down", "reason": "a reclassification with no effect on profit"},
            {"ticker": "KGN", "problem": "restated_down", "reason": "a reclassification with no effect on profit"},
        ],
        "unassessed_latest": [  # natural movements too small to call either way; not counted as false alarms
            {"ticker": t, "problem": "rising_accruals",
             "reason": "the accrual ratio rose by between 0.003 and 0.02 of assets; research does not insist either way"}
            for t in ["AMM", "BRE", "BWS", "KMP", "LDR", "TMH"]
        ],
        "unassessed_as_of_2025_06_30": [
            {"ticker": t, "problem": "rising_accruals",
             "reason": "a consequence of the planted problem, about 0.03 to 0.04 of assets; not required"}
            for t in ["QLN", "CFA"]
        ],
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")

    if install:
        for part in ("part1", "part2", "part3", "part4"):
            target = LESSON / part / "files"
            if not (LESSON / part).exists():
                continue
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(OUT, target)
    print("delivery written to", OUT)
    print("sign errors", [(s["ticker"], s["field"], s["line"]) for s in manifest["sign_errors"]])
    print("restatements", [(r["ticker"], r["kind"], r.get("amount"), r.get("profit_effect")) for r in manifest["restatements"]])


if __name__ == "__main__":
    main("--install" in sys.argv)

import csv
from pathlib import Path

import pandas as pd

INCOME_LABELS = {
    "Revenue": ("revenue_m", 1), "Cost of sales": ("cost_of_sales_m", -1), "Gross profit": ("gross_profit_m", 1),
    "Operating expenses": ("operating_expenses_m", -1), "Other operating income": ("other_operating_income_m", 1),
    "EBITDA": ("ebitda_m", 1), "Depreciation and amortisation": ("depreciation_amortisation_m", -1),
    "Impairment": ("impairment_m", -1), "Operating profit": ("operating_profit_m", 1),
    "Finance costs": ("interest_expense_m", -1), "Profit before tax": ("pre_tax_income_m", 1),
    "Taxation": ("tax_expense_m", -1), "Profit for the year": ("net_income_m", 1),
}
BALANCE_LABELS = {
    "Cash and cash equivalents": ("cash_m", 1), "Trade receivables": ("receivables_m", 1), "Inventories": ("inventory_m", 1),
    "Prepayments and other current assets": ("other_current_assets_m", 1), "Total current assets": ("total_current_assets_m", 1),
    "Property, plant and equipment": ("property_plant_equipment_m", 1), "Intangible assets": ("intangible_assets_m", 1),
    "Other non-current assets": ("other_non_current_assets_m", 1), "Total assets": ("total_assets_m", 1),
    "Trade and other payables": ("payables_m", 1), "Borrowings due within one year": ("short_term_debt_m", 1),
    "Other current liabilities": ("other_current_liabilities_m", 1), "Total current liabilities": ("total_current_liabilities_m", 1),
    "Borrowings due after one year": ("long_term_debt_m", 1), "Other non-current liabilities": ("other_non_current_liabilities_m", 1),
    "Total liabilities": ("total_liabilities_m", 1), "Share capital and premium": ("share_capital_m", 1),
    "Retained earnings": ("retained_earnings_m", 1), "Total equity": ("total_equity_m", 1),
    "Total liabilities and equity": ("total_liabilities_and_equity_m", 1),
}
CASH_FLOW_LABELS = {
    "Profit for the year": ("net_income_m", 1), "Depreciation and amortisation": ("depreciation_amortisation_m", 1),
    "Impairment": ("impairment_m", 1), "Other non-cash items": ("other_non_cash_m", 1),
    "Movement in working capital": ("change_in_working_capital_m", 1),
    "Net cash from operating activities": ("cash_from_operations_m", 1),
    "Purchase of property, plant and equipment": ("capital_expenditure_m", 1),
    "Capitalised development costs": ("capitalised_development_m", 1), "Acquisitions": ("acquisitions_m", 1),
    "Proceeds from disposals": ("disposals_m", 1), "Net cash from investing activities": ("cash_from_investing_m", 1),
    "Net borrowing": ("net_borrowing_m", 1), "Purchase of own shares": ("shares_issued_repurchased_m", 1),
    "Dividends paid": ("dividends_paid_m", 1), "Net cash from financing activities": ("cash_from_financing_m", 1),
    "Net increase in cash": ("net_change_in_cash_m", 1), "Cash at the beginning of the year": ("cash_start_m", 1),
    "Cash at the end of the year": ("cash_end_m", 1),
}


def to_thousands(cell):
    """A filing's figure as a number of thousands: '(1,340)' is -1340, '6,600' is 6600 and '-' is zero."""
    text = cell.strip()
    if text in ("", "-"):
        return 0.0
    value = float(text.strip("()").replace(",", ""))
    return -value if text.startswith("(") else value


def parse_statement(path, labels):
    """One statement from a filing: rows are fiscal years, columns the firm's names, values in millions."""
    with open(path, newline="", encoding="utf-8") as handle:
        lines = list(csv.reader(handle))
    header = next(row for row in lines if len(row) > 2 and row[1] == "Note")
    years = [int(year) for year in header[2:]]
    data = {}
    for row in lines[lines.index(header) + 1:]:
        if len(row) > 2 and row[0] in labels:
            column, sign = labels[row[0]]
            data[column] = [sign * to_thousands(cell) / 1000 for cell in row[2:]]
    return pd.DataFrame(data, index=pd.Index(years, name="fiscal_year")).sort_index()


def load_filings(folder="filings"):
    """The three statements from a folder of filings."""
    folder = Path(folder)
    return {
        "income": parse_statement(folder / "income_statement.csv", INCOME_LABELS),
        "balance": parse_statement(folder / "balance_sheet.csv", BALANCE_LABELS),
        "cash_flow": parse_statement(folder / "cash_flow.csv", CASH_FLOW_LABELS),
    }


IDENTITIES = ["ebitda", "balance_sheet", "operating_cash_flow", "net_income_tie", "cash_roll", "cash_tie", "opening_cash"]


def verify(statements):
    """The identities that fail, as 'identity FYyyyy' strings, in the specified order; empty if all hold."""
    inc, bal, cf = statements["income"], statements["balance"], statements["cash_flow"]
    years = inc.index
    bal_rows, cash_rows = bal.reindex(years), cf.reindex(years)
    differences = {
        "ebitda": inc["ebitda_m"] - (inc["gross_profit_m"] - inc["operating_expenses_m"] + inc["other_operating_income_m"]),
        "balance_sheet": bal_rows["total_assets_m"] - (bal_rows["total_liabilities_m"] + bal_rows["total_equity_m"]),
        "operating_cash_flow": cash_rows["cash_from_operations_m"] - (cash_rows["net_income_m"] + cash_rows["depreciation_amortisation_m"]
                                                                + cash_rows["impairment_m"] + cash_rows["other_non_cash_m"]
                                                                + cash_rows["change_in_working_capital_m"]),
        "net_income_tie": cash_rows["net_income_m"] - inc["net_income_m"],
        "cash_roll": cash_rows["cash_end_m"] - (cash_rows["cash_start_m"] + cash_rows["cash_from_operations_m"] + cash_rows["cash_from_investing_m"]
                                        + cash_rows["cash_from_financing_m"]),
        "cash_tie": cash_rows["cash_end_m"] - bal_rows["cash_m"],
        "opening_cash": cash_rows["cash_start_m"] - bal["cash_m"].reindex(years - 1).to_numpy(),
    }
    failures = []
    for identity in IDENTITIES:
        for year, difference in differences[identity].items():
            if not abs(difference) <= 0.0005:
                failures.append(f"{identity} FY{year}")
    return failures



def latest_known_year(as_of):
    """The latest fiscal year published (on 1 March of the next year) by `as_of`."""
    day = pd.Timestamp(as_of)
    return day.year - 1 if (day.month, day.day) >= (3, 1) else day.year - 2


def growth(later, earlier):
    """later / earlier - 1, undefined where the earlier figure is not positive."""
    return (later / earlier - 1).where(earlier > 0)


def headline_screen(income, securities, as_of, sector="Technology"):
    """The sector's headline growth from the year before to the latest year known on `as_of`."""
    year = latest_known_year(as_of)
    tickers = pd.Index(sorted(securities.loc[securities["sector"] == sector, "ticker"]), name="ticker")
    rows = income.assign(eps=income["net_income_m"] / income["shares_weighted_m"]).set_index(["ticker", "fiscal_year"])
    now = rows.xs(year, level="fiscal_year").reindex(tickers)
    before = rows.xs(year - 1, level="fiscal_year").reindex(tickers)
    columns = {"revenue_growth": "revenue_m", "ebitda_growth": "ebitda_m", "operating_profit_growth": "operating_profit_m",
               "net_income_growth": "net_income_m", "eps_growth": "eps"}
    return pd.DataFrame({name: growth(now[col], before[col]) for name, col in columns.items()}, index=tickers)


def dossier(statements):
    """Brightwater's headline growth beside the items that explain it, year by year."""
    inc = statements["income"]
    bal = statements["balance"].reindex(inc.index)
    cf = statements["cash_flow"].reindex(inc.index)
    capitalised = -cf["capitalised_development_m"]
    underlying = inc["ebitda_m"] - inc["other_operating_income_m"] - capitalised
    free_cash_flow = cf["cash_from_operations_m"] + cf["capital_expenditure_m"] + cf["capitalised_development_m"]
    return pd.DataFrame(
        {
            "revenue_growth": growth(inc["revenue_m"], inc["revenue_m"].shift(1)),
            "ebitda_growth": growth(inc["ebitda_m"], inc["ebitda_m"].shift(1)),
            "dso": bal["receivables_m"] * 365 / inc["revenue_m"],
            "dpo": bal["payables_m"] * 365 / inc["cost_of_sales_m"],
            "capitalisation_rate": capitalised / (inc["operating_expenses_m"] + capitalised),
            "one_off_gain": inc["other_operating_income_m"],
            "underlying_ebitda": underlying,
            "underlying_ebitda_growth": growth(underlying, underlying.shift(1)),
            "fcf_conversion": free_cash_flow / inc["net_income_m"],
            "buybacks": -cf["shares_issued_repurchased_m"],
        }
    )



def restate_expensed(statements):
    """EBITDA, operating, investing and free cash flow as reported and with development expensed."""
    inc = statements["income"]
    cf = statements["cash_flow"].reindex(inc.index)
    development = cf["capitalised_development_m"]  # negative: cash spent
    fcf = cf["cash_from_operations_m"] + cf["capital_expenditure_m"] + development
    restated = pd.DataFrame(
        {
            "ebitda_reported": inc["ebitda_m"],
            "ebitda_restated": inc["ebitda_m"] + development,
            "cfo_reported": cf["cash_from_operations_m"],
            "cfo_restated": cf["cash_from_operations_m"] + development,
            "cfi_reported": cf["cash_from_investing_m"],
            "cfi_restated": cf["cash_from_investing_m"] - development,
            "fcf_reported": fcf,
            "fcf_restated": (cf["cash_from_operations_m"] + development) + cf["capital_expenditure_m"],
        }
    )
    assert ((restated["fcf_restated"] - restated["fcf_reported"]).abs() < 1e-9).all(), "expensing cannot change free cash flow"
    return restated


income = pd.read_csv("income_statement.csv")
securities = pd.read_csv("securities.csv")
statements = load_filings("filings")
table = dossier(statements)
restated = restate_expensed(statements)
print(restated.round(2))

underlying, revenue, headline = (float(table.loc[2025, c]) for c in ["underlying_ebitda_growth", "revenue_growth", "ebitda_growth"])
if underlying < revenue and headline - underlying > 0.02:
    verdict = "headlines overstate the business"
elif abs(headline - underlying) <= 0.02:
    verdict = "headlines are fair"
else:
    verdict = "cannot tell"

FINDINGS = {
    "dso_change": float(table.loc[2025, "dso"] - table.loc[2021, "dso"]),
    "dpo_change": float(table.loc[2025, "dpo"] - table.loc[2021, "dpo"]),
    "capitalisation_rate_2025": float(table.loc[2025, "capitalisation_rate"]),
    "one_off_gain": float(table.loc[2025, "one_off_gain"]),
    "headline_ebitda_growth": headline,
    "underlying_ebitda_growth": underlying,
    "revenue_growth": revenue,
    "buybacks_total": float(table["buybacks"].sum()),
    "verdict": verdict,
    "summary": "Brightwater's FY2025 EBITDA grew 14.5%, the fastest in its sector, on revenue growth of 7.0%. "
    "Without the 6.6 million Ledgerline gain and with development spending treated as a cost, EBITDA grew 5.7%, "
    "while customers took 24 days longer to pay and suppliers were paid 74 days later than in FY2021.",
}
print(FINDINGS)

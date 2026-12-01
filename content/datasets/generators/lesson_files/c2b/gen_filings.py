"""Write Brightwater Software's filings, as a filing presents them, from v1/finance (exact to the pound)."""
import csv
from pathlib import Path

ROOT = Path("/Users/wiaanjvr/Documents/quant-training/content")
FIN = ROOT / "datasets/v1/finance"

INCOME = [  # (label, column, sign as printed, note)
    ("Revenue", "revenue_m", 1, "3"), ("Cost of sales", "cost_of_sales_m", -1, ""), ("Gross profit", "gross_profit_m", 1, ""),
    ("Operating expenses", "operating_expenses_m", -1, "5"), ("Other operating income", "other_operating_income_m", 1, "4"),
    ("EBITDA", "ebitda_m", 1, ""), ("Depreciation and amortisation", "depreciation_amortisation_m", -1, "9"),
    ("Impairment", "impairment_m", -1, ""), ("Operating profit", "operating_profit_m", 1, ""),
    ("Finance costs", "interest_expense_m", -1, ""), ("Profit before tax", "pre_tax_income_m", 1, ""),
    ("Taxation", "tax_expense_m", -1, "6"), ("Profit for the year", "net_income_m", 1, ""),
]
BALANCE = [
    ("Current assets", None, 1, ""), ("Cash and cash equivalents", "cash_m", 1, ""), ("Trade receivables", "receivables_m", 1, "11"),
    ("Inventories", "inventory_m", 1, ""), ("Prepayments and other current assets", "other_current_assets_m", 1, ""),
    ("Total current assets", "total_current_assets_m", 1, ""), ("", None, 1, ""), ("Non-current assets", None, 1, ""),
    ("Property, plant and equipment", "property_plant_equipment_m", 1, ""), ("Intangible assets", "intangible_assets_m", 1, "9"),
    ("Other non-current assets", "other_non_current_assets_m", 1, ""), ("Total assets", "total_assets_m", 1, ""), ("", None, 1, ""),
    ("Current liabilities", None, 1, ""), ("Trade and other payables", "payables_m", 1, "12"),
    ("Borrowings due within one year", "short_term_debt_m", 1, ""), ("Other current liabilities", "other_current_liabilities_m", 1, ""),
    ("Total current liabilities", "total_current_liabilities_m", 1, ""), ("Non-current liabilities", None, 1, ""),
    ("Borrowings due after one year", "long_term_debt_m", 1, ""), ("Other non-current liabilities", "other_non_current_liabilities_m", 1, ""),
    ("Total liabilities", "total_liabilities_m", 1, ""), ("", None, 1, ""), ("Equity", None, 1, ""),
    ("Share capital and premium", "share_capital_m", 1, ""), ("Retained earnings", "retained_earnings_m", 1, ""),
    ("Total equity", "total_equity_m", 1, ""), ("Total liabilities and equity", "total_liabilities_and_equity_m", 1, ""),
]
CASH = [
    ("Operating activities", None, 1, ""), ("Profit for the year", "net_income_m", 1, ""),
    ("Depreciation and amortisation", "depreciation_amortisation_m", 1, ""), ("Impairment", "impairment_m", 1, ""),
    ("Other non-cash items", "other_non_cash_m", 1, "4"), ("Movement in working capital", "change_in_working_capital_m", 1, ""),
    ("Net cash from operating activities", "cash_from_operations_m", 1, ""), ("Investing activities", None, 1, ""),
    ("Purchase of property, plant and equipment", "capital_expenditure_m", 1, ""),
    ("Capitalised development costs", "capitalised_development_m", 1, "9"), ("Acquisitions", "acquisitions_m", 1, ""),
    ("Proceeds from disposals", "disposals_m", 1, "4"), ("Net cash from investing activities", "cash_from_investing_m", 1, ""),
    ("Financing activities", None, 1, ""), ("Net borrowing", "net_borrowing_m", 1, ""),
    ("Purchase of own shares", "shares_issued_repurchased_m", 1, "13"), ("Dividends paid", "dividends_paid_m", 1, ""),
    ("Net cash from financing activities", "cash_from_financing_m", 1, ""), ("Net increase in cash", "net_change_in_cash_m", 1, ""),
    ("Cash at the beginning of the year", "cash_start_m", 1, ""), ("Cash at the end of the year", "cash_end_m", 1, ""),
]


def thousands(value_m, sign):
    k = round(value_m * 1000) * sign
    if k == 0:
        return "-"
    text = f"{abs(k):,}"
    return f"({text})" if k < 0 else text


def write(path, title, layout, figures, years):
    with open(path, "w", newline="", encoding="utf-8") as handle:
        w = csv.writer(handle)
        w.writerow(["Brightwater Software plc"])
        w.writerow([title])
        w.writerow(["GBP thousands"])
        w.writerow([])
        w.writerow(["", "Note"] + [str(y) for y in years])
        for label, column, sign, note in layout:
            if column is None:
                w.writerow([label] if label else [])
            else:
                w.writerow([label, note] + [thousands(figures[y][column], sign) for y in years])


def rows(name):
    with open(FIN / name, encoding="utf-8") as handle:
        return {int(r["fiscal_year"]): {k: float(v) for k, v in r.items() if k.endswith("_m") or k in ("eps_basic", "dividend_per_share")}
                for r in csv.DictReader(handle) if r["ticker"] == "BWS"}


inc, bal, cf = rows("income_statement.csv"), rows("balance_sheet.csv"), rows("cash_flow.csv")
for part in ["part1", "part2", "part3"]:
    out = ROOT / "lessons/C2/C2.B1" / part / "files" / "filings"
    out.mkdir(parents=True, exist_ok=True)
    write(out / "income_statement.csv", "Consolidated income statement, years ended 31 December", INCOME, inc, [2025, 2024, 2023, 2022, 2021])
    write(out / "balance_sheet.csv", "Consolidated balance sheet at 31 December", BALANCE, bal, [2025, 2024, 2023, 2022, 2021, 2020])
    write(out / "cash_flow.csv", "Consolidated cash flow statement, years ended 31 December", CASH, cf, [2025, 2024, 2023, 2022, 2021])
    notes = f"""Brightwater Software plc
Notes to the financial statements (extract), year ended 31 December 2025

Note 3. Revenue
Revenue is recognised as software subscriptions are delivered. No single customer accounted for more than
10% of revenue in 2025 or 2024.

Note 4. Other operating income and disposals
On 30 September 2025 the group sold the Ledgerline payroll product line for cash consideration of
GBP 10,900 thousand. The carrying amount of the intangible assets sold was GBP 4,300 thousand, giving a
gain on disposal of GBP 6,600 thousand, presented as other operating income. The gain is a non-cash item in
the cash flow statement; the proceeds are presented in investing activities. There were no disposals in 2021
to 2024.

Note 5. Operating expenses
Operating expenses comprise selling, general and administrative costs and research costs. Development costs
that meet the criteria of IAS 38 are capitalised (note 9) and are not included in operating expenses.

Note 6. Taxation
The group's effective tax rate was 23.5% in 2025 (2024: 23.5%).

Note 7. Earnings per share
                                          2025       2024       2023       2022       2021
Basic earnings per share (pence)    {inc[2025]['eps_basic']*100:9.1f}  {inc[2024]['eps_basic']*100:9.1f}  {inc[2023]['eps_basic']*100:9.1f}  {inc[2022]['eps_basic']*100:9.1f}  {inc[2021]['eps_basic']*100:9.1f}
Weighted average shares (millions)  {inc[2025]['shares_weighted_m']:9.4f}  {inc[2024]['shares_weighted_m']:9.4f}  {inc[2023]['shares_weighted_m']:9.4f}  {inc[2022]['shares_weighted_m']:9.4f}  {inc[2021]['shares_weighted_m']:9.4f}
Shares in issue at 31 December (millions) {bal[2025]['shares_year_end_m']:9.4f}  {bal[2024]['shares_year_end_m']:9.4f}  {bal[2023]['shares_year_end_m']:9.4f}  {bal[2022]['shares_year_end_m']:9.4f}  {bal[2021]['shares_year_end_m']:9.4f}
Basic earnings per share is the profit for the year divided by the weighted average number of shares in
issue, the mean of the opening and closing shares, and is presented to the nearest penny.

Note 9. Intangible assets
Development costs capitalised in the year were GBP 12,000 thousand (2024: 9,800; 2023: 7,400; 2022: 5,600;
2021: 4,200). Amortisation of intangible assets is included in depreciation and amortisation. Other
movements in intangible assets include the Ledgerline disposal (note 4).

Note 11. Trade receivables
Trade receivables are stated after a loss allowance. The directors consider that the carrying amount of
trade receivables approximates to their fair value.

Note 12. Trade and other payables
The group negotiated longer payment terms with its suppliers in each year from 2022.

Note 13. Share capital
The company bought back and cancelled its own shares in each year from 2021 to 2025. No dividends were
declared for any of the years presented.
"""
    (out / "notes.txt").write_text(notes, encoding="utf-8")
print(open(ROOT / "lessons/C2/C2.B1/part1/files/filings/income_statement.csv").read())
print(open(ROOT / "lessons/C2/C2.B1/part1/files/filings/cash_flow.csv").read())
print(notes[1800:3200])

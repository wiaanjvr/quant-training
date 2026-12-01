from pathlib import Path

import pandas as pd

TOLERANCE = 0.005
IDENTITIES = [
    "gross_profit", "ebitda", "operating_profit", "net_income", "balance_sheet", "equity",
    "operating_cash_flow", "net_income_tie", "cash_roll", "cash_tie", "opening_cash",
]


def load_company(ticker, folder="."):
    """The company's profile and its three statements, each indexed by fiscal year."""
    folder = Path(folder)
    securities = pd.read_csv(folder / "securities.csv").set_index("ticker")
    if ticker not in securities.index:
        raise ValueError(f"unknown ticker {ticker!r}: it is not in securities.csv")
    row = securities.loc[ticker]
    company = {"profile": {"ticker": ticker, "name": row["name"], "sector": row["sector"], "currency": row["currency"]}}
    for key, name in [("income", "income_statement.csv"), ("balance", "balance_sheet.csv"), ("cash_flow", "cash_flow.csv")]:
        table = pd.read_csv(folder / name)
        own = table[table["ticker"] == ticker].drop(columns=["ticker", "currency"])
        company[key] = own.set_index("fiscal_year").sort_index()
    return company


def articulation(company):
    """One row per identity and fiscal year: the difference between its two sides, and whether it holds."""
    inc, bal, cf = company["income"], company["balance"], company["cash_flow"]
    years = inc.index
    bal_rows = bal.reindex(years)
    cash_rows = cf.reindex(years)
    opening_cash = bal["cash_m"].reindex(years - 1).to_numpy()
    differences = {
        "gross_profit": inc["gross_profit_m"] - (inc["revenue_m"] - inc["cost_of_sales_m"]),
        "ebitda": inc["ebitda_m"] - (inc["gross_profit_m"] - inc["operating_expenses_m"] + inc["other_operating_income_m"]),
        "operating_profit": inc["operating_profit_m"] - (inc["ebitda_m"] - inc["depreciation_amortisation_m"] - inc["impairment_m"]),
        "net_income": inc["net_income_m"] - (inc["operating_profit_m"] - inc["interest_expense_m"] - inc["tax_expense_m"]),
        "balance_sheet": bal_rows["total_assets_m"] - (bal_rows["total_liabilities_m"] + bal_rows["total_equity_m"]),
        "equity": bal_rows["total_equity_m"] - (bal_rows["share_capital_m"] + bal_rows["retained_earnings_m"]),
        "operating_cash_flow": cash_rows["cash_from_operations_m"] - (cash_rows["net_income_m"] + cash_rows["depreciation_amortisation_m"]
                                                                + cash_rows["impairment_m"] + cash_rows["other_non_cash_m"]
                                                                + cash_rows["change_in_working_capital_m"]),
        "net_income_tie": cash_rows["net_income_m"] - inc["net_income_m"],
        "cash_roll": cash_rows["cash_end_m"] - (cash_rows["cash_start_m"] + cash_rows["cash_from_operations_m"] + cash_rows["cash_from_investing_m"]
                                        + cash_rows["cash_from_financing_m"]),
        "cash_tie": cash_rows["cash_end_m"] - bal_rows["cash_m"],
        "opening_cash": cash_rows["cash_start_m"] - opening_cash,
    }
    rows = []
    for identity in IDENTITIES:
        for year, difference in differences[identity].items():
            rows.append({"identity": identity, "fiscal_year": int(year), "difference": float(difference)})
    table = pd.DataFrame(rows, columns=["identity", "fiscal_year", "difference"])
    table["holds"] = table["difference"].abs() <= TOLERANCE
    return table


def assert_articulates(company):
    """Raise AssertionError naming the first identity and year that does not hold."""
    table = articulation(company)
    broken = table[~table["holds"]]
    if len(broken):
        first = broken.iloc[0]
        ticker = company["profile"]["ticker"]
        raise AssertionError(f"{ticker}: {first['identity']} does not hold in FY{first['fiscal_year']} (difference {first['difference']:.2f})")


company = load_company("TMH")
table = articulation(company)
print(table.groupby("identity", sort=False)["holds"].all())
assert_articulates(company)

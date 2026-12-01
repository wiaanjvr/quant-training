import pandas as pd

TOTALS = [
    ("total_current_assets_m", ["cash_m", "receivables_m", "inventory_m", "other_current_assets_m"]),
    ("total_assets_m", ["total_current_assets_m", "property_plant_equipment_m", "intangible_assets_m",
                        "other_non_current_assets_m"]),
    ("total_current_liabilities_m", ["payables_m", "short_term_debt_m", "other_current_liabilities_m"]),
    ("total_liabilities_m", ["total_current_liabilities_m", "long_term_debt_m", "other_non_current_liabilities_m"]),
    ("total_equity_m", ["share_capital_m", "retained_earnings_m"]),
    ("total_assets_m", ["total_liabilities_m", "total_equity_m"]),
]


def read_broker_export(path):
    """The broker's lines-by-years export as a numeric years-by-lines table indexed by fiscal_year."""
    raw = pd.read_csv(path, skiprows=1, dtype=str)
    raw["line"] = raw["line"].str.strip().str.lower()
    raw = raw.drop_duplicates()                       # a page-break repeat is the same row twice
    repeated = raw["line"][raw["line"].duplicated()]
    if not repeated.empty:
        raise ValueError(f"{repeated.iloc[0]} appears twice with different figures")
    text = raw.set_index("line")
    figures = text.apply(lambda year: pd.to_numeric(year.str.strip().replace("-", "0").str.replace(",", "")))
    sheet = figures.T.astype(float)
    sheet.index = [int(label.strip().upper().removeprefix("FY")) for label in sheet.index]
    sheet.index.name = "fiscal_year"
    sheet.columns.name = None
    return sheet.sort_index()


def check_balance_sheet(sheet):
    """Assert that every total equals its parts within 0.005 in every year; stop at the first that fails."""
    for total, parts in TOTALS:
        gap = (sheet[total] - sheet[parts].sum(axis=1)).abs()
        broken = gap[gap > 0.005]
        assert broken.empty, f"{total} does not equal its parts in {broken.index[0]} (out by {broken.iloc[0]:.2f})"


sheet = read_broker_export("mersey_grid_broker.csv")
print(sheet[["cash_m", "short_term_debt_m", "long_term_debt_m", "total_equity_m"]])
try:
    check_balance_sheet(sheet)
    print("The broker's balance sheet balances.")
except AssertionError as problem:
    print("The broker's export does not balance:", problem)

import json

import pandas as pd


def year_end_row(ticker, balance_sheet, notes):
    """The balance-sheet row for `ticker` in the notes' fiscal year. Raises ValueError for notes about
    another company or a company and year the table does not hold."""
    if notes["ticker"] != ticker:
        raise ValueError(f"the notes are for {notes['ticker']}, not {ticker}")
    year = notes["fiscal_year"]
    rows = balance_sheet[(balance_sheet["ticker"] == ticker) & (balance_sheet["fiscal_year"] == year)]
    if rows.empty:
        raise ValueError(f"the balance sheet has no row for {ticker} in FY{year}")
    return rows.iloc[0]


def claims_less_assets(row, notes):
    """Everything between enterprise value and equity value, in millions: claims ahead of the shareholders
    less the cash and non-operating assets that FCFF did not count. FCFF is before lease payments."""
    borrowings = row["short_term_debt_m"] + row["long_term_debt_m"]
    return (
        borrowings
        - row["cash_m"]
        + notes["lease_liabilities_m"]
        + notes["non_controlling_interests_m"]
        - notes["associates_m"]
    )


def diluted_share_count(row, notes, share_price):
    """Year-end shares plus treasury-stock dilution from the options in the money at `share_price`."""
    extra = sum(
        option["number"] * (1 - option["strike"] / share_price)
        for option in notes["options"]
        if option["strike"] < share_price
    )
    return row["shares_year_end_m"] + extra


def share_value(ticker, enterprise_value, balance_sheet, notes, share_price):
    """Equity value (millions), diluted shares (millions) and value per share for `ticker`."""
    row = year_end_row(ticker, balance_sheet, notes)
    equity = enterprise_value - claims_less_assets(row, notes)
    shares = diluted_share_count(row, notes, share_price)
    return {"equity_value": float(equity), "diluted_shares": float(shares), "value_per_share": float(equity / shares)}


def market_implied_ev(ticker, balance_sheet, notes, share_price):
    """The enterprise value (millions) at which the value per share equals `share_price`."""
    row = year_end_row(ticker, balance_sheet, notes)
    equity = share_price * diluted_share_count(row, notes, share_price)
    return float(equity + claims_less_assets(row, notes))


balance_sheet = pd.read_csv("balance_sheet.csv")
with open("bkl_notes_fy2025.json", encoding="utf-8") as handle:
    notes = json.load(handle)

price = 82.56
print(f"The price of ZAR {price} implies an enterprise value of ZAR {market_implied_ev('BKL', balance_sheet, notes, price):,.1f}m")
for enterprise_value in [1000.0, 1500.0, 2000.0, 2500.0]:  # replace with your own DCF's figure
    result = share_value("BKL", enterprise_value, balance_sheet, notes, price)
    print(f"EV {enterprise_value:,.0f}m -> ZAR {result['value_per_share']:.2f} a share on {result['diluted_shares']:.3f}m shares")

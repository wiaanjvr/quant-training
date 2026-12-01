import pandas as pd


def per_share_table(income, balance, ticker):
    """Basic and year-end EPS, DPS, payout ratio and earnings cover by fiscal year."""
    inc = income[income["ticker"] == ticker].set_index("fiscal_year").sort_index()
    bal = balance[balance["ticker"] == ticker].set_index("fiscal_year")
    if inc.empty:
        raise ValueError(f"no income statements for {ticker!r}")
    table = pd.DataFrame(index=inc.index)
    table["eps_basic"] = inc["net_income_m"] / inc["shares_weighted_m"]
    table["eps_year_end"] = inc["net_income_m"] / bal["shares_year_end_m"].reindex(inc.index)   # same year, by label
    table["dps"] = inc["dividend_per_share"]
    table["payout_ratio"] = (table["dps"] / table["eps_basic"]).where(table["eps_basic"] > 0)
    table["earnings_cover"] = (table["eps_basic"] / table["dps"]).where(table["dps"] > 0)
    return table


def diluted_eps(net_income, weighted_shares, options, strike, average_price):
    """Diluted EPS by the treasury stock method; equal to basic EPS for a loss."""
    extra = 0.0
    if average_price > strike and net_income >= 0:
        extra = options * (1 - strike / average_price)   # shares issued less shares the proceeds buy back
    return net_income / (weighted_shares + extra)


income = pd.read_csv("income_statement.csv")
balance = pd.read_csv("balance_sheet.csv")
print(per_share_table(income, balance, "CDG").round(4).to_string())
print("Diluted EPS example:", round(diluted_eps(90.0, 30.0, 3.0, 40.0, 60.0), 4))

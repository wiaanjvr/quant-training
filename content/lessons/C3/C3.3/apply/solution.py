import pandas as pd

BANDS = [(6.5, 0.0135), (4.0, 0.0165), (2.0, 0.0340)]   # (lowest cover, spread); below 2.0: 0.0480


def spread_for(operating_profit, interest_expense):
    """House credit spread from interest cover."""
    if interest_expense == 0:
        return 0.0135
    cover = operating_profit / interest_expense
    for lowest_cover, spread in BANDS:
        if cover >= lowest_cover:
            return spread
    return 0.0480


def published_year(date):
    """Latest fiscal year whose accounts are public on `date` (FY t appears on 1 March of t + 1)."""
    date = pd.Timestamp(date)
    return date.year - 1 if date >= pd.Timestamp(year=date.year, month=3, day=1) else date.year - 2


def wacc_table(securities, prices, balance_sheet, income, curves, date, equity_risk_premium=0.05):
    """Each non-financial company's WACC on `date`, in its own currency."""
    fy = published_year(date)
    companies = securities[securities["sector"] != "Financials"].set_index("ticker").sort_index()

    close = prices[prices["date"] == date].set_index("ticker")["close"]
    bs = balance_sheet[balance_sheet["fiscal_year"] == fy].set_index("ticker")
    inc = income[income["fiscal_year"] == fy].set_index("ticker")
    ten_year = curves[(curves["date"] == date) & (curves["tenor"] == "10Y")].set_index("currency")["yield"]

    table = companies[["currency", "beta"]].copy()
    quoted = table["currency"].map(ten_year)
    f = table["currency"].map(lambda c: 1 if c == "EUR" else 2)
    spread = pd.Series({t: spread_for(inc.loc[t, "operating_profit_m"], inc.loc[t, "interest_expense_m"]) for t in table.index})

    table["risk_free"] = (1 + quoted / f) ** f - 1
    table["cost_of_equity"] = table["risk_free"] + table["beta"] * equity_risk_premium
    table["cost_of_debt"] = (1 + (quoted + spread) / f) ** f - 1
    pre_tax = inc.loc[table.index, "pre_tax_income_m"]
    table["tax_rate"] = (inc.loc[table.index, "tax_expense_m"] / pre_tax).where(pre_tax > 0, 0.0)

    debt = bs.loc[table.index, "short_term_debt_m"] + bs.loc[table.index, "long_term_debt_m"]
    equity = close.loc[table.index] * bs.loc[table.index, "shares_year_end_m"]
    table["debt_weight"] = debt / (debt + equity)
    table["wacc"] = ((1 - table["debt_weight"]) * table["cost_of_equity"]
                     + table["debt_weight"] * table["cost_of_debt"] * (1 - table["tax_rate"]))
    return table


# Scratch area: the coverage list on 30 October 2026, against the habitual 9%.
table = wacc_table(pd.read_csv("securities.csv"), pd.read_csv("prices.csv"), pd.read_csv("balance_sheet.csv"),
                   pd.read_csv("income_statement.csv"), pd.read_csv("yield_curves.csv"), "2026-10-30")
print(table.loc["BKL"])
print("Above 9% (flattered by the habit):", int((table["wacc"] > 0.09).sum()))
print("Below 9% (penalised by it):", int((table["wacc"] < 0.09).sum()))
print(table.groupby("currency")["wacc"].agg(["min", "median", "max"]).round(4))

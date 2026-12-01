import json

import numpy as np
import pandas as pd

SPREAD_BANDS = [(6.5, 0.0135), (4.0, 0.0165), (2.0, 0.0340)]  # (lowest interest cover, spread); below 2: 0.0480
LOWEST_SPREAD, HIGHEST_SPREAD = 0.0135, 0.0480


def annual_effective(quoted, currency):
    """A quoted government-style yield as an annual effective rate: once a year for EUR, twice otherwise."""
    per_year = 1 if currency == "EUR" else 2
    return (1 + quoted / per_year) ** per_year - 1


def house_spread(operating_profit, interest_expense):
    """The house credit spread for a company's interest cover."""
    if interest_expense == 0:
        return LOWEST_SPREAD
    cover = operating_profit / interest_expense
    for lowest_cover, spread in SPREAD_BANDS:
        if cover >= lowest_cover:
            return spread
    return HIGHEST_SPREAD


def one_row(table, **conditions):
    """The single row of `table` matching every column = value condition."""
    mask = pd.Series(True, index=table.index)
    for column, value in conditions.items():
        mask &= table[column] == value
    rows = table[mask]
    if rows.empty:
        raise ValueError(f"no row for {conditions}")
    return rows.iloc[0]


def cost_of_capital(ticker, notes, date, securities, prices, balance_sheet, income, curves, equity_risk_premium=0.05):
    """WACC and its parts for `ticker` on `date`, by the house rules, from the accounts of the notes' year."""
    if notes["ticker"] != ticker:
        raise ValueError(f"the notes are for {notes['ticker']}, not {ticker}")
    year = notes["fiscal_year"]
    security = one_row(securities, ticker=ticker)
    accounts = one_row(income, ticker=ticker, fiscal_year=year)
    position = one_row(balance_sheet, ticker=ticker, fiscal_year=year)
    close = one_row(prices, ticker=ticker, date=date)["close"]
    quoted = one_row(curves, date=date, currency=security["currency"], tenor="10Y")["yield"]

    risk_free = annual_effective(quoted, security["currency"])
    cost_of_equity = risk_free + security["beta"] * equity_risk_premium
    spread = house_spread(accounts["operating_profit_m"], accounts["interest_expense_m"])
    cost_of_debt = annual_effective(quoted + spread, security["currency"])
    pre_tax = accounts["pre_tax_income_m"]
    tax_rate = accounts["tax_expense_m"] / pre_tax if pre_tax > 0 else 0.0

    equity_value = close * position["shares_year_end_m"]
    debt_value = position["short_term_debt_m"] + position["long_term_debt_m"] + notes["lease_liabilities_m"]
    total = equity_value + debt_value
    wacc = equity_value / total * cost_of_equity + debt_value / total * cost_of_debt * (1 - tax_rate)
    return {key: float(value) for key, value in {
        "risk_free": risk_free, "cost_of_equity": cost_of_equity, "cost_of_debt": cost_of_debt,
        "tax_rate": tax_rate, "equity_value": equity_value, "debt_value": debt_value, "wacc": wacc,
    }.items()}


def dcf(revenue_0, nwc_0, drivers, wacc, terminal_growth):
    """Enterprise value from an explicit FCFF forecast and a perpetuity-growth terminal value, with the
    terminal value's share of the total and the exit multiple it implies."""
    if wacc <= terminal_growth:
        raise ValueError("the WACC must be above terminal growth")
    growth = np.asarray(drivers["growth"], dtype=float)
    years = np.arange(1, len(growth) + 1)
    revenue = revenue_0 * np.cumprod(1 + growth)
    ebitda = revenue * drivers["ebitda_margin"]
    depreciation = revenue * drivers["da_pct"]
    working_capital = revenue * drivers["nwc_pct"]
    fcff = ((ebitda - depreciation) * (1 - drivers["tax_rate"]) + depreciation
            - revenue * drivers["capex_pct"] - np.diff(np.concatenate([[nwc_0], working_capital])))
    discount = (1 + wacc) ** -years
    terminal = fcff[-1] * (1 + terminal_growth) / (wacc - terminal_growth)
    enterprise_value = float((fcff * discount).sum() + terminal * discount[-1])
    return {
        "fcff": [float(x) for x in fcff],
        "enterprise_value": enterprise_value,
        "terminal_share": float(terminal * discount[-1] / enterprise_value),
        "exit_multiple": float(terminal / ebitda[-1]),
    }


def test_dcf_one_year_by_hand():
    """No growth, no tax, no capital spending: FCFF is 20, the terminal value 20 / 0.10 = 200 at year 1,
    so the enterprise value is (20 + 200) / 1.1 = 200."""
    drivers = {"growth": [0.0], "ebitda_margin": 0.2, "da_pct": 0.0, "capex_pct": 0.0, "nwc_pct": 0.1, "tax_rate": 0.0}
    result = dcf(100.0, 10.0, drivers, 0.10, 0.0)
    assert abs(result["enterprise_value"] - 200.0) < 1e-9
    assert abs(result["terminal_share"] - 200.0 / 1.1 / 200.0) < 1e-12


def test_dcf_working_capital_starts_from_year_0():
    """Revenue grows from 100 to 110; EBITDA is 33 and working capital rises from 20 to 22, so FCFF is 31."""
    drivers = {"growth": [0.10], "ebitda_margin": 0.3, "da_pct": 0.0, "capex_pct": 0.0, "nwc_pct": 0.2, "tax_rate": 0.0}
    result = dcf(100.0, 20.0, drivers, 0.10, 0.0)
    assert abs(result["fcff"][0] - 31.0) < 1e-9


securities = pd.read_csv("securities.csv")
prices = pd.read_csv("prices.csv")
balance_sheet = pd.read_csv("balance_sheet.csv")
income = pd.read_csv("income_statement.csv")
curves = pd.read_csv("yield_curves.csv")
with open("wren_notes_fy2025.json", encoding="utf-8") as handle:
    notes = json.load(handle)

capital = cost_of_capital("WRH", notes, "2026-10-30", securities, prices, balance_sheet, income, curves)
wren_2025 = one_row(income, ticker="WRH", fiscal_year=2025)
wren_bs = one_row(balance_sheet, ticker="WRH", fiscal_year=2025)
base_case = {"growth": [0.07, 0.065, 0.06, 0.05, 0.04], "ebitda_margin": 0.228, "da_pct": 0.05,
             "capex_pct": 0.055, "nwc_pct": 0.124, "tax_rate": capital["tax_rate"]}
nwc_0 = wren_bs["receivables_m"] + wren_bs["inventory_m"] - wren_bs["payables_m"]
valuation = dcf(wren_2025["revenue_m"], nwc_0, base_case, capital["wacc"], 0.03)

print({key: round(value, 6) for key, value in capital.items()})
print(f"EV USD {valuation['enterprise_value']:,.1f}m; terminal share {valuation['terminal_share']:.1%}; "
      f"exit multiple {valuation['exit_multiple']:.2f}x FY2030 EBITDA")

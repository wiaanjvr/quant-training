"""Reference values for C2.1 to C2.5, computed straight from the CSVs, independent of any solution.

Module definitions (C2 notation sheet, shared by every lesson):
  gross margin       gross_profit_m / revenue_m
  EBITDA margin      ebitda_m / revenue_m
  operating margin   operating_profit_m / revenue_m        (operating profit = EBIT)
  net margin         net_income_m / revenue_m
  growth             value_y / value_{y-1} - 1 ;  CAGR = (last / first) ** (1 / n) - 1, n = years between
  working capital    receivables_m + inventory_m - payables_m        (trade working capital)
  total debt         short_term_debt_m + long_term_debt_m
  net debt           total debt - cash_m
  debt to equity     total debt / total_equity_m
  net debt / EBITDA  net debt / ebitda_m
  interest cover     operating_profit_m / interest_expense_m
  tax rate t         tax_expense_m / pre_tax_income_m when pre_tax_income_m > 0, else 0
  FCF                cash_from_operations_m + capital_expenditure_m + capitalised_development_m (= free_cash_flow_m)
  FCFF               FCF + interest_expense_m * (1 - t)
  FCFE               FCF + net_borrowing_m
  ROE                net_income_m / total_equity_m (year end)
  ROA                net_income_m / total_assets_m (year end)
  DuPont             net margin * asset turnover (revenue / total assets) * equity multiplier (assets / equity)
  NOPAT              operating_profit_m * (1 - t)
  invested capital   total_equity_m + net debt (year end)
  ROIC               NOPAT / invested capital
  EPS basic          net_income_m / shares_weighted_m ; year-end EPS net_income_m / shares_year_end_m
  payout ratio       dividend_per_share / eps_basic ; earnings cover = eps_basic / dividend_per_share
  FCF dividend cover free_cash_flow_m / -dividends_paid_m (same year)
"""
import pandas as pd
import numpy as np

D = "/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/"
inc = pd.read_csv(D + "finance/income_statement.csv")
bs = pd.read_csv(D + "finance/balance_sheet.csv")
cf = pd.read_csv(D + "finance/cash_flow.csv")
sec = pd.read_csv(D + "market/securities.csv")
pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 40)


def cagr(a, b, n):
    if a <= 0 or b <= 0:
        return float("nan")
    return (b / a) ** (1 / n) - 1


if __name__ == "__main__":
    t = inc[inc.ticker == "TMH"].set_index("fiscal_year")
    out = pd.DataFrame({
        "rev": t.revenue_m,
        "g": t.revenue_m / t.revenue_m.shift() - 1,
        "gm": t.gross_profit_m / t.revenue_m,
        "em": t.ebitda_m / t.revenue_m,
        "om": t.operating_profit_m / t.revenue_m,
        "nm": t.net_income_m / t.revenue_m,
        "int/rev": t.interest_expense_m / t.revenue_m,
    })
    print(out)
    print("TMH revenue CAGR 21-25", cagr(909.15, 1203.22, 4), "wrong n=5", cagr(909.15, 1203.22, 5))
    print("om change", out.om[2025] - out.om[2021], "nm change", out.nm[2025] - out.nm[2021])

"""Research's rules for company statements, as data. Tobias's specification; do not edit.

TEMPLATE  the firm's statement template: the columns of each statement, in order, as in the firm's data.
          Money is in millions of the listing currency; eps_basic and dividend_per_share are in the
          currency per share; shares are in millions.
COSTS     income-statement lines the template stores as positive amounts.
IDENTITIES  every identity the three statements must satisfy. Each is a list of terms
          (coefficient, statement, field, lag): the identity holds in fiscal year y when the sum of
          coefficient x figure is zero to within TOLERANCE, where a term with lag 1 reads the figure of
          year y - 1 (the balance sheet at the start of the year).
"""

TOLERANCE = 0.005  # half of the smallest unit in the statements (0.01 million)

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

# Companies do not print free cash flow. Research derives it, as the firm's data always has:
# free_cash_flow_m = cash_from_operations_m + capital_expenditure_m + capitalised_development_m
DERIVED = {("cash_flow", "free_cash_flow_m"): [("cash_flow", "cash_from_operations_m"),
                                               ("cash_flow", "capital_expenditure_m"),
                                               ("cash_flow", "capitalised_development_m")]}

COSTS = ["cost_of_sales_m", "operating_expenses_m", "depreciation_amortisation_m", "impairment_m",
         "interest_expense_m", "tax_expense_m"]

I, B, C = "income", "balance", "cash_flow"

IDENTITIES = {
    # income statement
    "gross_profit": [(1, I, "gross_profit_m", 0), (-1, I, "revenue_m", 0), (1, I, "cost_of_sales_m", 0)],
    "ebitda": [(1, I, "ebitda_m", 0), (-1, I, "gross_profit_m", 0), (1, I, "operating_expenses_m", 0),
               (-1, I, "other_operating_income_m", 0)],
    "operating_profit": [(1, I, "operating_profit_m", 0), (-1, I, "ebitda_m", 0),
                         (1, I, "depreciation_amortisation_m", 0), (1, I, "impairment_m", 0)],
    "pre_tax_income": [(1, I, "pre_tax_income_m", 0), (-1, I, "operating_profit_m", 0), (1, I, "interest_expense_m", 0)],
    "net_income": [(1, I, "net_income_m", 0), (-1, I, "pre_tax_income_m", 0), (1, I, "tax_expense_m", 0)],
    # balance sheet
    "current_assets": [(1, B, "total_current_assets_m", 0), (-1, B, "cash_m", 0), (-1, B, "receivables_m", 0),
                       (-1, B, "inventory_m", 0), (-1, B, "other_current_assets_m", 0)],
    "total_assets": [(1, B, "total_assets_m", 0), (-1, B, "total_current_assets_m", 0),
                     (-1, B, "property_plant_equipment_m", 0), (-1, B, "intangible_assets_m", 0),
                     (-1, B, "other_non_current_assets_m", 0)],
    "current_liabilities": [(1, B, "total_current_liabilities_m", 0), (-1, B, "payables_m", 0),
                            (-1, B, "short_term_debt_m", 0), (-1, B, "other_current_liabilities_m", 0)],
    "total_liabilities": [(1, B, "total_liabilities_m", 0), (-1, B, "total_current_liabilities_m", 0),
                          (-1, B, "long_term_debt_m", 0), (-1, B, "other_non_current_liabilities_m", 0)],
    "equity": [(1, B, "total_equity_m", 0), (-1, B, "share_capital_m", 0), (-1, B, "retained_earnings_m", 0)],
    "balance_sheet": [(1, B, "total_assets_m", 0), (-1, B, "total_liabilities_m", 0), (-1, B, "total_equity_m", 0)],
    "liabilities_and_equity": [(1, B, "total_liabilities_and_equity_m", 0), (-1, B, "total_liabilities_m", 0),
                               (-1, B, "total_equity_m", 0)],
    # cash flow statement
    "operating_cash_flow": [(1, C, "cash_from_operations_m", 0), (-1, C, "net_income_m", 0),
                            (-1, C, "depreciation_amortisation_m", 0), (-1, C, "impairment_m", 0),
                            (-1, C, "other_non_cash_m", 0), (-1, C, "change_in_working_capital_m", 0)],
    "investing_cash_flow": [(1, C, "cash_from_investing_m", 0), (-1, C, "capital_expenditure_m", 0),
                            (-1, C, "capitalised_development_m", 0), (-1, C, "acquisitions_m", 0),
                            (-1, C, "disposals_m", 0)],
    "financing_cash_flow": [(1, C, "cash_from_financing_m", 0), (-1, C, "net_borrowing_m", 0),
                            (-1, C, "shares_issued_repurchased_m", 0), (-1, C, "dividends_paid_m", 0)],
    "net_change_in_cash": [(1, C, "net_change_in_cash_m", 0), (-1, C, "cash_from_operations_m", 0),
                           (-1, C, "cash_from_investing_m", 0), (-1, C, "cash_from_financing_m", 0)],
    "cash_roll": [(1, C, "cash_end_m", 0), (-1, C, "cash_start_m", 0), (-1, C, "net_change_in_cash_m", 0)],
    # ties between the statements
    "net_income_tie": [(1, C, "net_income_m", 0), (-1, I, "net_income_m", 0)],
    "depreciation_tie": [(1, C, "depreciation_amortisation_m", 0), (-1, I, "depreciation_amortisation_m", 0)],
    "impairment_tie": [(1, C, "impairment_m", 0), (-1, I, "impairment_m", 0)],
    "cash_tie": [(1, C, "cash_end_m", 0), (-1, B, "cash_m", 0)],
    "opening_cash": [(1, C, "cash_start_m", 0), (-1, B, "cash_m", 1)],
    # roll-forwards from last year's balance sheet
    "working_capital": [(1, C, "change_in_working_capital_m", 0), (1, B, "receivables_m", 0), (-1, B, "receivables_m", 1),
                        (1, B, "inventory_m", 0), (-1, B, "inventory_m", 1), (-1, B, "payables_m", 0),
                        (1, B, "payables_m", 1)],
    "net_borrowing": [(1, C, "net_borrowing_m", 0), (-1, B, "short_term_debt_m", 0), (-1, B, "long_term_debt_m", 0),
                      (1, B, "short_term_debt_m", 1), (1, B, "long_term_debt_m", 1)],
    "equity_roll": [(1, B, "total_equity_m", 0), (-1, B, "total_equity_m", 1), (-1, C, "net_income_m", 0),
                    (-1, C, "dividends_paid_m", 0), (-1, C, "shares_issued_repurchased_m", 0)],
}

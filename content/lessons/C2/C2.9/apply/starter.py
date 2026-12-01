# Three statements that cannot disagree. Write three_statement and at least three test_ functions
# to Tobias's specification.
import pandas as pd

OPENING = {"revenue_m": 400.0, "cash_m": 35.0, "receivables_m": 55.0, "inventory_m": 40.0, "ppe_m": 220.0,
           "payables_m": 30.0, "debt_m": 120.0, "equity_m": 200.0}
DRIVERS = {"gross_margin": 0.40, "opex_ratio": 0.22, "capex_ratio": 0.06, "depreciation_rate": 0.10,
           "dso": 50.0, "dio": 60.0, "dpo": 45.0, "interest_rate": 0.05, "tax_rate": 0.25,
           "payout_ratio": 0.40, "debt_repayment_m": 20.0}

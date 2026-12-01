# Explore: a three-year linked forecast for Tamar Homeware (TMH), USD millions. Nothing here is graded.
import numpy as np
import pandas as pd

income = pd.read_csv("income_statement.csv")

growth = [0.05, 0.05, 0.05]            # revenue growth, FY2026 to FY2028
gross_margin, opex_ratio, tax_rate, payout = 0.42, 0.29, 0.25, 0.40
depreciation_rate, capex_ratio = 0.10, 0.04

revenue = 1203.22                       # FY2025
cash, ppe, equity, debt = 60.0, 400.0, 460.0, 0.0
gaps = []
for g in growth:
    revenue = revenue * (1 + g)
    depreciation = depreciation_rate * ppe
    profit = revenue * (gross_margin - opex_ratio) - depreciation
    net_income = profit * (1 - tax_rate) if profit > 0 else profit
    dividends = payout * max(net_income, 0.0)
    capex = capex_ratio * revenue
    cash = cash + net_income + depreciation - capex - dividends
    ppe = ppe + capex - depreciation
    equity = equity + net_income - dividends
    gaps.append(round((cash + ppe) - (debt + equity), 6))
    print(f"revenue {revenue:9.2f}  net income {net_income:7.2f}  cash {cash:8.2f}  equity {equity:8.2f}")
print("balance check (assets - liabilities - equity):", gaps)

import pandas as pd


def annual_effective(quoted_yield, periods_per_year):
    """Annual effective rate of a yield quoted with `periods_per_year` compounding periods."""
    ...


def risk_free_rate(curves, currency, date, tenor="10Y"):
    """Government yield for currency, date and tenor, as an annual effective rate."""
    ...


def cost_of_equity(risk_free, beta, equity_risk_premium=0.05):
    """CAPM cost of equity."""
    ...


# Scratch area: Yarrow Provisions' cost of equity in rand on 30 October 2026.
curves = pd.read_csv("yield_curves.csv")
securities = pd.read_csv("securities.csv")

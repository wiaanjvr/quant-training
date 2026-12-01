import pandas as pd

MONEY_MARKET = {"3M", "6M"}


def annual_effective(quoted_yield, periods_per_year):
    """Annual effective rate of a yield quoted with `periods_per_year` compounding periods."""
    return (1 + quoted_yield / periods_per_year) ** periods_per_year - 1


def risk_free_rate(curves, currency, date, tenor="10Y"):
    """Government yield for currency, date and tenor, as an annual effective rate."""
    if tenor in MONEY_MARKET:
        raise ValueError(f"{tenor} is a money-market yield (simple interest); use a tenor of 1Y or longer")
    mask = (curves["date"] == date) & (curves["currency"] == currency) & (curves["tenor"] == tenor)
    rows = curves.loc[mask, "yield"]
    if rows.empty:
        raise ValueError(f"no {currency} {tenor} yield on {date}")
    coupons_per_year = 1 if currency == "EUR" else 2
    return annual_effective(float(rows.iloc[0]), coupons_per_year)


def cost_of_equity(risk_free, beta, equity_risk_premium=0.05):
    """CAPM cost of equity."""
    return risk_free + beta * equity_risk_premium


# Scratch area: Yarrow Provisions' cost of equity in rand on 30 October 2026.
curves = pd.read_csv("yield_curves.csv")
securities = pd.read_csv("securities.csv")
beta = float(securities.loc[securities["ticker"] == "YRP", "beta"].iloc[0])
r_f = risk_free_rate(curves, "ZAR", "2026-10-30")
print("Rand risk-free rate:", round(r_f, 6))
print("Yarrow cost of equity, rand:", round(cost_of_equity(r_f, beta), 6))

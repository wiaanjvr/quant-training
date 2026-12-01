import numpy as np


def usd_totals(balances, rates):
    """Each family's total in US dollars at each date, shape (families, dates)."""
    if balances.shape[1] != rates.shape[1]:
        raise ValueError(f"{balances.shape[1]} currencies in the balances but {rates.shape[1]} in the rates")
    return balances @ rates.T     # (families, currencies) @ (currencies, dates)


rates = np.array([
    [1.0, 1.095108, 1.240213, 0.061148],   # 31 July 2026: USD, EUR, GBP, ZAR
    [1.0, 1.067273, 1.249201, 0.061119],   # 31 August 2026
    [1.0, 1.054082, 1.213170, 0.058687],   # 30 September 2026
])
balances = np.array([[2_000_000.0, 500_000.0, 1_200_000.0, 0.0], [0.0, 0.0, 300_000.0, 40_000_000.0]])
print(usd_totals(balances, rates).round(2))

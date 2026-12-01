import numpy as np

QUOTES = {"Halden Bank": (0.0720, 365), "Corbridge & Co": (0.0725, 4), "Severn Private": (0.0715, np.inf)}


def effective_annual_rate(rate, m):
    """Effective annual rate of `rate` compounded m times a year; m = np.inf means continuously."""
    if np.isinf(m):
        return float(np.expm1(rate))                      # the limit of (1 + r/m)^m - 1
    return float(np.expm1(m * np.log1p(rate / m)))


def cheapest(quotes):
    """Name of the quote with the lowest effective annual rate."""
    return min(quotes, key=lambda name: effective_annual_rate(*quotes[name]))


for name, (rate, m) in QUOTES.items():
    print(f"{name}: {effective_annual_rate(rate, m):.4%}")
print("Cheapest:", cheapest(QUOTES))

import numpy as np

QUOTES = {"Halden Bank": (0.0720, 365), "Corbridge & Co": (0.0725, 4), "Severn Private": (0.0715, np.inf)}


def effective_annual_rate(rate, m):
    """Effective annual rate of `rate` compounded m times a year; m = np.inf means continuously."""
    ...


def cheapest(quotes):
    """Name of the quote with the lowest effective annual rate."""
    ...

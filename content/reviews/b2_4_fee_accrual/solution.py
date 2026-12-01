import numpy as np
import pandas as pd


def _years(dates):
    """Years since the first date: calendar days over 365."""
    stamps = pd.to_datetime(list(dates))
    return np.asarray((stamps - stamps[0]).days, dtype=float) / 365


def fee_left(dates, values, annual_rate):
    """Fee with each interval charged at its opening value: a left Riemann sum of the value."""
    values = np.asarray(values, dtype=float)
    return float(annual_rate * (np.diff(_years(dates)) * values[:-1]).sum())


def fee_trapezoid(dates, values, annual_rate):
    """Fee with each interval charged at the average of its two ends: the trapezoid rule."""
    return float(annual_rate * np.trapezoid(np.asarray(values, dtype=float), _years(dates)))

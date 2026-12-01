import matplotlib.pyplot as plt
import numpy as np

SECOND = 31_536_000   # compounding periods in a 365-day year, one a second


def compound_value(principal, rate, years, m):
    """Value of a deposit compounded m times a year; m may be an array. Accurate for m up to 10**18."""
    ...


def continuous_value(principal, rate, years):
    """Value under continuous compounding: the limit of compound_value as m grows."""
    ...


def continuous_rate(rate, m):
    """The continuously compounded rate equivalent to `rate` compounded m times a year."""
    ...


def periodic_rate(continuous, m):
    """The rate compounded m times a year equivalent to the continuously compounded rate `continuous`."""
    ...


def compounding_figure(principal, rate, years, frequencies):
    """Value against compounding frequency on a log x-axis, with the continuous limit as a horizontal line."""
    ...


# Try your functions here. Run executes this file; Submit assesses the functions.
for m in [1, 12, 365, SECOND]:
    print(m, compound_value(1_000_000, 0.04, 10, m))
print("continuous", continuous_value(1_000_000, 0.04, 10))

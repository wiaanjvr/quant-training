import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def dcf_value(cash_flow, growth, wacc, terminal_growth, years):
    """Enterprise value; `wacc` and `terminal_growth` may be arrays that broadcast together."""
    ...


def value_grid(cash_flow, growth, waccs, terminal_growths, years, net_debt, shares):
    """Value per share for every pair of discount rate (rows) and terminal growth (columns)."""
    ...


waccs = np.arange(0.075, 0.0951, 0.005)
terminal_growths = np.arange(0.02, 0.0401, 0.005)
print(waccs, terminal_growths)

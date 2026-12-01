# Sixty-four bonds in one column: risk_table, shock_table, needs_repricing and WORST_FIRST_ORDER.
import pandas as pd

from bond_tools import bond_yield, schedule

bonds = pd.read_csv("bonds.csv")

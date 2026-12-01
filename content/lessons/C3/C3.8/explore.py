# Explore: Aldermoor Systems, valued on a grid of discount rates and terminal growth rates at once.
# A simple DCF: last year's free cash flow grows at `growth` for `years`, then at the terminal rate for ever.
# USD millions, except the value per share. Nothing here is graded.

import numpy as np
import pandas as pd

cash_flow = 260.0        # FCFF in FY2025, USD m
growth = 0.06
years = 5
net_debt = 180.70        # borrowings less cash at the FY2025 year end
shares = 66.1207         # millions, at the year end
price = 66.43            # close on 30 October 2026

waccs = np.array([0.075, 0.08, 0.085, 0.09, 0.095])
terminal_growths = np.array([0.02, 0.025, 0.03, 0.035, 0.04])

r = waccs[:, None]                 # rates down the rows, shape (5, 1)
g_inf = terminal_growths[None, :]  # terminal growth across the columns, shape (1, 5)
t = np.arange(1, years + 1)        # forecast years 1 to 5

flows = cash_flow * (1 + growth) ** t                           # shape (5,)
explicit = (flows / (1 + r[..., None]) ** t).sum(axis=-1)       # years on a third axis, then summed away
terminal = flows[-1] * (1 + g_inf) / (r - g_inf) / (1 + r) ** years
enterprise = np.where(r > g_inf, explicit + terminal, np.nan)   # no value where the perpetuity diverges

grid = pd.DataFrame((enterprise - net_debt) / shares, index=waccs, columns=terminal_growths)
grid.index.name, grid.columns.name = "wacc", "terminal_growth"
print(grid.round(2))
print(f"Price: {price}")

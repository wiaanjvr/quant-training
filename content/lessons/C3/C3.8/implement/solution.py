import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


def dcf_value(cash_flow, growth, wacc, terminal_growth, years):
    """Enterprise value; `wacc` and `terminal_growth` may be arrays that broadcast together.

    FCFF grows at `growth` for `years` years from `cash_flow`, then at `terminal_growth` for ever; cash flows
    arrive at year ends. Where the WACC is not above terminal growth the perpetuity diverges: NaN.
    """
    rate = np.asarray(wacc, dtype=float)
    perpetual = np.asarray(terminal_growth, dtype=float)
    t = np.arange(1, years + 1)
    flows = cash_flow * (1 + growth) ** t
    explicit = (flows / (1 + rate[..., None]) ** t).sum(axis=-1)
    with np.errstate(divide="ignore", invalid="ignore"):
        terminal = flows[-1] * (1 + perpetual) / (rate - perpetual) / (1 + rate) ** years
    return np.where(rate > perpetual, explicit + terminal, np.nan)


def value_grid(cash_flow, growth, waccs, terminal_growths, years, net_debt, shares):
    """Value per share for every pair of discount rate (rows) and terminal growth (columns)."""
    waccs = np.asarray(waccs, dtype=float)
    terminal_growths = np.asarray(terminal_growths, dtype=float)
    ev = dcf_value(cash_flow, growth, waccs[:, None], terminal_growths[None, :], years)
    grid = pd.DataFrame((ev - net_debt) / shares, index=waccs, columns=terminal_growths)
    grid.index.name, grid.columns.name = "wacc", "terminal_growth"
    return grid


waccs = np.arange(0.075, 0.0951, 0.005)
terminal_growths = np.arange(0.02, 0.0401, 0.005)
grid = value_grid(260.0, 0.06, waccs, terminal_growths, 5, 180.70, 66.1207)
print(grid.round(2))

fig, ax = plt.subplots(figsize=(7, 4.5))
sns.heatmap(grid.rename(index="{:.1%}".format, columns="{:.1%}".format), center=66.43, cmap="RdBu",
            annot=True, fmt=".1f", ax=ax)
ax.set_title("Aldermoor: value per share (USD) against a price of 66.43")

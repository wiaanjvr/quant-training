import matplotlib.pyplot as plt
import pandas as pd


def side_by_side(drawdowns):
    """One panel per column, side by side on one y-axis, each shading its drawdown in percent. Returns the Figure."""
    columns = list(drawdowns.columns)
    fig, axes = plt.subplots(1, len(columns), sharey=True, squeeze=False, figsize=(4.5 * len(columns), 3.5))
    panels = axes[0]
    for column, ax in zip(columns, panels):
        ax.fill_between(drawdowns.index, drawdowns[column] * 100, 0, alpha=0.6)
        ax.set_title(column)
    panels[0].set_ylabel("Drawdown (%)")
    return fig


# Scratch area: two example sleeves, each held in equal parts from 1 November 2023.
prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
sleeves = pd.DataFrame(
    {
        "Utilities sleeve": (prices[["EMW", "FEL"]] / prices[["EMW", "FEL"]].iloc[0]).mean(axis=1),
        "Technology sleeve": (prices[["ALD", "QLN", "VRC"]] / prices[["ALD", "QLN", "VRC"]].iloc[0]).mean(axis=1),
    }
)
drawdowns = sleeves / sleeves.cummax() - 1
fig = side_by_side(drawdowns)

import matplotlib.pyplot as plt
import pandas as pd

GREY = "#6E7885"


def committee_page(prices, index, weights, start, name="Model"):
    """Growth of 100, relative performance and drawdown for a held model against the index. Returns the Figure.

    The model is bought at the close of the first trading day on or after `start`, in the proportions given by
    `weights`, and held without rebalancing.
    """
    held = prices.loc[start:, list(weights)]
    bench = index.loc[start:]
    model = (100 * held / held.iloc[0] * pd.Series(weights)).sum(axis=1)
    benchmark = 100 * bench / bench.iloc[0]
    relative = (model / benchmark - 1) * 100
    model_drawdown = (model / model.cummax() - 1) * 100
    index_drawdown = (benchmark / benchmark.cummax() - 1) * 100

    fig, (top, middle, bottom) = plt.subplots(3, 1, sharex=True, figsize=(9, 8), height_ratios=[2, 1, 1])

    top.plot(model.index, model, label=name)
    top.plot(benchmark.index, benchmark, label="Index")
    top.axhline(100, linewidth=0.8, color=GREY)
    if (model.index[-1] - model.index[0]).days > 3652:
        top.set_yscale("log")
    top.set_title(
        f"Growth of 100 from {model.index[0]:%d %b %Y}, price return in USD: "
        f"{name} {model.iloc[-1]:.1f}, Index {benchmark.iloc[-1]:.1f}"
    )
    top.set_ylabel("Value of 100 invested (USD)")
    top.legend()

    middle.plot(relative.index, relative, label=f"{name} against the index")
    middle.axhline(0, linewidth=0.8, color=GREY)
    middle.set_ylabel("Relative (%)")

    bottom.plot(model_drawdown.index, model_drawdown, label=name)
    bottom.plot(index_drawdown.index, index_drawdown, label="Index")
    bottom.fill_between(model_drawdown.index, model_drawdown, 0, alpha=0.3)
    bottom.set_ylabel("Drawdown (%)")
    return fig


# Scratch area: the Core Equity model since launch.
prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
index = pd.read_csv("index.csv", parse_dates=["date"], index_col="date")["level"]
core = {ticker: 0.10 for ticker in ["ABE", "ALD", "BMH", "BSA", "EMW", "FEL", "IRA", "LDR", "NGB", "TMH"]}
fig = committee_page(prices, index, core, "2023-11-01", name="Core Equity")

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

transactions = pd.read_csv("transactions.csv")


def trade_size_chart(transactions):
    """Histogram of USD purchase sizes on a log axis, titled with the count and the median. Returns the Figure."""
    buys = transactions[(transactions["type"] == "BUY") & (transactions["currency"] == "USD")]
    sizes = -buys["amount"]
    fig, ax = plt.subplots()
    sns.histplot(sizes, log_scale=True, bins=30, ax=ax)
    ax.set_xlabel("Trade size (USD)")
    ax.set_title(f"{len(sizes)} purchases in dollar accounts, median {sizes.median():,.0f} USD")
    return fig


# Try it on the firm's transactions.
fig = trade_size_chart(transactions)

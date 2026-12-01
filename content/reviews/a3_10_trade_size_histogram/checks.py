import re

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.figure import Figure

from qcheck import CheckFailed, check, expect, short

SAMPLE = pd.DataFrame(
    {
        "transaction_id": [f"T{i:06d}" for i in range(1, 9)],
        "account_id": ["ACC9001"] * 8,
        "date": ["2030-01-02"] * 8,
        "type": ["BUY", "BUY", "SELL", "DEPOSIT", "BUY", "BUY", "BUY", "FEE"],
        "ticker": ["ALD", "KSC", "ALD", None, "VRC", "BWS", "OKG", None],
        "quantity": [100, 50, 20, None, 1000, 300, 10, None],
        "price": [40.0, 100.0, 45.0, None, 5300.0, 10.0, 600.0, None],
        "amount": [-4000.0, -5000.0, 900.0, 1_000_000.0, -5_300_000.0, -3000.0, -6000.0, -250.0],
        "currency": ["USD", "USD", "USD", "USD", "USD", "GBP", "USD", "USD"],
    }
)


def chart(s, transactions):
    fig = s.call("trade_size_chart", transactions)
    if not isinstance(fig, Figure):
        raise CheckFailed(f"`trade_size_chart(transactions)` should return the Figure, but it returned {short(fig)}.")
    return fig, fig.axes[0]


@check(
    "Only USD purchases are counted, as positive sizes",
    concept="ds.seaborn_distributions",
    feedback="Keep the rows where `type` is \"BUY\" and `currency` is \"USD\": sales, deposits, fees and purchases in "
    "other currencies are different questions. A purchase's amount is negative, so its size is `-amount`.",
)
def counted(s):
    fig, ax = chart(s, SAMPLE)
    try:
        total = sum(p.get_height() for p in ax.patches)
        expect.true(abs(total - 4) < 1e-9, f"The histogram's bars add up to {total:g} trades; the sample has 4 USD purchases.")
        low, high = ax.get_xlim()
        expect.true(low > 0, "The x-axis reaches zero or below, so negative amounts were drawn. Use the size, `-amount`.")
    finally:
        plt.close(fig)


@check(
    "The histogram is drawn on a logarithmic x-axis",
    concept="ds.chart_design",
    feedback="Trade sizes span three orders of magnitude. On a linear axis the largest trades stretch the axis and "
    "squash everything else into the first bar; `log_scale=True` gives each factor of ten the same width.",
)
def log_axis(s):
    fig, ax = chart(s, SAMPLE)
    try:
        expect.true(ax.get_xscale() == "log", f"The x-axis scale is {ax.get_xscale()!r}; it should be 'log'.")
    finally:
        plt.close(fig)


@check(
    "The x label gives the unit; the title states the count and the median in whole dollars",
    category="quality",
    concept="ds.chart_design",
    feedback="Set the x label to \"Trade size (USD)\" and build the title from the data, for example "
    "`f\"{len(sizes)} purchases, median {sizes.median():,.0f} USD\"`.",
)
def labelled(s):
    fig, ax = chart(s, SAMPLE)
    try:
        expect.true("USD" in ax.get_xlabel(), f"The x label should give the unit, USD; it is {ax.get_xlabel()!r}.")
        title = " ".join([ax.get_title(loc="left"), ax.get_title(), ax.get_title(loc="right"), fig.get_suptitle() or ""])
        digits = re.sub(r"(?<=\d),(?=\d)", "", title)
        numbers = re.findall(r"\d+(?:\.\d+)?", digits)
        expect.true("4" in numbers, f"The title should state that 4 purchases are drawn; it reads {title.strip()!r}.")
        expect.true("5500" in numbers, f"The title should state the median size, 5,500 USD; it reads {title.strip()!r}.")
    finally:
        plt.close(fig)

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

transactions = pd.read_csv("transactions.csv")


def trade_size_chart(transactions):
    """Histogram of USD purchase sizes on a log axis, titled with the count and the median. Returns the Figure."""
    ...


# Try it on the firm's transactions.

import pandas as pd


def clean_transactions(raw):
    """The export with duplicates removed, amount as float, fees negative, and transaction ids unique."""
    ...


raw = pd.read_csv("transactions_export.csv")
print(raw["amount"].head(8).tolist())

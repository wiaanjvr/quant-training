import pandas as pd


def clean_transactions(raw):
    """The export with duplicates removed, amount as float, fees negative, and transaction ids unique."""
    frame = raw.drop_duplicates().copy()
    text = frame["amount"].astype(str).str.replace(",", "")
    frame["amount"] = text.str.split().str[-1].astype(float)      # "USD -12500.00" -> -12500.0
    fees = frame["type"] == "FEE"
    frame.loc[fees, "amount"] = -frame.loc[fees, "amount"].abs()
    assert not frame["transaction_id"].duplicated().any(), "a transaction id appears on two different rows"
    return frame


raw = pd.read_csv("transactions_export.csv")
clean = clean_transactions(raw)
print(len(clean), "transactions")
print(clean.groupby("currency")["amount"].sum().round(2))

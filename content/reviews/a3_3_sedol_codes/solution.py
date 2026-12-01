import pandas as pd


def load_instruments(path):
    """The custodian's instrument list, indexed by SEDOL as text, with listing dates and lot sizes typed."""
    return pd.read_csv(
        path,
        dtype={"sedol": str},
        parse_dates=["listed"],
        dayfirst=True,
        thousands=",",
        index_col="sedol",
    )


instruments = load_instruments("instrument_list.csv")
print(instruments.dtypes)
print(instruments.loc["0263494"])

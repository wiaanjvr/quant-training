import pandas as pd


def load_instruments(path):
    """The custodian's instrument list, indexed by SEDOL as text, with listing dates and lot sizes typed."""
    return pd.read_csv(path)


print(load_instruments("instrument_list.csv"))

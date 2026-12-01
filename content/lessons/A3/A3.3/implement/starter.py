import pandas as pd


def load_series(path, column):
    """Return `column` of the CSV file at `path` as a float Series indexed by its `date` column."""
    # pd.read_csv(path, parse_dates=["date"], index_col="date"), then select the column.
    return None


def pair_by_row(london, johannesburg):
    """Reproduce the spreadsheet: the first n closes of each Series paired by position.

    Returns a DataFrame indexed by London's first n dates, with the columns london_close,
    johannesburg_close and johannesburg_date.
    """
    n = min(len(london), len(johannesburg))
    return None


def closed_days(london, johannesburg):
    """Return {"london": dates London was shut while Johannesburg traded, "johannesburg": the reverse}."""
    return {}


def holding_value(london, johannesburg, zar_per_gbp, london_shares, johannesburg_shares):
    """The holding's value in rand on every date both exchanges traded."""
    return None


# Try your functions here. Run executes this file; Submit assesses the functions.
london = load_series("prices/amberley_london.csv", "close")
johannesburg = load_series("prices/amberley_johannesburg.csv", "close")
zar_per_gbp = load_series("prices/zar_per_gbp.csv", "zar_per_gbp")
print(london)

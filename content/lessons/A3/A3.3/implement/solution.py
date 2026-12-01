import pandas as pd


def load_series(path, column):
    """Return `column` of the CSV file at `path` as a float Series indexed by its `date` column."""
    return pd.read_csv(path, parse_dates=["date"], index_col="date")[column]


def pair_by_row(london, johannesburg):
    """Reproduce the spreadsheet: the first n closes of each Series paired by position.

    Returns a DataFrame indexed by London's first n dates, with the columns london_close,
    johannesburg_close and johannesburg_date.
    """
    n = min(len(london), len(johannesburg))
    return pd.DataFrame(
        {
            "london_close": london.iloc[:n].to_numpy(),
            "johannesburg_close": johannesburg.iloc[:n].to_numpy(),
            "johannesburg_date": johannesburg.index[:n],
        },
        index=london.index[:n],
    )


def closed_days(london, johannesburg):
    """Return {"london": dates London was shut while Johannesburg traded, "johannesburg": the reverse}."""
    return {
        "london": johannesburg.index.difference(london.index),
        "johannesburg": london.index.difference(johannesburg.index),
    }


def holding_value(london, johannesburg, zar_per_gbp, london_shares, johannesburg_shares):
    """The holding's value in rand on every date both exchanges traded."""
    london_both, johannesburg_both = london.align(johannesburg, join="inner")
    rates = zar_per_gbp.loc[london_both.index]
    return london_both * london_shares * rates + johannesburg_both * johannesburg_shares


# Try your functions here. Run executes this file; Submit assesses the functions.
london = load_series("prices/amberley_london.csv", "close")
johannesburg = load_series("prices/amberley_johannesburg.csv", "close")
zar_per_gbp = load_series("prices/zar_per_gbp.csv", "zar_per_gbp")

pairs = pair_by_row(london, johannesburg)
wrong = pairs.loc[pairs.index != pairs["johannesburg_date"]]
print(len(wrong), "rows paired different days, from", wrong.index[0].date(), "to", wrong.index[-1].date())
print(closed_days(london, johannesburg))
value = holding_value(london, johannesburg, zar_per_gbp, 24_000, 60_000)
print(value.loc["2026-04-24":"2026-05-06"].round(2))

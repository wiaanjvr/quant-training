import pandas as pd


def test_windows(dates, train=24, test=6):
    """Return complete rolling development and future date blocks."""
    if (
        not isinstance(train, int)
        or isinstance(train, bool)
        or not isinstance(test, int)
        or isinstance(test, bool)
        or train < 1
        or test < 1
    ):
        raise ValueError("train and test must be positive integers.")
    ordered = pd.DatetimeIndex(pd.to_datetime(dates)).drop_duplicates().sort_values()
    output = []
    for start in range(0, len(ordered) - train - test + 1, test):
        development = ordered[start : start + train]
        future = ordered[start + train : start + train + test]
        output.append((development, future))
    return output

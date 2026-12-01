import numpy as np


def weakest_days(dates, rates):
    """For each column of rates, the date of its lowest value (the earliest if tied), as a list of text."""
    positions = np.argmin(rates, axis=0)  # the first row holding each column's minimum
    return np.array(dates)[positions].tolist()

import numpy as np


def median_survival(years, closed):
    """First event time at which the Kaplan-Meier survival is 0.5 or less."""
    years = np.asarray(years, dtype=float)
    closed = np.asarray(closed).astype(bool)
    survival = 1.0
    for t in np.unique(years[closed]):
        survival *= 1 - ((years == t) & closed).sum() / (years >= t).sum()
        if survival <= 0.5:
            return float(t)
    return float("inf")


years = [1.5, 2.0, 2.0, 3.5, 4.0, 4.5, 5.0, 6.0, 6.5, 7.0, 8.0, 8.5, 9.0, 10.0, 11.0, 12.0]
closed = [1, 0, 1, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 0, 1, 0]
print(f"Kaplan-Meier median life: {median_survival(years, closed)} years")

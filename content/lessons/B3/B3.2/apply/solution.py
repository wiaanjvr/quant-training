import pandas as pd

prices = pd.read_csv("prices.csv", parse_dates=["date"])
OKAFOR = ["ELB", "FEL", "VRC", "PNF", "WRH"]


def conditional_matrix(bad):
    """Row a, column b: P(b bad | a bad), as a frequency over the days on which a was bad.

    A holding with no bad days has nothing to condition on, and its row is NaN.
    """
    rows = {a: bad[bad[a]].mean() for a in bad.columns}
    return pd.DataFrame(rows).T.loc[bad.columns, bad.columns].astype(float)


def lift_matrix(bad):
    """Each conditional probability divided by the unconditional probability of the column's event."""
    return conditional_matrix(bad) / bad.mean()


def strongest_pair(bad):
    """The two different holdings with the highest lift, in column order."""
    lifts = lift_matrix(bad)
    names = list(bad.columns)
    best, pair = None, None
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if best is None or lifts.loc[a, b] > best:
                best, pair = lifts.loc[a, b], (a, b)
    return pair


closes = prices.pivot(index="date", columns="ticker", values="close").sort_index()[OKAFOR]
bad = closes.pct_change().iloc[1:] <= -0.02
print("Bad days:", bad.sum().to_dict())
print("P(column bad | row bad):")
print(conditional_matrix(bad).round(3))
print("Lift:")
print(lift_matrix(bad).round(2))
a, b = strongest_pair(bad)
print(f"Furthest from independence: {a} and {b}, lift {lift_matrix(bad).loc[a, b]:.2f}")

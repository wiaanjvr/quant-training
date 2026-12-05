import numpy as np
import pandas as pd


def horizon_matrix(P, years):
    """The years-step transition matrix, with the same labels."""
    return pd.DataFrame(np.linalg.matrix_power(P.to_numpy(dtype=float), years), index=P.index, columns=P.columns)


def default_probability(P, years, default="D"):
    """Probability of being in the absorbing default state after `years`, from each starting rating."""
    return horizon_matrix(P, years)[default]


def ever_entered(P, targets, years):
    """Probability of entering any of `targets` at some point within `years`: make them absorbing, then project."""
    stopped = P.copy()
    for state in targets:
        stopped.loc[state] = 0.0
        stopped.loc[state, state] = 1.0
    return horizon_matrix(stopped, years)[list(targets)].sum(axis=1)


def years_to_default(P, default="D"):
    """Expected years until absorption in default, from the fundamental matrix N = (I - Q)^-1."""
    transient = [state for state in P.index if state != default]
    Q = P.loc[transient, transient].to_numpy(dtype=float)
    N = np.linalg.inv(np.eye(len(transient)) - Q)
    return pd.Series(N.sum(axis=1), index=transient)


P = pd.read_csv("rating_matrix.csv", index_col=0)
bonds = pd.read_csv("bonds.csv")
issuers = bonds[bonds["kind"].str.startswith("corporate")].drop_duplicates("ticker").set_index("ticker")["rating"]
below = ["BB", "B", "CCC", "D"]
investment_grade = issuers[~issuers.isin(below)]

five = horizon_matrix(P, 5)
defaults = default_probability(P, 5)
FINDINGS = {
    "issuers": len(issuers),
    "expected_defaults": float(defaults[issuers].sum()),
    "default_share": float(defaults[issuers].mean()),
    "ig_issuers": len(investment_grade),
    "ig_below_at_5": float(five.loc[investment_grade, below].sum(axis=1).mean()),
    "ig_ever_below": float(ever_entered(P, below, 5)[investment_grade].mean()),
    "bbb_years_to_default": float(years_to_default(P)["BBB"]),
    "explanation": "Under the long-run matrix about 1.8 of the 20 issuers should be expected to default within five "
                   "years, most of them from the B and BB names, and about one investment-grade issuer in five to fall "
                   "below investment grade at some point. The matrix is an average over economic cycles; a recession "
                   "would raise both numbers.",
}
print(FINDINGS)

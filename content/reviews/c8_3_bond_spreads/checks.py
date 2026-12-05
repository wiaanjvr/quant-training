import numpy as np
import pandas as pd

from qcheck import check, expect, short


def reference(bonds):
    out = pd.Series(np.nan, index=bonds.index)
    for _, g in bonds.groupby(["date", "rating"]):
        if len(g) >= 3:
            x = g["spread_bp"].to_numpy(float)
            out.loc[g.index] = (x - x.mean()) / x.std(ddof=1)
    return out


def sample():
    rng = np.random.default_rng(20261215)
    rows = []
    for d in pd.to_datetime(["2026-08-31", "2026-09-30"]):
        for rating, base, n in (("AA", 70, 5), ("A", 110, 6), ("BBB", 180, 7), ("BB", 400, 2)):
            rows += [(d, rating, round(float(base + rng.normal(0, 20)), 1)) for _ in range(n)]
    df = pd.DataFrame(rows, columns=["date", "rating", "spread_bp"]).sample(frac=1.0, random_state=2)
    df.index = range(70, 70 + len(df))
    return df


def agree(s, bonds, label):
    got = s.call("spread_score", bonds)
    expect.true(isinstance(got, pd.Series) and list(got.index) == list(bonds.index),
                f"`spread_score({label})` should return a Series with the same index as the bonds, but it returned {short(got)}.")
    ref = reference(bonds)
    ok = np.isclose(got.to_numpy(float), ref.to_numpy(float), rtol=1e-9, equal_nan=True)
    expect.true(ok.all(), f"`spread_score({label})` differs from the within-rating z-score on {int((~ok).sum())} bond(s).")


@check("Each bond against its own rating and date", concept="qr.cross_sectional_standardisation",
       feedback="Group by date and rating; subtract the group mean and divide by the group's sample standard deviation.")
def scores(s):
    agree(s, sample(), "a shuffled list of bonds")


@check("Too few bonds to compare", category="edge", concept="qr.cross_sectional_standardisation",
       feedback="A rating with fewer than three bonds on a date gets NaN.")
def small(s):
    bonds = sample()
    got = s.call("spread_score", bonds)
    expect.true(got[bonds["rating"] == "BB"].isna().all(), "The two BB bonds on each date should get NaN.")


@check("The bonds are not changed", category="quality", concept="qr.cross_sectional_standardisation",
       feedback="Compute on the groups; never add a column to the caller's DataFrame.")
def no_mutation(s):
    s.expect_no_mutation("spread_score", sample())

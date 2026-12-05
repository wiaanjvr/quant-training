import numpy as np
import pandas as pd

from qcheck import check, expect, short


def make(seed):
    rng = np.random.default_rng(seed)
    months = pd.date_range("2025-10-31", periods=12, freq="ME")
    t = pd.DataFrame({"month": np.repeat(months, 40), "rating": rng.integers(1, 6, 480)})
    t["next_return"] = 0.002 * t["rating"] + rng.normal(0.005, 0.06, 480)
    return t.sample(frac=1.0, random_state=seed)


def ref(table):
    ics = [np.corrcoef(g["rating"].rank(), g["next_return"].rank())[0, 1] for _, g in table.groupby("month")]
    ics = np.array(ics)
    return ics.mean(), ics.mean() / ics.std(ddof=1) * np.sqrt(len(ics))


def agree(s, table, label):
    got = s.call("rating_ic", table)
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`rating_ic({label})` should return a tuple (mean_ic, t), but it returned {short(got)}.")
    mean, t = ref(table)
    expect.close(got[0], mean, kind="numerical", what=f"rating_ic({label})[0]")
    expect.close(got[1], t, kind="numerical", what=f"rating_ic({label})[1]")


@check("The broker's year of ratings", concept="qr.information_coefficient",
       feedback="One Spearman correlation per month, across shares; then the mean of the twelve and its t with ddof=1.")
def year(s):
    agree(s, make(20261219), "table")


@check("Rows in any order, ties in the ratings", category="edge", concept="qr.information_coefficient",
       feedback="Ratings take five values, so ties are everywhere: Spearman's correlation uses average ranks, and the "
       "months are found by grouping, not by row position.")
def shuffled(s):
    agree(s, make(20261220), "another shuffled table")


@check("The table is not changed", category="quality", concept="qr.information_coefficient",
       feedback="Group and correlate without adding columns to the caller's table.")
def no_mutation(s):
    s.expect_no_mutation("rating_ic", make(20261221))

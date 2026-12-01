import math

import numpy as np
import pandas as pd
from qcheck import CheckFailed, check, expect, short


def quantile(values, q):
    ordered = sorted(values)
    position = q * (len(ordered) - 1)
    low = math.floor(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def expected(clients):
    """Plain-Python reference: {client_id: z or NaN}."""
    rows = [(cid, row["risk_profile"], float(row["one_year_return"])) for cid, row in clients.iterrows()]
    defined = [r for _, _, r in rows if not math.isnan(r)]
    low, high = quantile(defined, 0.05), quantile(defined, 0.95)
    groups = {}
    for _, profile, r in rows:
        if not math.isnan(r):
            groups.setdefault(profile, []).append(min(max(r, low), high))
    result = {}
    for cid, profile, r in rows:
        values = groups.get(profile, [])
        if math.isnan(r) or len(values) < 2 or min(values) == max(values):
            result[cid] = float("nan")
            continue
        mean = sum(values) / len(values)
        spread = math.sqrt(sum((v - mean) ** 2 for v in values) / (len(values) - 1))
        result[cid] = (min(max(r, low), high) - mean) / spread
    return result


def book(rows):
    frame = pd.DataFrame(rows, columns=["client_id", "risk_profile", "one_year_return"]).set_index("client_id")
    return frame


def compare(s, clients):
    result = s.call("profile_zscores", clients)
    expect.true(isinstance(result, pd.Series), f"`profile_zscores(clients)` should return a Series, but it returned {short(result)}.")
    expect.equal(result.name, "z", what="profile_zscores(clients).name")
    expect.equal(list(result.index), list(clients.index), what="the index of profile_zscores(clients)")
    for cid, wanted in expected(clients).items():
        actual = float(result[cid])
        label = f"profile_zscores(clients)[{cid!r}]"
        if math.isnan(wanted):
            expect.true(math.isnan(actual), f"`{label}` should be NaN, but it is {actual!r}.")
        else:
            expect.close(actual, wanted, tol=1e-9, what=label)


def twenty_one():
    rows = []
    for i in range(21):
        profile = ["cautious", "balanced", "adventurous"][i % 3]
        rows.append((f"C{i:03d}", profile, round(0.01 * i - 0.05, 4)))
    rows[20] = ("C020", "balanced", 0.85)  # a private-company sale
    return book(rows)


@check(
    "Each client is measured against their own risk profile, after the extremes are clipped",
    concept="ds.winsorisation",
    feedback="Clip at the 5th and 95th percentiles of every client's return first, then standardise within "
    "each risk profile using that profile's mean and sample standard deviation.",
)
def profiles(s):
    compare(s, twenty_one())


@check(
    "A missing return stays missing; a profile with no spread gives NaN",
    category="edge",
    concept="ds.pandas_groupby",
    feedback="pandas' quantile, mean and std skip NaN, so leave it unfilled. A profile with one return has "
    "an undefined standard deviation, and one whose returns are all equal has a standard deviation of zero, "
    "which can turn (x - mean) / 0 into an infinity: keep the z-score only where the spread is above zero.",
)
def gaps(s):
    clients = book(
        [
            ("C101", "cautious", 0.031), ("C102", "cautious", np.nan), ("C103", "cautious", 0.044),
            ("C104", "cautious", 0.019), ("C105", "balanced", 0.1), ("C106", "balanced", 0.1),
            ("C107", "balanced", 0.1), ("C108", "adventurous", 0.12), ("C109", "income", np.nan),
            ("C110", "income", 0.052),
        ]
    )
    result = s.call("profile_zscores", clients)
    expect.true(isinstance(result, pd.Series), "`profile_zscores(clients)` should return a Series.")
    expect.true(not np.isinf(result.to_numpy(dtype=float)).any(), "The result contains an infinity.")
    compare(s, clients)


@check(
    "The clients table is left as it was",
    category="quality",
    concept="ds.pandas_groupby",
    feedback="Work on the returns as a new Series: filling, clipping or assigning into `clients` changes "
    "Camille's table for everyone who reads it next.",
)
def untouched(s):
    clients = twenty_one()
    clients.loc["C004", "one_year_return"] = np.nan
    s.expect_no_mutation("profile_zscores", clients)

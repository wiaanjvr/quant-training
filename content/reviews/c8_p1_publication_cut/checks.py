import pandas as pd

from qcheck import check, expect


def rows():
    return pd.DataFrame(
        {
            "company_id": [1, 1, 1, 2, 2, 3, 4],
            "effective_on": pd.to_datetime(
                [
                    "2024-12-31",
                    "2025-12-31",
                    "2025-12-31",
                    "2024-06-30",
                    "2025-06-30",
                    "2023-01-31",
                    "2025-01-31",
                ]
            ),
            "published_on": pd.to_datetime(
                [
                    "2025-02-10",
                    "2026-02-09",
                    "2026-03-01",
                    "2024-08-01",
                    "2025-08-01",
                    "2026-01-01",
                    "2025-03-31",
                ]
            ),
            "founder_stake": [0.20, 0.30, 0.28, 0.12, 0.09, 0.44, 0.05],
        }
    ).sample(frac=1.0, random_state=31)


def reference(frame, as_of):
    known = frame[frame["published_on"] <= pd.to_datetime(as_of)]
    latest = (
        known.sort_values(["effective_on", "published_on"])
        .groupby("company_id")
        .tail(1)
    )
    return latest.set_index("company_id")["founder_stake"].sort_index()


@check(
    "A 2026-02-15 cut ignores March's publication",
    concept="qr.point_in_time_universe",
    feedback="Keep rows published no later than the as-of date before choosing the latest effective state.",
)
def cut(s):
    got = s.call("stake_in_force", rows(), pd.Timestamp("2026-02-15"))
    pd.testing.assert_series_equal(got, reference(rows(), pd.Timestamp("2026-02-15")))


@check(
    "A later publication wins an effective-date tie",
    category="edge",
    concept="qr.point_in_time_universe",
    feedback="When effective_on ties, use later published_on as the final sort key before taking the last row.",
)
def tie(s):
    got = s.call("stake_in_force", rows(), pd.Timestamp("2026-04-01"))
    expect.close(got.loc[1], 0.28, kind="rate", what="stake_in_force(...)[1]")


@check(
    "Companies with no known row are absent, not zero",
    category="edge",
    concept="qr.point_in_time_universe",
    feedback="Filter publication first and return only companies that have a known row by as_of.",
)
def unknown(s):
    got = s.call("stake_in_force", rows(), pd.Timestamp("2024-01-15"))
    expect.true(
        list(got.index) == [],
        "On this date none of the supplied publication rows was known yet.",
    )


@check(
    "The founder file is not changed",
    category="quality",
    concept="qr.point_in_time_universe",
    feedback="Sort and index a copy of the known rows; do not sort the caller's table in place.",
)
def mutation(s):
    s.expect_no_mutation(
        "stake_in_force", rows().copy(), pd.Timestamp("2026-04-01")
    )


@check(
    "Hidden check: another as-of date keeps the sorted Series contract",
    hidden=True,
    category="correctness",
    concept="qr.point_in_time_universe",
    feedback="A hidden check changes the cut date. Return the same point-in-time rule as a Series sorted by company_id.",
)
def other_date(s):
    got = s.call("stake_in_force", rows().sample(frac=1.0, random_state=32), "2025-08-15")
    pd.testing.assert_series_equal(got, reference(rows(), "2025-08-15"))

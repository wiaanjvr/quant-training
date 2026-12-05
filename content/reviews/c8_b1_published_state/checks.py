import pandas as pd

from qcheck import check, expect, short


PANEL = pd.DataFrame(
    {
        "date": pd.to_datetime(["2025-03-31"] * 3 + ["2025-04-30"] * 3),
        "company_id": [1, 2, 3, 1, 2, 3],
    }
)
FACTS = pd.DataFrame(
    {
        "company_id": [1, 1, 2, 2, 3],
        "effective_on": pd.to_datetime(
            ["2023-12-31", "2024-12-31", "2023-12-31", "2024-12-31", "2025-12-31"]
        ),
        "published_on": pd.to_datetime(
            ["2024-04-02", "2025-04-03", "2024-04-02", "2025-03-20", "2025-06-01"]
        ),
        "founder_stake": [0.20, 0.25, 0.10, 0.15, 0.30],
    }
)


@check(
    "The publication cut is respected",
    concept="sql.point_in_time",
    feedback="For each date, remove facts published after the date before selecting the latest effective state.",
)
def cutoff(s):
    got = s.call("published_state", PANEL, FACTS)
    wanted = [0.20, 0.15, None, 0.25, 0.15, None]
    expect.true(
        isinstance(got, pd.DataFrame)
        and list(got.columns) == ["date", "company_id", "founder_stake"],
        f"Return date, company_id and founder_stake; got {short(got)}.",
    )
    for actual, expected in zip(got["founder_stake"], wanted):
        if expected is None:
            expect.true(pd.isna(actual), "A fact published after the panel date must be NaN.")
        else:
            expect.close(float(actual), expected, tol=1e-12)


@check(
    "Publication ties use the later effective state",
    category="edge",
    concept="qr.look_ahead_bias",
    feedback="If two states were published together, the latest effective date is the one in force, not the first row in the file.",
)
def ties(s):
    facts = pd.DataFrame(
        {
            "company_id": [1, 1],
            "effective_on": pd.to_datetime(["2023-12-31", "2024-12-31"]),
            "published_on": pd.to_datetime(["2025-04-05", "2025-04-05"]),
            "founder_stake": [0.2, 0.3],
        }
    )
    got = s.call("published_state", PANEL.iloc[[0]].copy(), facts)
    expect.true(len(got) == 1 and pd.isna(got.iloc[0]["founder_stake"]), "The panel predates publication.")
    later = PANEL.iloc[[0]].assign(date=pd.Timestamp("2025-04-30"))
    got = s.call("published_state", later, facts)
    expect.close(got.iloc[0]["founder_stake"], 0.3, tol=1e-12)


@check(
    "Unknown states remain explicit NaN values",
    category="edge",
    concept="qr.look_ahead_bias",
    feedback="No published fact is missing information, not a known zero stake. Preserve the panel row with NaN.",
)
def unknown(s):
    got = s.call("published_state", PANEL, FACTS)
    expect.true(
        pd.isna(got.loc[got["company_id"] == 3, "founder_stake"]).all(),
        "Company 3's later fact must remain NaN on both dates.",
    )


@check(
    "Input tables are not changed",
    category="quality",
    concept="sql.point_in_time",
    feedback="Sort copies and create the output from new columns, never in place on the caller's tables.",
)
def unchanged(s):
    s.expect_no_mutation("published_state", PANEL.copy(), FACTS.copy())


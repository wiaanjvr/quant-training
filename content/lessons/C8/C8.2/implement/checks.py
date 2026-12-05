import numpy as np
import pandas as pd

from qcheck import check, expect, short

PANEL = pd.read_parquet("research_panel.parquet")
FOUNDERS = pd.read_csv("founders.csv", parse_dates=["effective_on", "published_on"])
COLS = ["founder_ceo", "founder_stake"]


def reference(panel, founders, on):
    """A loop over dates: rows known by the date (by `on`), the latest effective_on per company, then a merge."""
    parts = []
    for d in pd.unique(panel["date"]):
        known = founders[founders[on] <= d].sort_values(["effective_on", "published_on"]).groupby("company_id").tail(1)
        parts.append(known.assign(date=d)[["date", "company_id"] + COLS])
    state = pd.concat(parts) if parts else pd.DataFrame(columns=["date", "company_id"] + COLS)
    out = panel[["date", "company_id"]].reset_index(drop=True).merge(state, on=["date", "company_id"], how="left")
    out.index = panel.index
    return out[COLS]


PUB = reference(PANEL, FOUNDERS, "published_on")
EFF = reference(PANEL, FOUNDERS, "effective_on")


def result(s, panel, founders, label, **kwargs):
    got = s.call("founder_state", panel, founders, **kwargs)
    expect.true(isinstance(got, pd.DataFrame), f"`founder_state({label})` should return a DataFrame, but it returned {short(got)}.")
    missing = [c for c in list(panel.columns) + COLS if c not in got.columns]
    expect.true(not missing, f"`founder_state({label})` is missing the column(s) {', '.join(missing)}.")
    expect.true(len(got) == len(panel) and list(got.index) == list(panel.index),
                f"`founder_state({label})` should return one row per panel row, with the panel's index in the panel's order.")
    return got


def same(got, ref, label):
    for column in COLS:
        a, b = got[column].to_numpy(float), ref[column].to_numpy(float)
        bad = ~((a == b) | (np.isnan(a) & np.isnan(b)))
        if bad.any():
            i = int(np.argmax(bad))
            expect.true(False, f"`founder_state({label})[{column!r}]` differs on {int(bad.sum())} row(s); the first is "
                        f"row {i} (date {pd.Timestamp(got['date'].iloc[i]).date()}, company {int(got['company_id'].iloc[i])}): "
                        f"{a[i]} where the founder row in force gives {b[i]}.")


@check("Point in time: the row in force on every panel date", concept="qr.look_ahead_bias",
       feedback="Among a company's rows published on or before the date, take the one with the latest effective_on. A "
       "company with nothing published yet is NaN.")
def point_in_time(s):
    same(result(s, PANEL, FOUNDERS, "panel, founders"), PUB, "panel, founders")


@check("Year-end dating reproduces the trap", concept="qr.look_ahead_bias",
       feedback="With dated_by=\"effective_on\", the latest row that had become true by the date, whether or not it was "
       "published.")
def year_end(s):
    same(result(s, PANEL, FOUNDERS, 'panel, founders, dated_by="effective_on"', dated_by="effective_on"), EFF,
         'panel, founders, dated_by="effective_on"')


@check("The panel comes back whole: same rows, order, index and columns", concept="qr.point_in_time_universe",
       feedback="Add two columns to a copy of the panel; never drop companies without founder data, reorder rows or "
       "change the panel's own columns.")
def whole_panel(s):
    got = result(s, PANEL, FOUNDERS, "panel, founders")
    expect.true(got["date"].reset_index(drop=True).equals(PANEL["date"].reset_index(drop=True)),
                "`founder_state(panel, founders)['date']` should be the panel's own dates, in the panel's order.")
    expect.true(np.array_equal(got["company_id"].to_numpy(), PANEL["company_id"].to_numpy()),
                "`founder_state(panel, founders)['company_id']` should be the panel's own companies, in the panel's order.")
    expect.true(np.allclose(got["next_return"].to_numpy(float), PANEL["next_return"].to_numpy(float), equal_nan=True),
                "`founder_state(panel, founders)['next_return']` should be the panel's own column, unchanged.")


@check("No look-ahead: cut the history at a date and nothing reported for it changes", concept="qr.look_ahead_bias",
       feedback="The auditor cuts the founder rows by published_on at probe dates. A value that changes means it used a "
       "row published after the date it was reported for.")
def auditor(s):
    numeric = PANEL[["date", "company_id", "next_return"]].copy()
    s.expect_no_lookahead("founder_state", numeric, FOUNDERS, date_column="date", cut={0: "published_on"})


@check("Nothing passed in is changed", category="quality", concept="ds.pandas_merge",
       feedback="Sort and join copies; never sort the caller's panel or founders in place or add columns to them.")
def no_mutation(s):
    s.expect_no_mutation("founder_state", PANEL.head(5000).copy(), FOUNDERS.copy())


@check("The three figures are printed", concept="qr.point_in_time_universe",
       feedback="Print the founder-led share and the number of family companies on 28 June 2024 (point in time), and the "
       "number of panel rows whose founder columns differ between the datings.")
def printed(s):
    day = PUB[PANEL["date"] == "2024-06-28"]
    share = day["founder_ceo"].mean()
    family = int((day["founder_stake"] > 0).sum())
    differ = int(((PUB.fillna(-1) != EFF.fillna(-1)).any(axis=1)).sum())
    out = s.stdout.replace(",", "")
    expect.true(f"{share:.3f}" in out or f"{100 * share:.1f}" in out, f"The output should state the founder-led share, {share:.3f}.")
    expect.true(str(family) in out, f"The output should state the number of family companies, {family}.")
    expect.true(str(differ) in out, f"The output should state how many company-months differ, {differ}.")


def tiny():
    """Two companies: a step down and a year-end stake published the same day; a date equal to a publication date; a
    company with nothing published at the first date. Rows shuffled, panel unsorted with its own index."""
    d = pd.to_datetime
    founders = pd.DataFrame({
        "company_id": [5, 5, 5, 9, 5, 9],
        "effective_on": d(["2022-12-31", "2023-05-02", "2021-01-15", "2023-12-31", "2023-12-31", "2022-03-01"]),
        "published_on": d(["2023-03-03", "2024-03-04", "2021-01-15", "2024-02-29", "2024-03-04", "2022-03-01"]),
        "founder_ceo": [1, 0, 1, 0, 0, 1],
        "founder_stake": [0.30, 0.30, 0.35, 0.05, 0.36, 0.08],
    })
    panel = pd.DataFrame({"date": d(["2024-03-04", "2022-02-28", "2024-02-29", "2023-06-30", "2024-03-04", "2022-03-31"]),
                          "company_id": [5, 9, 9, 5, 9, 9], "next_return": [0.01, -0.02, 0.03, 0.0, 0.02, 0.01]},
                         index=[40, 11, 7, 23, 5, 31])
    return panel, founders


@check("Hidden check", hidden=True, category="edge", concept="qr.look_ahead_bias",
       feedback="A hidden check uses a few hand-built rows: a step down and a year-end stake published on the same day "
       "(the later state wins), a date equal to a publication date (published on or before counts), a company with "
       "nothing published yet (NaN), founder rows out of order and a panel with its own unsorted index.")
def hand_built(s):
    panel, founders = tiny()
    same(result(s, panel, founders, "a hand-built panel, founders"), reference(panel, founders, "published_on"),
         "a hand-built panel, founders")


@check("Hidden check", hidden=True, category="edge", concept="qr.look_ahead_bias",
       feedback="A hidden check uses year-end dating on hand-built rows: the latest row that had become true by each "
       "date, published or not, with the latest effective_on winning.")
def hand_built_effective(s):
    panel, founders = tiny()
    same(result(s, panel, founders, 'a hand-built panel, founders, dated_by="effective_on"', dated_by="effective_on"),
         reference(panel, founders, "effective_on"), 'a hand-built panel, founders, dated_by="effective_on"')

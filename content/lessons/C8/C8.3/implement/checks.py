import numpy as np
import pandas as pd

from qcheck import check, expect, short

PANEL = pd.read_parquet("founder_panel.parquet")


def reference(panel):
    """Date by date and sector by sector, with numpy: percentiles by np.percentile (linear), ddof=1."""
    rows = []
    fam = panel[panel["founder_stake"] > 0]
    for d, day in fam.groupby("date"):
        lo, hi = np.percentile(day["founder_stake"], [1, 99])
        w = day["founder_stake"].clip(lo, hi)
        for _, idx in day.groupby("sector").groups.items():
            if len(idx) < 5:
                continue
            x = w.loc[idx].to_numpy(float)
            z = (x - x.mean()) / x.std(ddof=1)
            rows += list(zip([d] * len(idx), day.loc[idx, "company_id"], z))
    out = pd.DataFrame(rows, columns=["date", "company_id", "score"])
    return out.sort_values(["date", "company_id"]).reset_index(drop=True)


REF = reference(PANEL)


def frame(s, panel, label):
    got = s.call("founder_score", panel)
    expect.true(isinstance(got, pd.DataFrame), f"`founder_score({label})` should return a DataFrame, but it returned {short(got)}.")
    missing = [c for c in ("date", "company_id", "score") if c not in got.columns]
    expect.true(not missing, f"`founder_score({label})` has no column {', '.join(missing)}.")
    return got


def agree(s, panel, label):
    got, ref = frame(s, panel, label), reference(panel)
    expect.equal(len(got), len(ref), what=f"len(founder_score({label}))")
    keys = got[["date", "company_id"]].reset_index(drop=True)
    expect.true(keys.equals(ref[["date", "company_id"]].astype(keys.dtypes.to_dict()).reset_index(drop=True)),
                f"`founder_score({label})` should hold the scored companies sorted by date and then company_id, with a fresh "
                "index; its rows are not the expected companies in that order.")
    a, b = got["score"].to_numpy(float), ref["score"].to_numpy(float)
    bad = ~np.isclose(a, b, rtol=1e-9, atol=1e-12)
    if bad.any():
        i = int(np.argmax(bad))
        expect.true(False, f"`founder_score({label})['score']` differs on {int(bad.sum())} row(s); the first is "
                    f"{pd.Timestamp(got['date'].iloc[i]).date()}, company {int(got['company_id'].iloc[i])}: {a[i]:.6f} "
                    f"where the definition gives {b[i]:.6f}.")


@check("The founder score on every date", concept="qr.cross_sectional_standardisation",
       feedback="Family companies only; winsorise at each date's 1st and 99th percentiles; z-score within each date and "
       "sector with ddof=1; no score in a sector with fewer than five family companies that date.")
def scores(s):
    agree(s, PANEL, "panel")


@check("Only family companies, only scored rows, in order", concept="qr.signal_construction",
       feedback="A stake of zero or NaN is not a family company and gets no row; rows without a score are dropped; sort by "
       "date then company_id and reset the index.")
def shape(s):
    got = frame(s, PANEL, "panel")
    expect.true(got["score"].notna().all(), "`founder_score(panel)` should contain only scored rows: no NaN scores.")
    expect.true(list(got.index) == list(range(len(got))), "`founder_score(panel)` should have a fresh index 0, 1, 2, ...")


@check("No look-ahead: a date's scores never change when later months are added", concept="qr.look_ahead_bias",
       feedback="The auditor cuts the panel at probe dates. A score that moves used a statistic of later dates: "
       "percentiles, means or standard deviations computed over the whole history instead of one date.")
def auditor(s):
    s.expect_no_lookahead("founder_score", PANEL[["date", "company_id", "sector", "founder_stake"]].copy(), date_column="date")


@check("Nothing passed in is changed", category="quality", concept="ds.pandas_groupby",
       feedback="Work on a filtered copy; never add columns to the caller's panel.")
def no_mutation(s):
    s.expect_no_mutation("founder_score", PANEL.head(6000).copy())


@check("The two figures for 28 June 2024 are printed", concept="qr.signal_construction",
       feedback="Print how many companies are scored on 28 June 2024 and the ticker of the highest score.")
def printed(s):
    day = REF[REF["date"] == "2024-06-28"]
    best = PANEL.loc[PANEL["company_id"] == day.loc[day["score"].idxmax(), "company_id"], "ticker"].iloc[0]
    expect.true(str(len(day)) in s.stdout, f"The output should state the number scored, {len(day)}.")
    expect.true(best in s.stdout, f"The output should name the company with the highest score, {best}.")


def hand_built():
    """Two dates; one extreme stake; a sector of exactly 5 and one of 4; zero and NaN stakes; shuffled, own index."""
    rng = np.random.default_rng(20261212)
    rows = []
    for d in pd.to_datetime(["2023-01-31", "2023-02-28"]):
        for sector, n in (("Alpha", 30), ("Beta", 5), ("Gamma", 4)):
            for k in range(n):
                rows.append((d, 100 * len(rows) % 977 + k, sector, round(float(rng.uniform(0.01, 0.4)), 4)))
    df = pd.DataFrame(rows, columns=["date", "company_id", "sector", "founder_stake"])
    df["company_id"] = range(5000, 5000 + len(df))
    df.loc[3, "founder_stake"] = 0.95
    df.loc[[4, 40], "founder_stake"] = 0.0
    df.loc[[5, 41], "founder_stake"] = np.nan
    df = df.sample(frac=1.0, random_state=11)
    df.index = range(300, 300 + len(df))
    return df


@check("Hidden check", hidden=True, category="edge", concept="qr.cross_sectional_standardisation",
       feedback="A hidden check uses a small shuffled panel: an extreme stake (winsorise it on its own date), a sector with "
       "exactly five family companies (scored) and one with four (not scored), zero and missing stakes (not family companies).")
def edges(s):
    agree(s, hand_built(), "a small hand-built panel")


@check("Hidden check", hidden=True, category="correctness", concept="ds.winsorisation",
       feedback="A hidden check scores a few months on their own: the result for each date must depend only on that date's "
       "companies, so scoring three months gives the same values as scoring them inside the full panel.")
def subset(s):
    part = PANEL[PANEL["date"].isin(pd.to_datetime(["2021-05-31", "2023-11-30", "2026-09-30"]))]
    agree(s, part.sample(frac=1.0, random_state=5), "three months of the panel, shuffled")

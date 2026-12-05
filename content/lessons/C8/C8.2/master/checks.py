import numpy as np
import pandas as pd

from qcheck import check, expect, short

DATA = pd.read_parquet("dev_dataset.parquet")
PANEL = pd.read_parquet("research_panel.parquet")
FOUNDERS = pd.read_csv("founders.csv", parse_dates=["effective_on", "published_on"])
KEY = ["date", "company_id"]
FIELDS = {"missing_rows": "number", "missing_companies": "number", "extra_rows": "number", "wrong_founder_rows": "number",
          "wrong_returns": "number", "dev_spread": "number", "dev_spread_t": "number", "repaired_spread": "number",
          "repaired_spread_t": "number", "usable": "bool", "explanation": "text"}
COUNTS = ["missing_rows", "missing_companies", "extra_rows", "wrong_founder_rows", "wrong_returns"]


def pit(panel):
    parts = []
    for d in sorted(panel["date"].unique()):
        known = FOUNDERS[FOUNDERS["published_on"] <= d].sort_values(["effective_on", "published_on"]).groupby("company_id").tail(1)
        parts.append(known.assign(date=d)[KEY + ["founder_ceo", "founder_stake"]])
    return panel[KEY + ["next_return"]].merge(pd.concat(parts), on=KEY, how="left")


def reference_audit(dataset, panel):
    """Sets of pairs, then a dictionary lookup row by row for the shared ones."""
    state = pit(panel).set_index(KEY)
    data = dataset.set_index(KEY)
    p, d = set(state.index), set(data.index)
    shared = sorted(p & d)
    s, x = state.loc[shared], data.loc[shared]

    def neq(a, b):
        a, b = a.to_numpy(float), b.to_numpy(float)
        return ~((a == b) | (np.isnan(a) & np.isnan(b)))

    return {"missing_rows": len(p - d), "missing_companies": len(set(panel["company_id"]) - set(dataset["company_id"])),
            "extra_rows": len(d - p),
            "wrong_founder_rows": int((neq(s["founder_ceo"], x["founder_ceo"]) | neq(s["founder_stake"], x["founder_stake"])).sum()),
            "wrong_returns": int((np.abs(s["next_return"].to_numpy() - x["next_return"].to_numpy()) > 1e-9).sum())}


def spread(frame):
    legs = frame[frame["founder_ceo"].notna()].groupby(["date", "founder_ceo"])["next_return"].mean().unstack().dropna()
    m = legs[1.0] - legs[0.0]
    return 12 * m.mean(), m.mean() / m.std(ddof=1) * np.sqrt(len(m))


DEV_COUNTS = reference_audit(DATA, PANEL)
DEV_SPREAD = spread(DATA)
REPAIRED = spread(pit(PANEL))


def counts(s, dataset, panel, label):
    got = s.call("audit", dataset, panel, FOUNDERS)
    expect.true(isinstance(got, dict) and all(k in got for k in COUNTS),
                f"`audit({label})` should return a dict with the keys {', '.join(COUNTS)}, but it returned {short(got)}.")
    return got


def planted(seed):
    """Six month ends of the point-in-time data with known problems planted, both tables shuffled."""
    rng = np.random.default_rng(seed)
    days = pd.to_datetime(["2021-05-31", "2022-06-30", "2023-02-28", "2024-03-28", "2025-01-31", "2026-03-31"])
    panel = PANEL[PANEL["date"].isin(days)].copy()
    good = pit(panel)[KEY + ["founder_ceo", "founder_stake", "next_return"]]
    gone = int(rng.choice(good["company_id"].unique()))
    data = good[good["company_id"] != gone].reset_index(drop=True)
    data = data.drop(index=rng.choice(len(data), 3, replace=False)).reset_index(drop=True)
    extra = data.sample(2, random_state=seed).assign(company_id=[987654, 987655])
    data = pd.concat([data, extra], ignore_index=True)
    rows = rng.choice(len(data) - 2, 9, replace=False)
    data.loc[rows[:4], "founder_stake"] = data.loc[rows[:4], "founder_stake"].fillna(0.0) + 0.05
    data.loc[rows[4:5], "founder_ceo"] = np.nan
    data.loc[rows[5:], "next_return"] = data.loc[rows[5:], "next_return"] + 0.01
    data = data.sample(frac=1.0, random_state=seed)
    data.index = rng.permutation(len(data)) + 500
    panel = panel.sample(frac=1.0, random_state=seed + 1)
    return data, panel


@check("audit: Dev's dataset", concept="qr.point_in_time_universe",
       feedback="Pairs in the panel and not the dataset are missing; pairs in the dataset and not the panel are extra; on "
       "the shared pairs, compare the founder columns with the point-in-time state and the returns with the panel's.")
def dev_audit(s):
    got = counts(s, DATA, PANEL, "dev_dataset, panel, founders")
    for key in COUNTS:
        expect.equal(int(got[key]), DEV_COUNTS[key], what=f'audit(dev_dataset, panel, founders)["{key}"]')


@check("FINDINGS: the five counts for Dev's dataset", concept="qr.survivorship_bias",
       feedback="Report the counts your audit found for Dev's dataset, under the same keys.")
def findings_counts(s):
    f = s.findings(FIELDS)
    for key in COUNTS:
        expect.equal(int(f[key]), DEV_COUNTS[key], what=f'FINDINGS["{key}"]')


@check("FINDINGS: the founder-led spread, Dev's and repaired", concept="qr.look_ahead_bias",
       feedback="Each month, founder-led mean return minus the others' mean (months with both groups), times 12 for the "
       "mean; t on the monthly spreads with ddof=1. Repaired means the firm's panel with the founder data point in time.")
def findings_spreads(s):
    f = s.findings(FIELDS)
    expect.close(f["dev_spread"], DEV_SPREAD[0], kind="numerical", what='FINDINGS["dev_spread"]')
    expect.close(f["dev_spread_t"], DEV_SPREAD[1], kind="numerical", what='FINDINGS["dev_spread_t"]')
    expect.close(f["repaired_spread"], REPAIRED[0], kind="numerical", what='FINDINGS["repaired_spread"]')
    expect.close(f["repaired_spread_t"], REPAIRED[1], kind="numerical", what='FINDINGS["repaired_spread_t"]')


@check("The verdict follows from the audit", concept="qr.point_in_time_universe",
       feedback="A dataset missing every delisted company and using unpublished facts cannot be used as it is, however "
       "tidy it looks.")
def verdict(s):
    f = s.findings(FIELDS)
    expect.true(not f["usable"], '`FINDINGS["usable"]`: the audit found missing companies and unpublished founder facts.')


@check("report.md: findings and limitations, with the figures", concept="qr.survivorship_bias",
       feedback="Your code must write report.md with sections headed Findings and Limitations (30 words each at least), "
       "stating the two spreads and the number of missing rows from the computed values.")
def report(s):
    s.report(["Findings", "Limitations"])
    s.expect_figures_reported({"Dev's spread": DEV_SPREAD[0], "the repaired spread": REPAIRED[0],
                               "the missing rows": DEV_COUNTS["missing_rows"]})


@check("Nothing passed in is changed", category="quality", concept="ds.pandas_merge",
       feedback="Merge and compare copies; never sort, re-index or add columns to the caller's tables.")
def no_mutation(s):
    data, panel = planted(20261209)
    s.expect_no_mutation("audit", data, panel, FOUNDERS.copy())


@check("Hidden check", hidden=True, category="correctness", concept="qr.look_ahead_bias",
       feedback="A hidden check plants every kind of problem in a small shuffled dataset: a company removed entirely, a few "
       "rows dropped, rows for companies not in the panel, altered stakes, a missing founder flag and altered returns. "
       "Each must be counted under its own key, and one kind must not hide another.")
def planted_problems(s):
    for seed in (20261210, 20261211):
        data, panel = planted(seed)
        got, ref = counts(s, data, panel, "a planted dataset, its panel, founders"), reference_audit(data, panel)
        for key in COUNTS:
            expect.equal(int(got[key]), ref[key], what=f'audit(a planted dataset, its panel, founders)["{key}"]')


@check("Hidden check", hidden=True, category="edge", concept="sql.quality_checks",
       feedback="A hidden check audits the firm's own point-in-time data against itself, shuffled, including a company whose "
       "founder data is not yet published (missing in both, which is a match): every count must be zero.")
def clean_audit(s):
    panel = PANEL[(PANEL["date"] >= "2025-06-30") | (PANEL["date"] <= "2021-06-30")]
    data = pit(panel)[KEY + ["founder_ceo", "founder_stake", "next_return"]].sample(frac=1.0, random_state=3)
    got = counts(s, data, panel.sample(frac=1.0, random_state=4), "the firm's own data, shuffled")
    for key in COUNTS:
        expect.equal(int(got[key]), 0, what=f'audit(the firm\'s own data, shuffled)["{key}"]')

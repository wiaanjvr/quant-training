import numpy as np
import pandas as pd

from qcheck import check, expect, short


PANEL = pd.read_csv("audit_panel.csv", parse_dates=["date", "return_date"])
FACTS = pd.read_csv("founder_facts.csv", parse_dates=["effective_on", "published_on"])
VENDOR = pd.read_csv("vendor_universe.csv")
FIELDS = {
    "active_company_months": "number",
    "missing_delisted_company_months": "number",
    "premature_fact_company_months": "number",
    "score_rows": "number",
    "universe_survivors_only": "bool",
    "audit_note": "text",
}


def reference_state(table, as_of, date_column):
    rows = table.loc[table[date_column] <= as_of].copy()
    rows = rows.sort_values(
        [date_column, "effective_on" if date_column == "published_on" else "published_on"],
        kind="stable",
    )
    if date_column == "published_on":
        rows = rows.sort_values(["company_id", "effective_on", "published_on"], kind="stable")
    else:
        rows = rows.sort_values(["company_id", "effective_on", "published_on"], kind="stable")
    return rows.drop_duplicates("company_id", keep="last").set_index("company_id")["founder_stake"]


def reference_score(panel=PANEL, facts=FACTS):
    rows = []
    for date in sorted(panel["date"].unique()):
        block = panel.loc[panel["date"] == date].sort_values("company_id")
        state = reference_state(facts, date, "published_on")
        joined = block.merge(
            state.rename("stake").reset_index(), on="company_id", how="left"
        )
        joined = joined.loc[joined["stake"].fillna(0.0) > 0].copy()
        low, high = joined["stake"].quantile([0.01, 0.99])
        joined["w"] = joined["stake"].clip(low, high)
        by = joined.groupby("sector")["w"]
        joined["score"] = ((joined["w"] - by.transform("mean")) / by.transform("std")).where(
            by.transform("size") >= 5
        )
        rows.append(joined[["date", "company_id", "score"]])
    return pd.concat(rows, ignore_index=True).sort_values(
        ["date", "company_id"], kind="stable"
    ).reset_index(drop=True)


def assert_score(actual, wanted, label):
    expect.true(
        isinstance(actual, pd.DataFrame)
        and list(actual.columns) == ["date", "company_id", "score"],
        f"`{label}` must return exactly date, company_id and score; returned {short(actual)}.",
    )
    expect.equal(len(actual), len(wanted), what=f"len({label})")
    expect.true(
        list(actual.itertuples(index=False, name=None))[:0] == [],
        "",
    )
    left = actual.sort_values(["date", "company_id"]).reset_index(drop=True)
    expect.true(left["date"].equals(wanted["date"]), f"`{label}` has unsorted or changed dates.")
    np.testing.assert_array_equal(left["company_id"], wanted["company_id"])
    np.testing.assert_allclose(left["score"], wanted["score"], rtol=1e-10, atol=1e-12, equal_nan=True)


@check(
    "The published point-in-time signal is exact",
    concept="sql.point_in_time",
    feedback="Select rows published by the formation date, then keep the latest effective state and break ties with publication date.",
)
def exact_signal(s):
    assert_score(
        s.call("point_in_time_score", PANEL, FACTS),
        reference_score(),
        "point_in_time_score(panel, facts)",
    )


@check(
    "A later row never changes an earlier signal",
    concept="qr.look_ahead_bias",
    feedback="Cut both dated inputs at each probe date and recompute only from those rows; the panel's future return must never enter the score.",
)
def no_lookahead(s):
    s.expect_no_lookahead(
        "point_in_time_score",
        PANEL,
        FACTS,
        probes=5,
        cut={0: "published_on"},
        date_column="date",
    )


@check(
    "The date's family universe is winsorised and standardised within sector",
    category="numerical",
    concept="qr.cross_sectional_standardisation",
    feedback="First winsorise on one date, then use that date and sector's mean and sample standard deviation. Never pool dates or sectors.",
)
def cross_sectional(s):
    got = s.call("point_in_time_score", PANEL, FACTS)
    wanted = reference_score()
    expect.seq_close(
        got["score"].dropna().to_numpy(float),
        wanted["score"].dropna().to_numpy(float),
        tol=1e-10,
        what="point_in_time_score scores",
    )
    expect.close(
        float(got.groupby("date")["score"].mean().abs().mean()),
        0.0,
        tol=1e-12,
        what="mean score within each sector and date",
    )


@check(
    "A sector with fewer than five family companies is not compared",
    category="edge",
    concept="qr.signal_construction",
    feedback="A sector can fall below five after a delisting or on synthetic data. Keep its row with a NaN score, not a plausible zero or z-score.",
)
def small_sector(s):
    facts = pd.DataFrame(
        {
            "company_id": [1, 2, 3, 4, 5],
            "effective_on": pd.to_datetime(["2020-01-01"] * 5),
            "published_on": pd.to_datetime(["2020-01-02"] * 5),
            "founder_stake": [0.1, 0.2, 0.3, 0.4, 0.5],
        }
    )
    panel = pd.DataFrame(
        {
            "date": pd.to_datetime(["2022-01-31"] * 5),
            "company_id": [1, 2, 3, 4, 5],
            "sector": ["A", "A", "A", "A", "B"],
        }
    )
    got = s.call("point_in_time_score", panel, facts)
    expect.true(len(got) == 5, "All five positive family stakes belong to the output.")
    expect.true(
        got["score"].isna().all(),
        "Both sectors have fewer than five family companies, so every score must be NaN.",
    )


@check(
    "The audit counts the vendor's missing history and premature facts",
    concept="qr.survivorship_bias",
    feedback="Count active rows absent from the final company list, then compare the published state with the effective-date state for every active row.",
)
def evidence_counts(s):
    got = s.call("audit_evidence", PANEL, FACTS, VENDOR)
    expected = {
        "active_company_months": 4_083,
        "missing_delisted_company_months": 183,
        "premature_fact_company_months": 703,
        "score_rows": 3_043,
        "universe_survivors_only": True,
    }
    for key, value in expected.items():
        expect.equal(got[key], value, what=f'audit_evidence(...)[{key!r}]')


@check(
    "The audit rejects a live use of tomorrow's survivor label",
    category="edge",
    concept="qr.point_in_time_universe",
    feedback="A survivor bool describes the outcome at the end, not membership at a historical date. Use the panel rows that actually exist.",
)
def survivor_list(s):
    all_companies = PANEL[["company_id", "survivor"]].drop_duplicates()
    delisted = all_companies.loc[~all_companies["survivor"].astype(bool), ["company_id"]]
    custom = pd.concat([VENDOR, delisted], ignore_index=True).drop_duplicates("company_id")
    got = s.call("audit_evidence", PANEL, FACTS, custom)
    expect.true(
        not got["universe_survivors_only"],
        "Including end-of-sample failures means the vendor universe is no longer survivor-only.",
    )
    expect.equal(got["missing_delisted_company_months"], 0, what="missing months with an expanded list")
    unknown = pd.concat(
        [VENDOR, pd.DataFrame({"company_id": [99_999]})], ignore_index=True
    )
    got = s.call("audit_evidence", PANEL, FACTS, unknown)
    expect.true(
        not got["universe_survivors_only"],
        "A vendor company absent from the audit panel cannot be certified as a survivor.",
    )


@check(
    "Inputs are not changed and return labels are stable",
    category="quality",
    concept="se.unit_tests",
    feedback="Create sorted copies and new columns. Sorting the caller's frame or writing audit columns into it breaks reusable research code.",
)
def no_mutation(s):
    s.expect_no_mutation("point_in_time_score", PANEL.copy(), FACTS.copy())
    s.expect_no_mutation("audit_evidence", PANEL.copy(), FACTS.copy(), VENDOR.copy())


@check(
    "FINDINGS follows the audit, not the vendor headline",
    concept="qr.preregistration",
    feedback="Report the counts returned by the audit. A one-sentence note cannot explain a Sharpe ratio, a universe and a publication convention as if they were the same fact.",
)
def findings(s):
    found = s.findings(FIELDS, min_words=30)
    audit = s.call("audit_evidence", PANEL, FACTS, VENDOR)
    for key, value in audit.items():
        expect.equal(found[key], value, what=f"FINDINGS[{key!r}]")


@check(
    "Hidden check: publication and effective-date ties are ordered by the second key",
    hidden=True,
    category="edge",
    concept="sql.point_in_time",
    feedback="Two states can be published on one day. Keep the one with the latest effective date, after first respecting the publication cutoff.",
)
def hidden_ties(s):
    panel = pd.DataFrame(
        {"date": pd.to_datetime(["2024-06-30"] * 5), "company_id": range(1, 6), "sector": ["A"] * 5}
    )
    facts = pd.DataFrame(
        {
            "company_id": [company for company in range(1, 6) for _ in range(2)],
            "effective_on": pd.to_datetime(
                [day for _ in range(5) for day in ["2023-12-31", "2024-12-31"]]
            ),
            "published_on": pd.to_datetime(
                [day for _ in range(5) for day in ["2024-06-15", "2024-06-15"]]
            ),
            "founder_stake": [0.1, 0.2, 0.2, 0.4, 0.4, 0.6, 0.6, 0.8, 0.8, 1.0],
        }
    )
    got = s.call("point_in_time_score", panel, facts)
    raw = pd.Series([0.2, 0.4, 0.6, 0.8, 1.0], dtype=float)
    raw = raw.clip(raw.quantile(0.01), raw.quantile(0.99))
    expected = (raw - raw.mean()) / raw.std(ddof=1)
    expect.seq_close(
        got["score"].to_numpy(float),
        expected.to_numpy(float),
        tol=1e-8,
        what="point_in_time_score with publication ties",
    )


@check(
    "Hidden check: an unknown stake is missing, not zero",
    hidden=True,
    category="correctness",
    concept="qr.look_ahead_bias",
    feedback="Exclude companies without a fact published by the date. Back-filling a later known fact as zero silently invents a comparison.",
)
def hidden_unknown(s):
    panel = pd.DataFrame(
        {"date": pd.to_datetime(["2024-01-31"] * 6), "company_id": range(1, 7), "sector": ["A"] * 6}
    )
    facts = pd.DataFrame(
        {
            "company_id": range(1, 7),
            "effective_on": pd.to_datetime(["2023-12-31"] * 6),
            "published_on": pd.to_datetime(["2024-01-01"] * 5 + ["2024-02-01"]),
            "founder_stake": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6],
        }
    )
    got = s.call("point_in_time_score", panel, facts)
    expect.true(got["company_id"].tolist() == list(range(1, 6)), "The late sixth fact must be excluded.")
    expect.true(len(got) == 5 and not bool(got["score"].isna().any()), "Five known family names form one score sector.")

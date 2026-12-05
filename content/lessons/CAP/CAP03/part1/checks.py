from pathlib import Path

import pandas as pd

from qcheck import check, expect


PANEL = pd.read_parquet("research_panel.parquet")
FOUNDERS = pd.read_csv("founders.csv", parse_dates=["effective_on", "published_on"])


def reference_dataset(panel, founders):
    output = []
    for _, day in panel.groupby("date", sort=True):
        date = pd.Timestamp(day["date"].iloc[0])
        known = founders[founders["published_on"] <= date].sort_values(
            ["effective_on", "published_on"], kind="stable"
        )
        state = known.groupby("company_id").tail(1)
        output.append(day.merge(
            state[["company_id", "founder_ceo", "founder_stake"]],
            on="company_id", how="left",
        ))
    return pd.concat(output, ignore_index=True).sort_values(
        ["date", "company_id"], kind="stable"
    ).reset_index(drop=True)


@check("The protocol fixes the hypothesis, family and locked holdout before results", concept="qr.preregistration",
       feedback="Keep exactly the three named variations, the 53-plus-12 split, 25m AUM, fixed windows and seed "
                "in a structured protocol. A result does not belong in this file.")
def protocol_fields(s):
    p = s.var("PROTOCOL")
    expect.equal(set(p), {
        "hypothesis", "null", "alpha", "sided", "primary_signal", "variations", "universe",
        "formation_start", "formation_end", "development_months", "holdout_months", "train_months",
        "test_months", "aum_usd_m", "seed", "decision_rule", "exploratory_rule",
    }, what="set(PROTOCOL)")
    expect.equal(p["variations"], ["sector_score", "winsorised_stake", "sector_rank"],
                 what="PROTOCOL['variations']")
    expect.equal(
        [p["alpha"], p["sided"], p["development_months"], p["holdout_months"],
         p["train_months"], p["test_months"], p["aum_usd_m"], p["seed"]],
        [0.05, "two-sided", 53, 12, 24, 6, 25, 20261205],
        what="PROTOCOL's fixed decisions",
    )


@check("The human-readable protocol has the five required sections", category="quality",
       concept="qr.preregistration", feedback="Write protocol.md from pre_register with Hypothesis, Data and "
                "universe, Method, Multiple testing and Locked holdout, including the three variations and seed.")
def protocol_file(s):
    s.report(["Hypothesis", "Data and universe", "Method", "Multiple testing", "Locked holdout"],
             path="protocol.md", min_words=15)
    text = Path("protocol.md").read_text(encoding="utf-8")
    for needle in ("exactly three", "20261205", "53", "12", "25"):
        expect.true(needle in text, f"protocol.md must state {needle!r}.")


@check("The protocol writer remains callable rather than only running at import", category="quality",
       concept="qr.preregistration", feedback="Call pre_register yourself on another path. The function must "
                "write the same five sections and return a copy of the locked protocol.")
def protocol_function(s):
    returned = s.call("pre_register", "protocol_again.md")
    s.report(["Hypothesis", "Data and universe", "Method", "Multiple testing", "Locked holdout"],
             path="protocol_again.md", min_words=15)
    expect.equal(returned, s.var("PROTOCOL"), what="pre_register(...) return value")


@check("The full point-in-time dataset reproduces the clean panel row for row", concept="qr.point_in_time_universe",
       feedback="The point-in-time founder state is a left join onto every clean panel row, never a drop of "
                "companies without known founder data.")
def full_dataset(s):
    got = s.var("DATASET")
    ref = reference_dataset(PANEL, FOUNDERS)
    expect.equal(len(got), len(ref), what="len(DATASET)")
    expect.equal(list(got.columns), list(PANEL.columns) + ["founder_ceo", "founder_stake"],
                 what="DATASET.columns")
    pd.testing.assert_frame_equal(got, ref, check_exact=False, rtol=1e-12, atol=1e-12)


@check("Unpublished founder facts stay unknown on the day between publication events",
       category="edge", concept="qr.look_ahead_bias",
       feedback="Filter founders by published_on, then choose the latest effective row among what was known. "
                "An effective date alone is not evidence the firm had the fact.")
def publication_dates(s):
    panel = pd.DataFrame({
        "date": pd.to_datetime(["2025-01-31", "2025-02-28", "2025-02-28"]),
        "company_id": [1, 1, 2], "survivor": [True, True, False],
        "next_return": [0.01, 0.02, -0.5],
    })
    founders = pd.DataFrame({
        "company_id": [1, 1, 2], "effective_on": pd.to_datetime(["2024-12-31"] * 3),
        "published_on": pd.to_datetime(["2025-01-15", "2025-03-02", "2025-03-15"]),
        "founder_ceo": [1, 0, 1], "founder_stake": [0.4, 0.3, 0.2],
    })
    got = s.call("build_dataset", panel, founders)
    expect.equal(got.loc[0, "founder_ceo"], 1, what="the first published founder state")
    expect.equal(got.loc[1, "founder_ceo"], 1, what="the state before the March publication")
    expect.true(pd.isna(got.loc[2, "founder_ceo"]), "company 2's state is unknown before publication")


@check("Later-published rows cannot change an earlier signal input date", category="quality",
       concept="qr.look_ahead_bias", feedback="The look-ahead cut removes future founder rows by published_on; "
                "only values dated at or before a probe may be used.")
def no_lookahead(s):
    numeric_panel = PANEL[["date", "company_id", "survivor", "next_return"]]
    s.expect_no_lookahead(
        "build_dataset", numeric_panel, FOUNDERS, probes=4, date_column="date",
        cut={1: "published_on"},
    )


@check("Historical companies that later delisted remain in the research universe", category="edge",
       concept="qr.survivorship_bias", feedback="Use a left join from every panel row. Never join in a way that "
                "restricts the history to companies with a current founder or price record.")
def delisted_retained(s):
    got = s.call("build_dataset", PANEL, FOUNDERS)
    expect.equal(int((~got["survivor"]).sum()), 5329,
                 what="number of rows for companies that later delisted")
    expect.equal(int(got.loc[~got["survivor"], "company_id"].nunique()), 142,
                 what="number of later-delisted companies")


@check("The audit counts rows, companies, delistings, unknown state and duplicate keys", concept="qr.point_in_time_universe",
       feedback="Audit the delivered dataset itself: count its rows, distinct dates and companies, survivor flag "
                "rows, missing founder rows and duplicated date/company pairs.")
def audit(s):
    expected = {
        "rows": 121902, "months": 65, "companies": 2000, "delisted_companies": 142,
        "delisted_rows": 5329, "unknown_founder_rows": 2, "duplicate_keys": 0,
    }
    expect.equal(s.var("AUDIT"), expected, what="AUDIT")
    expect.equal(s.call("audit_dataset", s.var("DATASET")), expected,
                 what="audit_dataset(DATASET)")


@check("The caller's panel and founder table are unchanged", category="quality", concept="se.reproducibility",
       feedback="Copy inputs before adding dates or sorting. A research run that mutates its raw layer cannot be "
                "rerun safely beside another study.")
def no_mutation(s):
    s.expect_no_mutation("build_dataset", PANEL.head(100).copy(), FOUNDERS.head(100).copy())


@check("Hidden check: equal effective dates use the later publication, not row order", hidden=True,
       category="edge", concept="qr.look_ahead_bias",
       feedback="Sort states by effective_on and then published_on before taking one row per company. The last "
                "published version is the state in force.")
def hidden_tie(s):
    panel = pd.DataFrame({
        "date": [pd.Timestamp("2032-03-31")],
        "company_id": [9], "survivor": [True], "next_return": [0.0],
    })
    founders = pd.DataFrame({
        "company_id": [9, 9], "effective_on": pd.to_datetime(["2031-12-31"] * 2),
        "published_on": pd.to_datetime(["2032-03-01", "2032-03-15"]),
        "founder_ceo": [1, 0], "founder_stake": [0.30, 0.20],
    })
    got = s.call("build_dataset", panel, founders)
    expect.equal(got.loc[0, "founder_stake"], 0.20, what="state with the later published tie")


@check("Hidden check: a small panel remains empty-safe", hidden=True, category="edge",
       concept="qr.point_in_time_universe",
       feedback="Return the documented columns and a fresh index even when no formation row has any known founder state.")
def hidden_empty(s):
    panel = pd.DataFrame({
        "date": pd.to_datetime(["2035-01-31", "2035-01-31"]), "company_id": [1, 2],
        "survivor": [True, True], "next_return": [0.0, 0.0],
    })
    founders = pd.DataFrame(columns=[
        "company_id", "effective_on", "published_on", "founder_ceo", "founder_stake",
    ])
    founders = founders.astype({"company_id": int})
    got = s.call("build_dataset", panel, founders)
    expect.equal(len(got), 2, what="small empty-state dataset length")
    expect.true(got[["founder_ceo", "founder_stake"]].isna().all().all(),
                "With no known founder rows every state must remain unknown.")

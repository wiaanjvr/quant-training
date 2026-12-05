from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect


PANEL = pd.read_parquet("research_panel.parquet")
FOUNDERS = pd.read_csv("founders.csv", parse_dates=["effective_on", "published_on"])
LIBRARY = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")[
    ["MKT_RF", "SMB", "HML", "QUAL", "MOM"]
]
FIELDS = {
    "ic_mean": "number", "ic_nw_t": "number", "alpha": "number", "alpha_t": "number",
    "p": "number", "holm_p": "number", "qual_loading": "number", "smb_loading": "number",
    "r2": "number", "variations_tried": "number", "is_new": "bool", "explanation": "text",
}


def state_reference():
    parts = []
    for date in sorted(PANEL["date"].unique()):
        known = FOUNDERS[FOUNDERS["published_on"] <= date].sort_values(
            ["effective_on", "published_on"], kind="stable"
        )
        last = known.groupby("company_id").tail(1)
        parts.append(last.assign(date=date)[
            ["date", "company_id", "founder_ceo", "founder_stake"]
        ])
    return PANEL.merge(pd.concat(parts), on=["date", "company_id"], how="left")


@check("The three full-sample signals match the firm's definitions", concept="qr.signal_construction",
       feedback="Winsorise among family companies on each date, then score and rank within each sector. "
                "Only family companies receive a value; sectors below five observations are undefined.")
def full_signals(s):
    got = s.var("SIGNALS")
    source = state_reference()
    family = source[source["founder_stake"] > 0].copy()
    family["winsorised_stake"] = family.groupby("date")["founder_stake"].transform(
        lambda x: x.clip(x.quantile(0.01), x.quantile(0.99))
    )
    grouped = family.groupby(["date", "sector"])
    count = grouped["winsorised_stake"].transform("count")
    family["sector_score"] = (
        (family["winsorised_stake"] - grouped["winsorised_stake"].transform("mean"))
        / grouped["winsorised_stake"].transform("std")
    ).where(count >= 5)
    family["sector_rank"] = grouped["founder_stake"].transform(
        lambda x: x.rank(method="average", pct=True)
    ).where(count >= 5)
    ref = family[[
        "date", "company_id", "winsorised_stake", "sector_score", "sector_rank"
    ]].sort_values(["date", "company_id"]).reset_index(drop=True)
    pd.testing.assert_frame_equal(got, ref, check_exact=False, rtol=1e-12, atol=1e-12)


@check("Future rows and returns cannot influence a score dated earlier", category="quality",
       concept="qr.look_ahead_bias", feedback="The only inputs to a signal are the dated founder and sector "
                "columns. Drop next_return and every future date from the feature computation.")
def no_lookahead(s):
    source = state_reference()
    feature_only = source[["date", "company_id", "sector", "founder_stake"]]
    s.expect_no_lookahead("founder_signals", feature_only, date_column="date", probes=4)


@check("A sector below five companies is undefined instead of spuriously z-scored", category="edge",
       concept="qr.cross_sectional_standardisation", feedback="Apply the count of scored family companies in "
                "that date and sector before publishing a z-score or percentile rank.")
def small_sectors(s):
    data = pd.DataFrame({
        "date": pd.to_datetime(["2031-12-31"] * 8),
        "company_id": range(1, 9),
        "sector": ["A"] * 5 + ["B"] * 3,
        "founder_stake": [0.1, 0.2, 0.3, 0.4, 0.5, 0.1, 0.2, 0.3],
    })
    got = s.call("founder_signals", data).set_index("company_id")
    expect.true(got.loc[1:5, "sector_score"].notna().all(), "sector A has five comparable companies")
    expect.true(got.loc[6:8, "sector_score"].isna().all(), "sector B has only three comparable companies")


@check("The 2-by-3 factor uses the full-panel size breakpoint and value-weighted corners",
       concept="qr.factor_spanning", feedback="Compute the median market cap from all rows, but the signal "
                "cut-offs from rows with a value. Weight each of the four corner portfolios by market cap.")
def factor_construction(s):
    dates = pd.Timestamp("2032-01-31")
    frame = pd.DataFrame({
        "date": [dates] * 8, "return_date": [pd.Timestamp("2032-02-29")] * 8,
        "company_id": range(1, 9), "mcap": [1, 2, 3, 4, 5, 6, 7, 100],
        "next_return": [0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08],
    })
    signals = pd.DataFrame({
        "date": [dates] * 8, "company_id": range(1, 9),
        "test": [0, 4, 1, 5, 2, 6, 3, 7],
    })
    got = s.call("factor_from_signal", frame, signals, "test")
    expected = 0.5 * ((4 * 0.03 + 100 * 0.08) / 104 + (2 * 0.03 + 7 * 0.07) / 9) - 0.5 * (
        (1 * 0.01 + 2 * 0.02) / 3 + (1 * 0.01 + 2 * 0.02) / 3
    )
    # Correct the expected from the actual 30th/70th cut: small/large corners and their value weights.
    size = frame["mcap"].median()
    lo, hi = signals["test"].quantile([0.30, 0.70])
    d = frame.merge(signals, on=["date", "company_id"])
    legs = {}
    for a, smask in (("S", d["mcap"] <= size), ("B", d["mcap"] > size)):
        for b, lmask in (("L", d["test"] <= lo), ("H", d["test"] >= hi)):
            part = d[smask & lmask]
            legs[a + b] = float((part["next_return"] * part["mcap"]).sum() / part["mcap"].sum())
    expected = 0.5 * (legs["SH"] + legs["BH"]) - 0.5 * (legs["SL"] + legs["BL"])
    expect.close(got.iloc[0], expected, kind="closed_form", what="the factor's 2-by-3 value-weighted spread")


@check("Spanning recovers known coefficients and gives Newey-West inference", category="numerical",
       concept="qr.factor_spanning", feedback="Regress the new factor on all library columns together, then "
                "form the covariance from x_t times the residual and its lagged cross-products.")
def spanning_known(s):
    rng = np.random.default_rng(20320101)
    x = pd.DataFrame(rng.normal(0, 0.02, (180, 2)), columns=["a", "b"],
                     index=pd.date_range("2030-01-31", periods=180, freq="ME"))
    factor = pd.Series(0.002 + 0.4 * x["a"].to_numpy() - 0.2 * x["b"].to_numpy()
                       + rng.normal(0, 0.005, len(x)), index=x.index)
    got = s.call("spanning", factor, x, lags=3)
    expect.close(got["betas"]["a"], 0.4, tol=0.08, what="spanning beta on a")
    expect.close(got["betas"]["b"], -0.2, tol=0.08, what="spanning beta on b")
    expect.close(got["alpha"], 0.024, tol=0.006, what="annual spanning alpha")
    expect.true(got["months"] == 180 and got["alpha_low"] < got["alpha"] < got["alpha_high"],
                "Spanning should retain 180 months and a valid 95% interval.")


@check("Holm adjustment preserves keys and monotonic familywise control", category="numerical",
       concept="stat.multiple_testing", feedback="Sort the p-values, multiply the smallest by m, the next by "
                "m-1, and carry the running maximum while keeping the order of the input keys.")
def holm(s):
    got = s.call("holm_adjust", {"a": 0.20, "b": 0.01, "c": 0.04})
    expect.close(got["b"], 0.03, kind="closed_form", what="Holm p for b")
    expect.close(got["c"], 0.08, kind="closed_form", what="Holm p for c")
    expect.close(got["a"], 0.20, kind="closed_form", what="Holm p for a")
    expect.equal(list(got), ["a", "b", "c"], what="holm_adjust keys preserve input order")


@check("FINDINGS reproduce the primary signal and factor-spanning statistics", concept="qr.factor_spanning",
       feedback="The report's primary fields come from the sector_score evaluation, including the Holm p-value "
                "across exactly three declared p-values.")
def findings(s):
    found = s.findings(FIELDS)
    expect.close(found["ic_mean"], 0.0057769273, kind="numerical", what="FINDINGS['ic_mean']")
    expect.close(found["ic_nw_t"], 1.294810, kind="numerical", what="FINDINGS['ic_nw_t']")
    expect.close(found["alpha"], 0.010897416, kind="numerical", what="FINDINGS['alpha']")
    expect.close(found["alpha_t"], 0.344915, kind="numerical", what="FINDINGS['alpha_t']")
    expect.close(found["holm_p"], 0.9903188, tol=1e-5, what="FINDINGS['holm_p']")
    expect.close(found["qual_loading"], 0.3380376, kind="numerical", what="FINDINGS['qual_loading']")
    expect.close(found["smb_loading"], -0.3450384, kind="numerical", what="FINDINGS['smb_loading']")
    expect.equal(found["variations_tried"], 3, what="FINDINGS['variations_tried']")
    expect.true(not found["is_new"], "The adjusted p-value does not support calling the signal new.")


@check("The report states the figures and the Limitations section", concept="qr.factor_spanning",
       feedback="Write the primary IC, Newey-West t, alpha, alpha t, Holm p and quality loading to report.md, "
                "and keep the sample and simulation caveats in Limitations.")
def report(s):
    found = s.findings(FIELDS)
    s.report(["Hypothesis", "Results", "Limitations"], min_words=20)
    s.expect_figures_reported({
        "the primary IC": found["ic_mean"], "the Newey-West t": found["ic_nw_t"],
        "the annual factor alpha": found["alpha"], "the alpha t": found["alpha_t"],
        "the Holm-adjusted p-value": found["holm_p"],
        "the quality loading": found["qual_loading"],
    })


@check("Signal construction leaves the input table unchanged", hidden=True, category="quality",
       concept="se.reproducibility", feedback="Build a reduced DataFrame and perform all winsorisation on it; "
                "do not add score columns to the caller's research panel.")
def hidden_mutation(s):
    source = state_reference().head(500).copy()
    s.expect_no_mutation("founder_signals", source)


@check("Hidden check: an unformable 2-by-3 corner raises ValueError", hidden=True, category="edge",
       concept="qr.factor_spanning", feedback="A missing corner has no value-weighted return. Raise ValueError "
                "rather than dropping the date or dividing by zero.")
def hidden_corner(s):
    frame = pd.DataFrame({
        "date": pd.to_datetime(["2040-01-31"] * 4), "return_date": pd.to_datetime(["2040-02-29"] * 4),
        "company_id": range(4), "mcap": [1.0, 1.0, 10.0, 10.0], "next_return": [0.0] * 4,
    })
    signals = pd.DataFrame({
        "date": pd.to_datetime(["2040-01-31"] * 4), "company_id": range(4),
        "x": [0.0, np.nan, 1.0, np.nan],
    })
    expect.raises(ValueError, s.fn("factor_from_signal"), frame, signals, "x")

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

PANEL = pd.read_parquet("research_panel.parquet")
FOUNDERS = pd.read_csv(
    "founders.csv", parse_dates=["effective_on", "published_on"]
)
LIBRARY = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")
PLAN_FIELDS = {
    "hypothesis": "text",
    "mechanism": "text",
    "universe": "text",
    "signal": "text",
    "portfolio": "text",
    "evaluation": "text",
    "costs": "text",
    "limitations": "text",
    "cost_bps": "number",
    "trial_count": "number",
}
FINDING_FIELDS = {
    "months": "number",
    "family_companies": "number",
    "ic_mean": "number",
    "ic_nw_t": "number",
    "factor_mean": "number",
    "factor_t": "number",
    "fama_macbeth_coef": "number",
    "fama_macbeth_t": "number",
    "alpha": "number",
    "alpha_t": "number",
    "alpha_low": "number",
    "alpha_high": "number",
    "r2": "number",
    "is_new": "bool",
    "limitations": "text",
}


def reference_score(panel, founders):
    rows = []
    grid = panel[["date", "company_id", "sector"]].drop_duplicates().copy()
    for day in sorted(pd.to_datetime(grid["date"]).unique()):
        known = (
            founders[founders["published_on"] <= day]
            .sort_values(["effective_on", "published_on"])
            .groupby("company_id")
            .tail(1)
        )
        joined = grid[pd.to_datetime(grid["date"]) == day].merge(
            known[["company_id", "founder_stake"]], on="company_id", how="left"
        )
        joined = joined[joined["founder_stake"] > 0].copy()
        if joined.empty:
            continue
        low, high = np.percentile(joined["founder_stake"], [1, 99])
        joined["stake"] = joined["founder_stake"].clip(low, high)
        for sector, group in joined.groupby("sector"):
            if len(group) < 5:
                continue
            values = group["stake"].to_numpy(float)
            z = (values - values.mean()) / values.std(ddof=1)
            rows.extend(zip([day] * len(group), group["company_id"], z))
    return (
        pd.DataFrame(rows, columns=["date", "company_id", "score"])
        .sort_values(["date", "company_id"])
        .reset_index(drop=True)
    )


def reference_factor(frame, column="score"):
    output = {}
    for _, day in frame.groupby("date"):
        cap = day["mcap"].to_numpy(float)
        signal = day[column].to_numpy(float)
        returns = day["next_return"].to_numpy(float)
        have = np.isfinite(signal)
        low, high = np.percentile(signal[have], [30, 70])
        small = cap <= np.median(cap[np.isfinite(cap)])

        def weighted(mask):
            valid = mask & np.isfinite(returns) & np.isfinite(cap)
            return np.dot(returns[valid], cap[valid]) / cap[valid].sum()

        output[day["return_date"].iloc[0]] = (
            weighted(have & small & (signal >= high))
            + weighted(have & ~small & (signal >= high))
            - weighted(have & small & (signal <= low))
            - weighted(have & ~small & (signal <= low))
        ) / 2
    return pd.Series(output).sort_index()


def reference_span(target, factors, lags=3):
    data = (
        pd.concat([target.rename("__y__"), factors], axis=1)
        .replace([np.inf, -np.inf], np.nan)
        .dropna()
    )
    y = data.pop("__y__").to_numpy(float)
    x = np.column_stack([np.ones(len(y)), data.to_numpy(float)])
    b = np.linalg.solve(x.T @ x, x.T @ y)
    e = y - x @ b
    scores = x * e[:, None]
    covariance_scores = scores.T @ scores
    for lag in range(1, lags + 1):
        cross = scores[lag:].T @ scores[:-lag]
        covariance_scores += (1 - lag / (lags + 1)) * (cross + cross.T)
    bread = np.linalg.inv(x.T @ x)
    errors = np.sqrt(np.diag(bread @ covariance_scores @ bread))
    t = b / errors
    critical = stats.t.ppf(0.975, len(y) - len(b))
    return {
        "alpha": 12 * b[0],
        "alpha_t": t[0],
        "alpha_low": 12 * (b[0] - critical * errors[0]),
        "alpha_high": 12 * (b[0] + critical * errors[0]),
        "r2": 1 - e @ e / ((y - y.mean()) @ (y - y.mean())),
        "betas": dict(zip(data.columns, b[1:])),
        "beta_t": dict(zip(data.columns, t[1:])),
        "months": len(y),
    }


def reference_fama(frame):
    coefficients = {}
    for day, rows in frame.groupby("date"):
        data = pd.DataFrame(
            {
                "score": rows["score"].to_numpy(float),
                "size": np.log(rows["mcap"].to_numpy(float)),
                "value": np.log(rows["bm"].to_numpy(float)),
                "quality": rows["roe"].to_numpy(float),
                "next": rows["next_return"].to_numpy(float),
            }
        ).replace([np.inf, -np.inf], np.nan).dropna()
        if len(data) < 50:
            continue
        for name in ("size", "value", "quality"):
            low, high = np.percentile(data[name], [1, 99])
            clipped = data[name].clip(low, high)
            data[name] = (clipped - clipped.mean()) / clipped.std(ddof=1)
        x = np.column_stack(
            [np.ones(len(data)), data[["score", "size", "value", "quality"]]]
        )
        coefficients[day] = np.linalg.lstsq(
            x, data["next"], rcond=None
        )[0][1]
    return pd.Series(coefficients).sort_index()


SCORE = reference_score(PANEL, FOUNDERS)
SCORED = PANEL.merge(SCORE, on=["date", "company_id"], how="left")
FACTOR = reference_factor(SCORED)
FAMA = reference_fama(SCORED)
SPAN = reference_span(
    FACTOR, LIBRARY[["MKT_RF", "SMB", "HML", "QUAL", "MOM"]]
)
IC = (
    SCORED[SCORED["score"].notna() & SCORED["next_return"].notna()]
    .groupby("date")
    .apply(lambda g: g["score"].corr(g["next_return"], method="spearman"))
    .sort_index()
)


def mean_nw_t(values, lags=3):
    values = np.asarray(values, float)
    n = len(values)
    centred = values - values.mean()
    long_run = centred @ centred / n
    for lag in range(1, lags + 1):
        long_run += (
            2
            * (1 - lag / (lags + 1))
            * (centred[lag:] @ centred[: n - lag])
            / n
        )
    return values.mean() / np.sqrt(long_run / n)


@check(
    "The research plan fixes the question before the results",
    concept="qr.preregistration",
    feedback="RESEARCH_PLAN needs every named field, substantive text, one trial, and a 25 basis-point cost assumption.",
)
def plan(s):
    plan = s.findings(PLAN_FIELDS, variable="RESEARCH_PLAN", min_words=12)
    expect.equal(plan["cost_bps"], 25.0, what='RESEARCH_PLAN["cost_bps"]')
    expect.equal(int(plan["trial_count"]), 1, what='RESEARCH_PLAN["trial_count"]')


@check(
    "The point-in-time score uses published founder state",
    concept="sql.point_in_time",
    feedback="For each date use the latest effective founder row among rows published by then, keep positive stakes, winsorise per date, and z-score per date and sector with ddof=1.",
)
def scores(s):
    got = s.call("point_in_time_score", PANEL, FOUNDERS)
    expect.true(
        isinstance(got, pd.DataFrame)
        and list(got.columns) == ["date", "company_id", "score"],
        f"`point_in_time_score` should return the three named columns; it returned {short(got)}.",
    )
    pd.testing.assert_frame_equal(
        got.sort_values(["date", "company_id"]).reset_index(drop=True),
        SCORE,
        check_exact=False,
        rtol=1e-9,
        atol=1e-12,
    )


@check(
    "No look-ahead: late founder rows cannot move an earlier score",
    concept="qr.look_ahead_bias",
    feedback="The auditor cuts the panel at each probe date and the founder file by published_on. A score at an earlier date must not change when later disclosures arrive.",
)
def no_lookahead(s):
    slim = PANEL[["date", "company_id", "sector"]].copy()
    s.expect_no_lookahead(
        "point_in_time_score",
        slim,
        FOUNDERS,
        date_column="date",
        cut={0: "published_on"},
    )


@check(
    "The 2 by 3 factor uses the score and the point-in-time market caps",
    concept="qr.factor_spanning",
    feedback="Use every company's mcap for the median, score percentiles among scored rows, four value-weighted corners, and high minus low dated by the return month.",
)
def factor(s):
    got = s.call("factor_from_score", SCORED, "score")
    expect.true(isinstance(got, pd.Series), "`factor_from_score` must return a Series.")
    expect.true(
        list(pd.to_datetime(got.index)) == list(FACTOR.index),
        "The factor must be indexed by every return_date in ascending order.",
    )
    expect.seq_close(
        got.to_numpy(float), FACTOR.to_numpy(float), tol=1e-9, what="factor months"
    )


@check(
    "Fama-MacBeth keeps the score beside size, value and quality",
    concept="qr.fama_macbeth",
    feedback="For each date with at least 50 complete rows, winsorise and z-score the three controls, fit next_return on an intercept, score and all controls, and return the dated score coefficients.",
)
def fama(s):
    got = s.call("fama_macbeth", SCORED)
    expect.true(isinstance(got, pd.Series), "`fama_macbeth` must return a Series.")
    expect.seq_close(
        got.sort_index().to_numpy(float),
        FAMA.to_numpy(float),
        tol=1e-9,
        what="monthly Fama-MacBeth score coefficients",
    )


@check(
    "The factor spanning regression uses one Newey-West fit",
    concept="qr.factor_spanning",
    feedback="Align all finite rows, fit an intercept and all named factors at once, form Bartlett Newey-West scores, and annualise only the intercept and its interval.",
)
def span(s):
    got = s.call(
        "spanning",
        FACTOR,
        LIBRARY[["MKT_RF", "SMB", "HML", "QUAL", "MOM"]],
        3,
    )
    expect.true(
        isinstance(got, dict)
        and set(got)
        == {
            "alpha",
            "alpha_t",
            "alpha_low",
            "alpha_high",
            "r2",
            "betas",
            "beta_t",
            "months",
        },
        f"`spanning` returned the wrong result shape: {short(got)}.",
    )
    for key in ("alpha", "alpha_t", "alpha_low", "alpha_high", "r2", "months"):
        expect.close(got[key], SPAN[key], kind="numerical", what=f'spanning["{key}"]')
    expect.equal(set(got["betas"]), set(SPAN["betas"]), what="spanning['betas'] names")
    for name in SPAN["betas"]:
        expect.close(
            got["betas"][name],
            SPAN["betas"][name],
            kind="numerical",
            what=f"spanning['betas'][{name!r}]",
        )
        expect.close(
            got["beta_t"][name],
            SPAN["beta_t"][name],
            kind="numerical",
            what=f"spanning['beta_t'][{name!r}]",
        )


@check(
    "FINDINGS reproduce the clean monthly evidence",
    concept="qr.information_coefficient",
    feedback="Compute monthly Spearman ICs, the Newey-West mean IC t-statistic with 3 lags, the annual factor mean and its t-statistic, then use the spanning result exactly.",
)
def figures(s):
    found = s.findings(FINDING_FIELDS)
    expect.equal(int(found["months"]), 65, what='FINDINGS["months"]')
    expect.equal(
        int(found["family_companies"]), 780, what='FINDINGS["family_companies"]'
    )
    expect.close(found["ic_mean"], IC.mean(), kind="numerical", what='FINDINGS["ic_mean"]')
    expect.close(
        found["ic_nw_t"],
        mean_nw_t(IC.to_numpy()),
        kind="numerical",
        what='FINDINGS["ic_nw_t"]',
    )
    expect.close(
        found["factor_mean"],
        12 * FACTOR.mean(),
        kind="numerical",
        what='FINDINGS["factor_mean"]',
    )
    expect.close(
        found["factor_t"],
        mean_nw_t(FACTOR.to_numpy()),
        kind="numerical",
        what='FINDINGS["factor_t"]',
    )
    expect.close(
        found["fama_macbeth_coef"],
        FAMA.mean(),
        kind="numerical",
        what='FINDINGS["fama_macbeth_coef"]',
    )
    expect.close(
        found["fama_macbeth_t"],
        mean_nw_t(FAMA.to_numpy()),
        kind="numerical",
        what='FINDINGS["fama_macbeth_t"]',
    )
    for key in ("alpha", "alpha_t", "alpha_low", "alpha_high", "r2"):
        expect.close(
            found[key], SPAN[key], kind="numerical", what=f'FINDINGS["{key}"]'
        )


@check(
    "The verdict follows the spanning interval",
    concept="stat.multiple_testing",
    feedback="The factor is new only if its preregistered 95% interval lies entirely above or entirely below zero; an interval that crosses zero does not establish a separate premium.",
)
def verdict(s):
    found = s.findings(FINDING_FIELDS)
    expect.true(
        not found["is_new"],
        "The alpha interval includes zero, so FINDINGS['is_new'] must be false.",
    )


@check(
    "report.md states the plan, method, figures and limitations",
    concept="se.reproducibility",
    feedback="Write all four named sections, with the IC, its t-statistic, the annual factor mean and the spanning alpha from the computed values.",
)
def report(s):
    s.report(["Hypothesis", "Method", "Results", "Limitations"])
    s.expect_figures_reported(
        {
            "the mean IC": IC.mean(),
            "the IC t-statistic": mean_nw_t(IC.to_numpy()),
            "the annual factor mean": 12 * FACTOR.mean(),
            "the Fama-MacBeth t-statistic": mean_nw_t(FAMA.to_numpy()),
            "the spanning alpha": SPAN["alpha"],
        }
    )


@check(
    "Nothing passed to the functions is changed",
    category="quality",
    concept="se.reproducibility",
    feedback="Sort and join copies. The caller's panel, founder rows and factor table must survive unchanged.",
)
def no_mutation(s):
    s.expect_no_mutation(
        "point_in_time_score", PANEL.iloc[:20000].copy(), FOUNDERS.iloc[:1000].copy()
    )
    s.expect_no_mutation(
        "spanning",
        FACTOR.copy(),
        LIBRARY[["MKT_RF", "SMB", "HML", "QUAL", "MOM"]].copy(),
    )


@check(
    "Hidden check: three unsorted months give the same scores and factor",
    hidden=True,
    category="edge",
    concept="qr.point_in_time_universe",
    feedback="A hidden check shuffles a small set of months. Point-in-time state and each date's score and factor breakpoints must not depend on row order or other months.",
)
def shuffled(s):
    chosen = pd.to_datetime(["2022-06-30", "2023-09-29", "2025-12-31"])
    part = PANEL[PANEL["date"].isin(chosen)].sample(frac=1.0, random_state=11)
    got = s.call("point_in_time_score", part, FOUNDERS.sample(frac=1.0, random_state=12))
    ref = reference_score(part, FOUNDERS)
    pd.testing.assert_frame_equal(
        got.sort_values(["date", "company_id"]).reset_index(drop=True),
        ref,
        check_exact=False,
        rtol=1e-9,
        atol=1e-12,
    )
    frame = part.merge(ref, on=["date", "company_id"], how="left")
    got_factor = s.call("factor_from_score", frame)
    expect.seq_close(
        got_factor.to_numpy(float),
        reference_factor(frame).to_numpy(float),
        tol=1e-9,
        what="factor on shuffled months",
    )


@check(
    "Hidden check: another correlated factor set with gaps",
    hidden=True,
    category="correctness",
    concept="qr.factor_spanning",
    feedback="A hidden check supplies different factor names, misaligned dates and serially correlated residuals. Fit all complete dates together and use the supplied lag count.",
)
def other_span(s):
    rng = np.random.default_rng(20261230)
    index = pd.date_range("2030-01-31", periods=96, freq="ME")
    factors = pd.DataFrame(
        rng.normal(0, 0.03, (96, 3)),
        index=index,
        columns=["carry", "quality", "value"],
    )
    factors["quality"] += 0.4 * factors["carry"]
    target = (
        0.003
        + 0.7 * factors["carry"]
        - 0.2 * factors["quality"]
        + 0.3 * factors["value"]
        + rng.normal(0, 0.01, 96)
    )
    target.iloc[[8, 40]] = np.nan
    factors = factors.iloc[3:].sample(frac=1.0, random_state=9)
    factors.iloc[10, 1] = np.inf
    target.iloc[25] = -np.inf
    got = s.call("spanning", target, factors, 5)
    ref = reference_span(target, factors.sort_index(), 5)
    for key in ("alpha", "alpha_t", "alpha_low", "alpha_high", "r2", "months"):
        expect.close(got[key], ref[key], kind="numerical", what=f"other spanning['{key}']")

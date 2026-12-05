import sqlite3

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

with sqlite3.connect("screening.db") as _con:
    COMPANIES = pd.read_sql("SELECT * FROM companies", _con, parse_dates=["listed_on", "delisted_on"])
    FILINGS = pd.read_sql("SELECT * FROM filings", _con, parse_dates=["period_end", "published_on"])
L, END = pd.Timestamp("2023-06-30"), pd.Timestamp("2026-10-30")
FIELDS = {"cohort": "number", "loss_makers": "number", "delisted_loss": "number", "expected_loss": "number",
          "chi2_loss": "number", "p_loss": "number", "survival_3y_loss": "number", "survival_3y_other": "number",
          "chi2_sector": "number", "p_sector": "number", "note": "text"}


def flags(filings, when):
    """Independent route: for each company, the maximum period known, then the maximum publication of that period."""
    known = filings[filings["published_on"] <= when]
    last_period = known.groupby("company_id")["period_end"].transform("max")
    rows = known[known["period_end"] == last_period]
    last_pub = rows.groupby("company_id")["published_on"].transform("max")
    rows = rows[rows["published_on"] == last_pub]
    return rows.set_index("company_id")["net_income_m"].lt(0)


def logrank(t, e, g):
    """Independent route for k groups: score statistic with the hypergeometric covariance, by array operations."""
    t, e, g = np.asarray(t, float), np.asarray(e).astype(bool), np.asarray(g)
    levels = list(pd.unique(g))
    times = np.unique(t[e])
    risk = t[None, :] >= times[:, None]
    died = (t[None, :] == times[:, None]) & e[None, :]
    member = np.stack([g == lv for lv in levels], axis=1).astype(float)
    nj, dj = risk @ member, died @ member
    n, d = nj.sum(1), dj.sum(1)
    O, E = dj.sum(0), (d[:, None] * nj / n[:, None]).sum(0)
    f = np.where(n > 1, d * (n - d) / np.maximum(n - 1, 1), 0.0)
    p = nj / n[:, None]
    V = np.einsum("t,tj,jk->jk", f, p, np.eye(len(levels))) - np.einsum("t,tj,tk->jk", f, p, p)
    diff = (O - E)[:-1]
    chi = float(diff @ np.linalg.solve(V[:-1, :-1], diff))
    return chi, dict(zip(levels, O)), dict(zip(levels, E))


COHORT = COMPANIES[(COMPANIES.listed_on <= L) & (COMPANIES.delisted_on.isna() | (COMPANIES.delisted_on > L))].copy()
COHORT["loss"] = COHORT.company_id.map(flags(FILINGS, L)).fillna(False).astype(bool)
YEARS = ((COHORT.delisted_on.fillna(END) - L).dt.days / 365.25).to_numpy()
OUT = COHORT.delisted_on.notna().to_numpy()
LOSS = COHORT["loss"].to_numpy()


def km_at(t, e, when):
    res = stats.ecdf(stats.CensoredData(uncensored=t[e], right=t[~e]))
    q, p = res.sf.quantiles, res.sf.probabilities
    return float(p[q <= when][-1]) if np.any(q <= when) else 1.0


def tested(s, args, label):
    got = s.call("log_rank", *args)
    expect.true(isinstance(got, dict) and {"statistic", "df", "p_value", "observed", "expected"} <= set(got),
                f"`log_rank({label})` should return a dict with \"statistic\", \"df\", \"p_value\", \"observed\" and \"expected\", but it returned {short(got)}.")
    return got


def simulated(seed, k=2, n=400):
    rng = np.random.default_rng(seed)
    g = rng.integers(0, k, n)
    t = np.round(rng.exponential(1 / (0.2 + 0.1 * g)), 1) + 0.1
    c = np.round(rng.uniform(0, 8, n), 1) + 0.1
    return np.minimum(t, c), t <= c, g


@check("Two groups agree with scipy.stats.logrank", concept="stat.censoring",
       feedback="At each event time, a group's expected events are the events times its share of the risk set; the "
       "variance adds d (n1 / n)(1 - n1 / n)(n - d) / (n - 1). scipy reports z, whose square is the chi-square.")
def two_groups(s):
    t, e, g = simulated(20261282)
    got = tested(s, (t, e, g), "simulated lives, two groups")
    cd = lambda m: stats.CensoredData(uncensored=t[m & e], right=t[m & ~e])
    z = stats.logrank(cd(g == 0), cd(g == 1)).statistic
    expect.close(got["statistic"], z**2, rel=1e-9, what="log_rank(simulated lives, two groups)[\"statistic\"]")
    expect.equal(int(got["df"]), 1, what='log_rank(...)["df"]')
    expect.close(got["p_value"], stats.chi2.sf(z**2, 1), rel=1e-9, what='log_rank(...)["p_value"]')


@check("Several groups at once", concept="stat.survival_function",
       feedback="With k groups the statistic is a quadratic form in k - 1 of the observed-minus-expected counts, using the "
       "covariance matrix of those counts; it has k - 1 degrees of freedom.")
def several(s):
    t, e, g = simulated(20261283, k=4)
    got = tested(s, (t, e, g), "simulated lives, four groups")
    chi, O, E = logrank(t, e, g)
    expect.close(got["statistic"], chi, rel=1e-9, what='log_rank(simulated lives, four groups)["statistic"]')
    expect.equal(int(got["df"]), 3, what='log_rank(simulated lives, four groups)["df"]')
    for level in O:
        expect.close(got["expected"][level], E[level], rel=1e-9, what=f'log_rank(...)["expected"][{level!r}]')


@check("Loss flags from what was known on the date", concept="stat.population_sample",
       feedback="Keep only filings published on or before the date; for each company take the latest fiscal period among "
       "them and, for that period, the latest version (a restatement published by then replaces the original).")
def flags_check(s):
    got = s.call("loss_flags", FILINGS, L)
    expect.true(isinstance(got, pd.Series), f"`loss_flags(filings, landmark)` should return a Series, but it returned {short(got)}.")
    want = flags(FILINGS, L)
    expect.true(set(got.index) == set(want.index), "`loss_flags` should have one entry for every company with a filing published by the date.")
    expect.true(bool((got.astype(bool).reindex(want.index) == want).all()), "Some loss flags are wrong: check the latest period and its latest version known on the date.")


@check("A restatement replaces the original once it is published", category="edge", concept="stat.population_sample",
       feedback="For the latest period known on the date, use the latest version published by then: a restatement "
       "published before the date replaces the original, and one published after it must not be seen.")
def restated(s):
    f = pd.DataFrame({
        "company_id": [1, 1, 2, 2, 3],
        "period_end": pd.to_datetime(["2024-03-31", "2024-03-31", "2024-03-31", "2024-06-30", "2024-03-31"]),
        "published_on": pd.to_datetime(["2024-05-01", "2024-06-15", "2024-05-02", "2024-08-01", "2024-07-15"]),
        "net_income_m": [5.0, -3.0, -1.0, 2.0, -4.0],
    })
    for when, want in (("2024-06-01", {1: False, 2: True}), ("2024-07-01", {1: True, 2: True}),
                       ("2024-09-01", {1: True, 2: False, 3: True})):
        got = s.call("loss_flags", f, pd.Timestamp(when))
        expect.true(isinstance(got, pd.Series) and set(got.index) == set(want),
                    f"`loss_flags(three companies, {when})` should cover exactly the companies {sorted(want)}, but it returned {short(got)}.")
        expect.equal({int(k): bool(v) for k, v in got.items()}, want, what=f"loss_flags(three companies, {when})")


@check("FINDINGS: the landmark cohort", concept="stat.censoring",
       feedback="The cohort is every company listed on the landmark and not yet delisted; follow each to delisting or the "
       "last day in years of 365.25 days. Survival at three years is each group's Kaplan-Meier estimate at the last event "
       "time at or before 3.")
def findings(s):
    found = s.findings(FIELDS)
    expect.equal(int(found["cohort"]), len(COHORT), what='FINDINGS["cohort"]')
    expect.equal(int(found["loss_makers"]), int(LOSS.sum()), what='FINDINGS["loss_makers"]')
    chi, O, E = logrank(YEARS, OUT, LOSS)
    expect.equal(int(found["delisted_loss"]), int(O[True]), what='FINDINGS["delisted_loss"]')
    expect.close(found["expected_loss"], E[True], rel=1e-9, what='FINDINGS["expected_loss"]')
    expect.close(found["chi2_loss"], chi, rel=1e-9, what='FINDINGS["chi2_loss"]')
    expect.close(found["p_loss"], stats.chi2.sf(chi, 1), rel=1e-6, tol=1e-300, what='FINDINGS["p_loss"]')
    expect.close(found["survival_3y_loss"], km_at(YEARS[LOSS], OUT[LOSS], 3.0), tol=1e-12, what='FINDINGS["survival_3y_loss"]')
    expect.close(found["survival_3y_other"], km_at(YEARS[~LOSS], OUT[~LOSS], 3.0), tol=1e-12, what='FINDINGS["survival_3y_other"]')
    chi_s, _, _ = logrank(YEARS, OUT, COHORT["sector"].to_numpy())
    expect.close(found["chi2_sector"], chi_s, rel=1e-9, what='FINDINGS["chi2_sector"]')
    expect.close(found["p_sector"], stats.chi2.sf(chi_s, 9), rel=1e-6, what='FINDINGS["p_sector"]')


@check("Labels of any kind", category="edge", concept="stat.survival_function",
       feedback="Group labels may be strings, booleans or numbers; observed and expected are keyed by the labels as given.")
def labels(s):
    t, e, g = simulated(20261284, k=3)
    names = np.array(["calm", "bull", "bear"])[g]
    got = tested(s, (t, e, names), "three named groups")
    chi, O, E = logrank(t, e, names)
    expect.true(set(got["observed"]) == {"calm", "bull", "bear"}, f'`log_rank(...)["observed"]` should be keyed by the labels, but its keys are {sorted(map(str, got["observed"]))}.')
    expect.close(got["statistic"], chi, rel=1e-9, what='log_rank(three named groups)["statistic"]')


@check("Nothing passed in is changed", category="quality", concept="stat.censoring",
       feedback="Filter and sort into new frames; never drop rows from, or sort, the caller's filings.")
def no_mutation(s):
    s.expect_no_mutation("loss_flags", FILINGS.head(4000).copy(), L)
    t, e, g = simulated(1)
    s.expect_no_mutation("log_rank", t.copy(), e.copy(), g.copy())


@check("Hidden check", hidden=True, category="correctness", concept="stat.population_sample",
       feedback="Your loss flags changed when filings published after the date were removed from the input, so something "
       "published later leaked into them: a restatement, a later quarter, or the latest version of all time rather "
       "than the latest known on the date.")
def no_lookahead(s):
    when = pd.Timestamp("2024-03-28")
    full = s.call("loss_flags", FILINGS, when)
    cut = s.call("loss_flags", FILINGS[FILINGS["published_on"] <= when], when)
    expect.true(bool((full.sort_index().astype(bool) == cut.sort_index().astype(bool)).all()) and len(full) == len(cut),
                "The flags for a date must not depend on anything published after it.")


@check("Hidden check", hidden=True, category="edge", concept="stat.censoring",
       feedback="A hidden case has several events and censorings at the same times, and ends with a single subject at "
       "risk. Events at a time are counted before censorings at that time: a subject censored at t is still at risk at "
       "t. An event time with one subject at risk adds nothing to the variance (its factor (n - d) / (n - 1) is 0 / 0).")
def ties(s):
    t = np.array([1, 1, 1, 2, 2, 3, 3, 3, 4, 5, 5, 6], dtype=float)
    e = np.array([1, 1, 0, 1, 0, 1, 1, 0, 0, 1, 0, 1], dtype=bool)
    g = np.array([0, 1, 0, 1, 1, 0, 1, 1, 0, 0, 1, 0])
    chi, _, _ = logrank(t, e, g)
    expect.close(tested(s, (t, e, g), "a hidden tied sample")["statistic"], chi, rel=1e-9, what='log_rank(a hidden tied sample)["statistic"]')

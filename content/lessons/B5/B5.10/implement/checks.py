import sqlite3

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

with sqlite3.connect("screening.db") as _con:
    _c = pd.read_sql("SELECT * FROM companies", _con, parse_dates=["listed_on", "delisted_on"])
EVENT = _c["delisted_on"].notna().to_numpy()
EXIT = ((_c["delisted_on"].fillna(pd.Timestamp("2026-10-30")) - _c["listed_on"]).dt.days / 365.25).to_numpy()
ENTRY = ((_c["listed_on"].clip(lower=pd.Timestamp("2021-01-01")) - _c["listed_on"]).dt.days / 365.25).to_numpy()
COLUMNS = ["at_risk", "events", "survival", "se"]


def reference(t, e, entry=None):
    """Independent route: sort once, and count risk sets with searchsorted rather than boolean masks."""
    t, e = np.asarray(t, dtype=float), np.asarray(e).astype(bool)
    entry = np.zeros_like(t) if entry is None else np.asarray(entry, dtype=float)
    times = np.unique(t[e])
    exits, entries = np.sort(t), np.sort(entry)
    n = (len(t) - np.searchsorted(exits, times, side="left")) - (len(t) - np.searchsorted(entries, times, side="left"))
    d = np.array([np.count_nonzero(t[e] == u) for u in times])
    s = np.cumprod(1 - d / n)
    with np.errstate(divide="ignore"):
        g = np.cumsum(np.where(n > d, d / (n * (n - d)), np.inf))
    return pd.DataFrame({"at_risk": n, "events": d, "survival": s, "se": s * np.sqrt(g)}, index=pd.Index(times, name="time"))


def table(s, args, label):
    got = s.call("kaplan_meier", *args)
    expect.true(isinstance(got, pd.DataFrame), f"`kaplan_meier({label})` should return a DataFrame, but it returned {short(got)}.")
    expect.equal(list(got.columns), COLUMNS, what=f"list(kaplan_meier({label}).columns)")
    expect.equal(got.index.name, "time", what=f"kaplan_meier({label}).index.name")
    return got


def agree(got, want, label, se=True):
    expect.equal(len(got), len(want), what=f"len(kaplan_meier({label}))")
    expect.true(np.allclose(got.index.to_numpy(float), want.index.to_numpy()), f"`kaplan_meier({label}).index` should be the distinct event times, ascending.")
    expect.true(np.array_equal(got["at_risk"].to_numpy(), want["at_risk"].to_numpy()),
                f"`kaplan_meier({label})[\"at_risk\"]` is wrong at the time {want.index[np.argmax(got['at_risk'].to_numpy() != want['at_risk'].to_numpy())]:.4g}.")
    expect.true(np.array_equal(got["events"].to_numpy(), want["events"].to_numpy()), f"`kaplan_meier({label})[\"events\"]` is wrong.")
    expect.true(np.allclose(got["survival"].to_numpy(), want["survival"].to_numpy(), rtol=1e-10, atol=1e-12), f"`kaplan_meier({label})[\"survival\"]` is wrong.")
    if se:
        finite = np.isfinite(want["se"].to_numpy())
        expect.true(np.allclose(got["se"].to_numpy()[finite], want["se"].to_numpy()[finite], rtol=1e-9, atol=1e-12), f"`kaplan_meier({label})[\"se\"]` is wrong.")


@check("Five companies by hand", concept="stat.censoring",
       feedback="At each event time, divide the events by everyone still being followed, including anyone censored at that "
       "very time, and multiply the running survival by one minus that share.")
def by_hand(s):
    got = table(s, ([2, 3, 3, 5, 8], [1, 1, 0, 1, 0]), "[2, 3, 3, 5, 8], [1, 1, 0, 1, 0]")
    expect.equal(got["at_risk"].tolist(), [5, 4, 2], what='kaplan_meier(...)["at_risk"].tolist()')
    expect.true(np.allclose(got["survival"], [0.8, 0.6, 0.3]), f'`kaplan_meier(...)["survival"]` should be 0.8, 0.6 and 0.3, but it is {got["survival"].tolist()}.')


@check("Agrees with scipy.stats.ecdf, Greenwood included", concept="stat.survival_function",
       feedback="The survival is the running product of (1 - d / n); Greenwood's variance is the survival squared times the "
       "running sum of d / (n (n - d)), and the standard error its square root.")
def scipy_agrees(s):
    rng = np.random.default_rng(20261281)
    t = np.round(rng.exponential(5, 300), 1) + 0.1      # positive times, rounded so that some tie
    c = np.round(rng.uniform(0, 12, 300), 1) + 0.1
    e = t <= c
    d = np.minimum(t, c)
    got = table(s, (d, e), "300 simulated lives, rounded so that times tie")
    res = stats.ecdf(stats.CensoredData(uncensored=d[e], right=d[~e]))
    times, probs = res.sf.quantiles, res.sf.probabilities
    events_at = np.isin(times, d[e])
    expect.true(np.allclose(got["survival"].to_numpy(), probs[events_at], atol=1e-12), "`kaplan_meier` should match scipy's Kaplan-Meier at every event time.")
    ci = res.sf.confidence_interval(0.95)
    z = stats.norm.ppf(0.975)
    width = (ci.high.probabilities - ci.low.probabilities)[events_at] / (2 * z)
    inside = (ci.low.probabilities[events_at] > 0) & (ci.high.probabilities[events_at] < 1)
    expect.true(np.allclose(got["se"].to_numpy()[inside], width[inside], rtol=1e-6), "`kaplan_meier(...)[\"se\"]` should be Greenwood's standard error, as scipy's confidence interval uses.")


@check("The screening database, ignoring entry", concept="stat.censoring",
       feedback="Age at exit is years from listing to delisting, or to 30 October 2026 for a company still listed, which "
       "is censored there.")
def naive(s):
    agree(table(s, (EXIT, EVENT), "exit ages, delisted"), reference(EXIT, EVENT), "exit ages, delisted")


@check("The screening database, with delayed entry", concept="stat.population_sample",
       feedback="A company is at risk at age t only if the database had already seen it: entry < t <= exit. Companies "
       "listed before 2021 enter at the age they had on 1 January 2021.")
def delayed(s):
    agree(table(s, (EXIT, EVENT, ENTRY), "exit ages, delisted, entry ages"), reference(EXIT, EVENT, ENTRY), "exit ages, delisted, entry ages")


@check("Late entrants join the risk set only when seen", category="edge", concept="stat.censoring",
       feedback="A subject whose entry time is at or after an event time is not at risk then: the condition is entry < t, "
       "strictly.")
def late(s):
    got = table(s, ([4, 6, 7, 9], [1, 1, 0, 1], [0, 4, 5, 0]), "four subjects, two entering late")
    expect.equal(got["at_risk"].tolist(), [2, 3, 1], what='kaplan_meier(four subjects, two entering late)["at_risk"].tolist()')


@check("Survival can reach zero", category="edge", concept="stat.survival_function",
       feedback="When every subject still at risk has the event, the survival falls to exactly zero; it never rises and "
       "never leaves [0, 1].")
def to_zero(s):
    got = table(s, ([1.0, 2.0, 3.0], [1, 1, 1]), "[1.0, 2.0, 3.0], [1, 1, 1]")
    expect.true(np.allclose(got["survival"], [2 / 3, 1 / 3, 0.0]), f'`kaplan_meier(...)["survival"]` should be 2/3, 1/3 and 0, but it is {got["survival"].tolist()}.')


@check("Booleans or integers, lists or arrays; nothing changed", category="quality", concept="stat.survival_function",
       feedback="Convert the events with astype(bool) so that 1/0 and True/False behave the same, and never sort or "
       "overwrite the caller's arrays.")
def inputs(s):
    a = table(s, ([2, 3, 3, 5, 8], [True, True, False, True, False]), "booleans")
    b = table(s, (np.array([2.0, 3, 3, 5, 8]), np.array([1, 1, 0, 1, 0])), "arrays")
    expect.true(np.allclose(a["survival"], b["survival"]), "Booleans and integers should give the same estimate.")
    s.expect_no_mutation("kaplan_meier", EXIT[:300].copy(), EVENT[:300].copy(), ENTRY[:300].copy())

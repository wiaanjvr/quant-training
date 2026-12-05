import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

ENV = pd.read_csv("regime_change_market.csv", parse_dates=["date"]).set_index("date")["index"]
V1 = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
FIELDS = {"exceedances": "number", "binomial_p": "number", "kupiec_p": "number", "average_loss": "number",
          "average_var": "number", "note_var": "number", "note_es": "number", "pair_var": "number", "pair_es": "number",
          "var_subadditive": "bool", "es_subadditive": "bool"}
NOTE = ([50_000, -600_000], [0.96, 0.04])
PAIR = ([100_000, -550_000, -1_200_000], [0.96 ** 2, 2 * 0.96 * 0.04, 0.04 ** 2])


def reference(levels):
    """Month ends found by comparing each date's month with the next date's; sigma written out."""
    dates = list(levels.index)
    ends = [d for d, nxt in zip(dates, dates[1:] + [None]) if nxt is None or (nxt.year, nxt.month) != (d.year, d.month)]
    x = levels.to_numpy(dtype=float)
    pos = {d: i for i, d in enumerate(dates)}
    z = stats.norm.ppf(0.95)
    rows = {}
    for prev, end in zip(ends[:-1], ends[1:]):
        i = pos[prev]
        if i < 250:
            continue
        r = x[i - 249: i + 1] / x[i - 250: i] - 1
        sd = math.sqrt(((r - r.mean()) ** 2).sum() / 249)
        var = z * sd * math.sqrt(21)
        ret = x[pos[end]] / x[i] - 1
        rows[end] = (var, ret, ret < -var)
    return rows


def backtest(s, levels, label):
    got = s.call("monthly_var_backtest", levels)
    expect.true(isinstance(got, pd.DataFrame) and {"var", "return", "exceedance"} <= set(got.columns),
                f"`monthly_var_backtest({label})` should return a DataFrame with columns var, return and exceedance; it "
                f"returned {short(got)}.")
    ref = reference(levels)
    expect.true([pd.Timestamp(d) for d in got.index] == list(ref),
                f"`monthly_var_backtest({label})` should have one row per month end from {list(ref)[0].date()} (the first "
                f"month that begins with 250 returns known) to {list(ref)[-1].date()}: {len(ref)} rows. It has {len(got)}, "
                f"starting {got.index[0] if len(got) else None}.")
    for d, (var, ret, exc) in ref.items():
        expect.close(float(got.loc[d, "var"]), var, rel=1e-9, what=f"monthly_var_backtest({label}).loc['{d.date()}', 'var']")
        expect.close(float(got.loc[d, "return"]), ret, rel=1e-9, tol=1e-12,
                     what=f"monthly_var_backtest({label}).loc['{d.date()}', 'return']")
        expect.equal(bool(got.loc[d, "exceedance"]), exc, what=f"monthly_var_backtest({label}).loc['{d.date()}', 'exceedance']")


def ref_discrete(outcomes, probs, c):
    """Expand to the worst (1 - c) of probability directly, outcome by outcome."""
    pairs = sorted(zip([-o for o in outcomes], probs), reverse=True)        # largest loss first
    need, total, var = 1 - c, 0.0, None
    for loss, p in pairs:
        take = min(p, need)
        total += take * loss
        need -= take
        if need <= 1e-15:
            var = loss
            break
    # VaR: the smallest loss whose cumulative probability (from the smallest loss up) reaches c
    cum = 0.0
    for loss, p in sorted(zip([-o for o in outcomes], probs)):
        cum += p
        if cum >= c - 1e-12:
            var = loss
            break
    return var, total / (1 - c)


@check("The replay through the regime-change history", concept="risk.var_backtesting",
       feedback="For each month end after the first 250 returns: the forecast uses only the 250 daily returns up to the "
       "previous month end (z at 95% x sample sd x sqrt(21)); the month's return runs from the previous month end's level "
       "to this one's; an exceedance is a return below minus the forecast.")
def replay(s):
    backtest(s, ENV, "regime_change_levels")


@check("The same model on another history", category="edge", concept="risk.var_backtesting",
       feedback="Nothing in the backtest may depend on one particular history: the firm's own index runs on the same "
       "calendar but has different levels.")
def other_history(s):
    backtest(s, V1, "index_levels")


@check("A history that starts mid-month", category="edge", concept="risk.var_definition",
       feedback="A month qualifies only when at least 250 daily returns are known at its start, the previous month end, "
       "counting the return on that day; with a history that starts in the middle of a month, count them, do not assume "
       "a year of calendar months.")
def first_month(s):
    rng = np.random.default_rng(20270103)
    dates = pd.bdate_range("2021-03-17", "2022-06-30")
    levels = pd.Series(100 * np.cumprod(1 + rng.normal(0.0002, 0.011, len(dates))), index=dates)
    backtest(s, levels, "a history starting on 17 March 2021")


@check("FINDINGS: four months in twelve, and how bad", concept="risk.expected_shortfall",
       feedback="Count exceedances in the twelve forecasts from the month ending 2025-06-30 to the one ending 2026-05-29; "
       "the exact p-value is P(X >= x) for Binomial(12, 0.05); the average loss and the average forecast are both taken "
       "over the exceedance months only.")
def findings_backtest(s):
    found = s.findings(FIELDS)
    ref = {d: v for d, v in reference(ENV).items() if pd.Timestamp("2025-06-30") <= d <= pd.Timestamp("2026-05-29")}
    hits = [v for v in ref.values() if v[2]]
    x = len(hits)
    expect.equal(int(found["exceedances"]), x, what='FINDINGS["exceedances"]')
    expect.close(found["binomial_p"], stats.binom.sf(x - 1, 12, 0.05), rel=1e-9, what='FINDINGS["binomial_p"]')
    ph = x / 12
    lr = -2 * ((12 - x) * math.log(0.95) + x * math.log(0.05) - (12 - x) * math.log(1 - ph) - x * math.log(ph))
    expect.close(found["kupiec_p"], stats.chi2.sf(lr, 1), rel=1e-9, what='FINDINGS["kupiec_p"]')
    expect.close(found["average_loss"], -np.mean([h[1] for h in hits]), rel=1e-9, what='FINDINGS["average_loss"]')
    expect.close(found["average_var"], np.mean([h[0] for h in hits]), rel=1e-9, what='FINDINGS["average_var"]')


@check("VaR and ES of a known distribution", concept="risk.coherence",
       feedback="VaR is the smallest loss whose cumulative probability reaches the confidence (negative when even that "
       "outcome is a gain); ES averages the worst 1 - c of probability, the VaR outcome taking only what is needed.")
def discrete(s):
    for outcomes, probs, c, label in ((*NOTE, 0.95, "one note"), (*PAIR, 0.95, "the pair"), (*PAIR, 0.99, "the pair at 99%"),
                                       ([-30.0, 20.0, -10.0, 5.0, 0.0], [0.03, 0.40, 0.05, 0.32, 0.20], 0.95, "five outcomes out of order")):
        got = s.call("discrete_var_es", outcomes, probs, c)
        expect.true(isinstance(got, tuple) and len(got) == 2, f"`discrete_var_es({label})` should return (var, es); it "
                    f"returned {short(got)}.")
        var, es = ref_discrete(outcomes, probs, c)
        expect.close(float(got[0]), var, rel=1e-9, tol=1e-9, what=f"discrete_var_es({label})[0]")
        expect.close(float(got[1]), es, rel=1e-9, tol=1e-9, what=f"discrete_var_es({label})[1]")


@check("FINDINGS: where VaR fails coherence", concept="risk.coherence",
       feedback="Compare the pair's measure with twice one note's: VaR says each note alone is a gain and the pair a loss "
       "of 550,000, which is not subadditive; ES charges the pair less than the two notes together.")
def findings_coherence(s):
    found = s.findings(FIELDS)
    note, pair = ref_discrete(*NOTE, 0.95), ref_discrete(*PAIR, 0.95)
    for key, value in (("note_var", note[0]), ("note_es", note[1]), ("pair_var", pair[0]), ("pair_es", pair[1])):
        expect.close(found[key], value, rel=1e-9, what=f'FINDINGS["{key}"]')
    expect.equal(bool(found["var_subadditive"]), False, what='FINDINGS["var_subadditive"]')
    expect.equal(bool(found["es_subadditive"]), True, what='FINDINGS["es_subadditive"]')


@check("The inputs are left as they were", category="quality", concept="risk.historical_var",
       feedback="Group, sort and slice into new objects; the levels and lists you were given must come back unchanged.")
def no_mutation(s):
    s.expect_no_mutation("monthly_var_backtest", ENV.copy())
    s.expect_no_mutation("discrete_var_es", [-30.0, 20.0, -10.0, 5.0, 0.0], [0.03, 0.40, 0.05, 0.32, 0.20], 0.95)

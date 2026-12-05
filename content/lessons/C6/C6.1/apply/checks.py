import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

LEVELS = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
REGIMES = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
RETURNS = LEVELS.pct_change().iloc[1:]
COLUMNS = ["full_history", "rolling_63", "rolling_21", "ewma"]
FIELDS = {"friday_full": "number", "friday_ewma": "number", "friday_full_log": "number", "storm_full": "number", "storm_ewma": "number",
          "spell_volatility": "number", "ewma_days": "number", "rolling_63_days": "number", "squared_autocorr": "number",
          "clustering": "bool", "pack": ("full history", "EWMA alongside the full history", "21-day window only")}


def reference(levels):
    """Each estimator written out on numpy arrays, independently of pandas' rolling machinery."""
    x = levels.to_numpy(dtype=float)
    r = x[1:] / x[:-1] - 1
    n = len(r)
    out = {c: np.full(n, np.nan) for c in COLUMNS}
    var = None
    for t in range(n):
        if t >= 1:
            out["full_history"][t] = r[: t + 1].std(ddof=1) * math.sqrt(252)
        for w, c in ((63, "rolling_63"), (21, "rolling_21")):
            if t >= w - 1:
                out[c][t] = r[t - w + 1: t + 1].std(ddof=1) * math.sqrt(252)
        var = r[t] ** 2 if var is None else 0.94 * var + 0.06 * r[t] ** 2
        out["ewma"][t] = math.sqrt(252 * var)
    return pd.DataFrame(out, index=levels.index[1:])


REF = reference(LEVELS)


def spell_volatility():
    labels = [REGIMES[d] for d in RETURNS.index]
    i = list(RETURNS.index).index(pd.Timestamp("2025-10-13"))
    j = i
    while j + 1 < len(labels) and labels[j + 1] == labels[i]:
        j += 1
    return float(np.std(RETURNS.to_numpy()[i: j + 1], ddof=1) * math.sqrt(252))


def panel(s, levels, label):
    got = s.call("volatility_panel", levels)
    expect.true(isinstance(got, pd.DataFrame) and set(COLUMNS) <= set(got.columns),
                f"`volatility_panel({label})` should return a DataFrame with the columns {', '.join(COLUMNS)}; it returned "
                f"{short(got)}.")
    expect.true(got.index.equals(levels.index[1:]),
                f"`volatility_panel({label})` should be indexed by the return dates: every date of `levels` except the "
                f"first ({len(levels) - 1} rows). It has {len(got)} rows starting {got.index[0]}.")
    return got


def agrees(got, ref, label):
    for c in COLUMNS:
        a, e = got[c].to_numpy(dtype=float), ref[c].to_numpy(dtype=float)
        expect.true((np.isnan(a) == np.isnan(e)).all(),
                    f"`volatility_panel({label})['{c}']` should be NaN on exactly {int(np.isnan(e).sum())} dates (where its "
                    f"window is not yet full); it is NaN on {int(np.isnan(a).sum())}.")
        worst = int(np.nanargmax(np.abs(a - e)))
        expect.close(a[worst], e[worst], rel=1e-9, tol=1e-12,
                     what=f"volatility_panel({label})['{c}'] on {ref.index[worst].date()}")


@check("Four estimates on every return date", concept="risk.volatility_estimation",
       feedback="Annualise each with sqrt(252): the expanding sample standard deviation (NaN on the first return date), the "
       "63- and 21-day rolling ones (ddof=1, NaN until full), and the firm's EWMA seeded with the first squared return.")
def index_panel(s):
    agrees(panel(s, LEVELS, "levels"), REF, "levels")


@check("Nothing in the panel is known before it happens; the levels are unchanged", category="edge",
       concept="risk.volatility_estimation",
       feedback="The value for a date may use only the levels up to that date, and `levels` must come back as it was given.")
def no_lookahead(s):
    s.expect_no_lookahead("volatility_panel", LEVELS)
    s.expect_no_mutation("volatility_panel", LEVELS.copy())


@check("Another market: the same estimators", category="edge", concept="risk.ewma",
       feedback="The panel must work on any series of levels, not only the firm's index: nothing about it may depend on "
       "these particular dates.")
def other_market(s):
    rng = np.random.default_rng(20261203)
    levels = pd.Series(250 * np.cumprod(1 + rng.normal(0.0003, 0.012, 300)),
                       index=pd.bdate_range("2019-03-01", periods=300))
    agrees(panel(s, levels, "other_levels"), reference(levels), "other_levels")


@check("Days to reach a level", concept="risk.ewma",
       feedback="Count the start date as day 1 and look only from `start` onwards; a column that never reaches the level "
       "gives None, not 0 or NaN.")
def reach(s):
    got = s.call("days_to_reach", REF.copy(), "2025-10-13", 0.20)
    expect.true(isinstance(got, dict) and set(got) == set(COLUMNS),
                f"`days_to_reach(panel, '2025-10-13', 0.20)` should return a dict keyed by the panel's columns; it returned "
                f"{short(got)}.")
    expect.equal(got, {"full_history": None, "rolling_63": 22, "rolling_21": 2, "ewma": 1},
                 what="days_to_reach(panel, '2025-10-13', 0.20)")


@check("A level reached on the start date, and one never reached", category="edge", concept="risk.volatility_estimation",
       feedback="A value at or above the level on `start` itself is day 1; values before `start` do not count.")
def reach_edges(s):
    toy = pd.DataFrame({"a": [0.30, 0.10, 0.12, 0.25], "b": [0.05, 0.05, 0.06, 0.07]},
                       index=pd.bdate_range("2026-02-02", periods=4))
    expect.equal(s.call("days_to_reach", toy, "2026-02-03", 0.12), {"a": 2, "b": None},
                 what="days_to_reach(toy, '2026-02-03', 0.12)")
    expect.equal(s.call("days_to_reach", toy, "2026-02-05", 0.25), {"a": 1, "b": None},
                 what="days_to_reach(toy, '2026-02-05', 0.25)")


@check("FINDINGS: before and during the storm", concept="risk.volatility_estimation",
       feedback="Read the panel on 2025-10-10 and 2025-10-24. The spell's realised volatility is the sample standard "
       "deviation of its returns, annualised: the run of high_volatility days starting on 13 October, and no other.")
def findings_dates(s):
    found = s.findings(FIELDS)
    for key, (day, col) in {"friday_full": ("2025-10-10", "full_history"), "friday_ewma": ("2025-10-10", "ewma"),
                            "storm_full": ("2025-10-24", "full_history"), "storm_ewma": ("2025-10-24", "ewma")}.items():
        expect.close(found[key], REF.loc[day, col], rel=1e-9, what=f'FINDINGS["{key}"]')
    expect.close(found["spell_volatility"], spell_volatility(), rel=1e-9, what='FINDINGS["spell_volatility"]')
    expect.equal(int(found["ewma_days"]), 1, what='FINDINGS["ewma_days"]')
    expect.equal(int(found["rolling_63_days"]), 22, what='FINDINGS["rolling_63_days"]')


@check("FINDINGS: log returns change nothing that matters", category="numerical", concept="port.log_returns",
       feedback="ln(1 + r) for every return up to 10 October 2025, then the same sample standard deviation times sqrt(252): "
       "for daily data it differs from the simple-return figure by far less than the figure's own uncertainty.")
def findings_log(s):
    found = s.findings(FIELDS)
    x = np.log1p(RETURNS.loc[:"2025-10-10"].to_numpy())
    expected = float(x.std(ddof=1) * math.sqrt(252))
    expect.close(found["friday_full_log"], expected, rel=1e-9, what='FINDINGS["friday_full_log"]')
    expect.true(abs(found["friday_full_log"] - found["friday_full"]) < 0.002,
                'FINDINGS["friday_full_log"] and FINDINGS["friday_full"] should be within a few hundredths of a point of '
                "each other: is one of them annualised differently?")


@check("FINDINGS: the case for a reacting estimate", concept="risk.volatility_clustering",
       feedback="The lag-1 autocorrelation of squared returns (Series.autocorr) over all 782 returns, against the band "
       "1.96 / sqrt(782). Clustering justifies a reacting estimate, and a long-run figure still belongs beside it.")
def findings_case(s):
    found = s.findings(FIELDS)
    x = (RETURNS ** 2).to_numpy()
    rho = float(np.corrcoef(x[1:], x[:-1])[0, 1])
    expect.close(found["squared_autocorr"], rho, rel=1e-9, what='FINDINGS["squared_autocorr"]')
    expect.equal(bool(found["clustering"]), abs(rho) > 1.96 / math.sqrt(len(x)), what='FINDINGS["clustering"]')
    expect.true(found["pack"] == "EWMA alongside the full history",
                'FINDINGS["pack"]: the full history is precise about a mix of past markets and slow to see a new one; a '
                "21-day window drops each shock all at once. Which choice tells the partners both what volatility is now "
                "and what it has been?")

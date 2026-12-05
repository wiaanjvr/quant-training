import numpy as np
import pandas as pd

from qcheck import check, expect, short

VALUES = pd.read_csv("model_values.csv", parse_dates=["date"]).set_index("date")
COLUMNS = ["max_drawdown", "peak", "trough", "recovery", "days_under_water", "longest_days", "current_drawdown",
           "under_water"]
FIELDS = {"growth_days": "number", "cautious_days": "number",
          "longest": ("cautious", "income", "balanced", "growth", "flagship"), "under_water_now": "number",
          "growth_current": "number",
          "headline": ("volatility", "maximum drawdown", "maximum drawdown with time under water")}


def ref_row(column):
    """Independent: positions at the running peak, episodes as the gaps between them (C6 sheet section 6)."""
    v = column.dropna()
    x, dates = v.to_numpy(dtype=float), v.index
    dd = x / np.maximum.accumulate(x) - 1
    at_peak = np.flatnonzero(dd == 0)
    found = []
    for k, p in enumerate(at_peak):
        nxt = at_peak[k + 1] if k + 1 < len(at_peak) else None
        end = nxt if nxt is not None else len(x)
        if end - p > 1:
            trough = p + 1 + int(np.argmin(dd[p + 1:end]))
            found.append((p, trough, nxt, dd[trough], (nxt if nxt is not None else len(x) - 1) - p))
    row = {"max_drawdown": 0.0, "peak": pd.NaT, "trough": pd.NaT, "recovery": pd.NaT, "days_under_water": 0,
           "longest_days": 0, "current_drawdown": float(dd[-1]), "under_water": bool(dd[-1] < 0)}
    if found:
        depths = [f[3] for f in found]
        p, t, r, depth, duration = found[int(np.argmin(depths))]
        row.update({"max_drawdown": float(depth), "peak": dates[p], "trough": dates[t],
                    "recovery": dates[r] if r is not None else pd.NaT, "days_under_water": duration,
                    "longest_days": max(f[4] for f in found)})
    return row


def report(s, values, label):
    got = s.call("drawdown_report", values)
    expect.true(isinstance(got, pd.DataFrame) and all(c in got.columns for c in COLUMNS),
                f"`drawdown_report({label})` should return a DataFrame with the columns {', '.join(COLUMNS)}; it returned "
                f"{short(got)}.")
    expect.true(list(got.index) == list(values.columns),
                f"`drawdown_report({label})` should have one row per column of `values`, in the same order "
                f"({list(values.columns)}); its index is {list(got.index)}.")
    return got


def agrees(got, values, label):
    for name in values.columns:
        ref = ref_row(values[name])
        for c in COLUMNS:
            a, e = got.loc[name, c], ref[c]
            what = f"drawdown_report({label}).loc['{name}', '{c}']"
            if c in ("peak", "trough", "recovery"):
                expect.true((pd.isna(a) and pd.isna(e)) or (not pd.isna(a) and not pd.isna(e) and pd.Timestamp(a) == e),
                            f"`{what}` should be {'NaT' if pd.isna(e) else e.date()}, but it is {a}.")
            elif c in ("max_drawdown", "current_drawdown"):
                expect.close(float(a), e, rel=1e-12, tol=1e-15, what=what)
            elif c == "under_water":
                expect.equal(bool(a), e, what=what)
            else:
                expect.true(not pd.isna(a), f"`{what}` should be {e} business days, but it is missing.")
                expect.equal(int(a), int(e), what=what)


@check("The five model portfolios", concept="risk.max_drawdown",
       feedback="For each portfolio: its deepest episode (first if tied) with peak, trough and recovery dates and its time "
       "under water (recovery - peak, or last date - peak if still under water); the longest time under water of any "
       "episode; and the drawdown on the last date.")
def models(s):
    agrees(report(s, VALUES, "values"), VALUES, "values")


@check("Portfolios that never fall, or launch late", category="edge", concept="risk.max_drawdown",
       feedback="A portfolio that never falls has a maximum drawdown of 0.0, NaT dates and zero durations; a late launch "
       "starts at its first value, which is its first peak.")
def edges(s):
    frame = pd.DataFrame({"steady": 100 * 1.0001 ** np.arange(len(VALUES))}, index=VALUES.index)
    frame["late"] = np.where(np.arange(len(frame)) < 500, np.nan, VALUES["growth"].to_numpy())
    agrees(report(s, frame, "other_portfolios"), frame, "other_portfolios")


@check("A market that never recovers", category="edge", concept="risk.max_drawdown",
       feedback="An alternative history of the index fell for most of three years: its deepest episode is still open, so "
       "recovery is NaT and the time under water counts to the last date.")
def bear(s):
    m = pd.read_csv("bear_market.csv", parse_dates=["date"]).set_index("date")["index"]
    frame = pd.DataFrame({"bear_index": m.to_numpy()}, index=VALUES.index)
    agrees(report(s, frame, "bear_index_values"), frame, "bear_index_values")


@check("Two equally deep falls: the first is reported", category="edge", concept="fin.drawdown",
       feedback="When two episodes reach exactly the same depth, report the first one's dates; a value back exactly at its "
       "peak ends an episode; and the longest time under water may belong to a different episode from the deepest.")
def ties(s):
    frame = pd.DataFrame({"twice": [100.0, 80.0, 100.0, 125.0, 100.0, 110.0, 125.0, 124.0]},
                         index=pd.bdate_range("2026-03-02", periods=8))
    agrees(report(s, frame, "twice"), frame, "twice")


@check("FINDINGS for the five models", concept="risk.max_drawdown",
       feedback="Read FINDINGS from your table: the two durations, the model with the longest time under water, how many "
       "are below zero on the last date, and Growth's drawdown on 30 October 2026.")
def findings(s):
    found = s.findings(FIELDS)
    refs = {name: ref_row(VALUES[name]) for name in VALUES.columns}
    expect.equal(int(found["growth_days"]), refs["growth"]["days_under_water"], what='FINDINGS["growth_days"]')
    expect.equal(int(found["cautious_days"]), refs["cautious"]["days_under_water"], what='FINDINGS["cautious_days"]')
    expect.equal(found["longest"], max(refs, key=lambda k: refs[k]["longest_days"]), what='FINDINGS["longest"]')
    expect.equal(int(found["under_water_now"]), sum(r["under_water"] for r in refs.values()),
                 what='FINDINGS["under_water_now"]')
    expect.close(found["growth_current"], refs["growth"]["current_drawdown"], rel=1e-9, what='FINDINGS["growth_current"]')


@check("What clients should see first", concept="risk.drawdown_distribution",
       feedback="Clients ring about how far they fell and how long they stayed down. Cautious fell a third as far as Growth "
       "and was under water for more than a year: depth alone would hide that, and volatility hides both.")
def headline(s):
    found = s.findings(FIELDS)
    expect.true(found["headline"] == "maximum drawdown with time under water",
                'FINDINGS["headline"]: which choice tells a client both how far and how long?')


@check("The values are left as they were", category="quality", concept="ds.numpy_vectorisation",
       feedback="Work on new objects: dropping, filling or sorting the DataFrame you were given changes the caller's data.")
def no_mutation(s):
    s.expect_no_mutation("drawdown_report", VALUES.copy())

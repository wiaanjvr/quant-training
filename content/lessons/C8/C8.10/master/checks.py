import numpy as np
import pandas as pd

from qcheck import backtest, check, expect, short

CURVES = pd.read_csv("yield_curves.csv", parse_dates=["date"])
RF = CURVES[(CURVES["currency"] == "USD") & (CURVES["tenor"] == "3M")].set_index("date")["yield"] / 252
NAMES = ("bear", "calm_bull", "high_volatility", "regime_change", "rate_shock", "liquidity_crisis")
MARKETS = {"v1": (pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"],
                  pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"])}
for _n in NAMES:
    _m = pd.read_csv(f"{_n}_market.csv", parse_dates=["date"]).set_index("date")
    MARKETS[_n] = (_m["index"], _m["regime"])
STRESS = {"bear", "high_volatility"}
FIELDS = {"spells": "number", "median_lag": "number", "max_lag": "number", "undetected": "number", "false_alarm_share": "number",
          "switch_better_sharpe": "number", "switch_smaller_drawdown": "number", "regime_known_at_the_time": "bool",
          "explanation": "text"}


def flags_of(lv):
    v = lv.to_numpy()
    r = np.r_[np.nan, v[1:] / v[:-1] - 1]
    out = {}
    for i in range(63 - 1 if 63 - 1 > 21 else 21, len(v)):
        vol = np.std(r[i - 20:i + 1], ddof=1) * np.sqrt(252)
        out[lv.index[i]] = int(vol > 0.20 or v[i] / v[i - 62:i + 1].mean() < 1)
    return pd.Series(out)


def ref_lags(flags, labels):
    lab = labels.sort_index()
    s = lab.isin(STRESS).to_numpy()
    rows, k = [], 0
    while k < len(s):
        if not s[k]:
            k += 1
            continue
        j = k
        while j + 1 < len(s) and s[j + 1]:
            j += 1
        a, b = lab.index[k], lab.index[j]
        if a >= flags.index[0]:
            inside = flags[(flags.index >= a) & (flags.index <= b)].to_numpy()
            hit = np.flatnonzero(inside == 1)
            rows.append({"start": a, "end": b, "days": j - k + 1, "lag": float(hit[0]) if len(hit) else np.nan})
        k = j + 1
    return pd.DataFrame(rows, columns=["start", "end", "days", "lag"])


TABLES, FL, LB, BETTER, SMALLER = [], [], [], 0, 0
for _name, (_lv, _lab) in MARKETS.items():
    _f = flags_of(_lv)
    TABLES.append(ref_lags(_f, _lab))
    FL.append(_f.to_numpy() == 1)
    LB.append(_lab.reindex(_f.index).isin(STRESS).to_numpy())
    _r = _lv.pct_change().iloc[1:]
    _w = _r[_r.index > _f.index[0]].to_frame("INDEX")
    _a = backtest(pd.DataFrame({"INDEX": 1.0 - _f}), _w, 0.0, risk_free=RF.reindex(_w.index))
    _b = backtest(pd.DataFrame({"INDEX": [1.0]}, index=[_f.index[0]]), _w, 0.0, risk_free=RF.reindex(_w.index))
    BETTER += _a["sharpe"] > _b["sharpe"]
    SMALLER += _a["max_drawdown"] > _b["max_drawdown"]
ALL = pd.concat([t for t in TABLES if len(t)], ignore_index=True)
FLAGGED, LABELLED = np.concatenate(FL), np.concatenate(LB)
FALSE = float((~LABELLED[FLAGGED]).mean())


def same_lags(s, flags, labels, label):
    got = s.call("detection_lags", flags, labels)
    ref = ref_lags(flags, labels)
    expect.true(isinstance(got, pd.DataFrame) and {"start", "end", "days", "lag"} <= set(got.columns),
                f"`detection_lags({label})` should return a DataFrame with start, end, days and lag; it returned {short(got)}.")
    expect.equal(len(got), len(ref), what=f"len(detection_lags({label}))")
    g = got.reset_index(drop=True)
    expect.true(list(pd.DatetimeIndex(g["start"])) == list(ref["start"]) and list(pd.DatetimeIndex(g["end"])) == list(ref["end"]),
                f"`detection_lags({label})` should list the spells {[(a.date(), b.date()) for a, b in zip(ref['start'], ref['end'])]}.")
    expect.true(np.array_equal(g["days"].to_numpy(float), ref["days"].to_numpy(float)), f"`detection_lags({label})['days']` should be {ref['days'].tolist()}.")
    expect.true(np.allclose(g["lag"].to_numpy(float), ref["lag"].to_numpy(float), equal_nan=True),
                f"`detection_lags({label})['lag']` should be {ref['lag'].tolist()} (NaN for a spell never flagged).")


@check("detection_lags on the firm's market", concept="qr.regime_caveats",
       feedback="A spell is a run of consecutive days labelled bear or high_volatility; keep spells that start on or after "
       "the first flag date; lag counts the rows from the spell's first day to its first flagged day (0 if flagged at once).")
def lags_v1(s):
    lv, lab = MARKETS["v1"]
    same_lags(s, flags_of(lv), lab, "flags, labels")


@check("FINDINGS: how quickly the flag found the stress", concept="qr.regime_indicators",
       feedback="Pool the spells of all seven markets (the firm's and the six environments, each with its own labels and "
       "flags): their number, the median and the largest lag, and how many were never flagged.")
def findings_lags(s):
    f = s.findings(FIELDS)
    expect.close(f["spells"], len(ALL), tol=0, what='FINDINGS["spells"]')
    expect.close(f["median_lag"], float(ALL["lag"].median()), kind="numerical", what='FINDINGS["median_lag"]')
    expect.close(f["max_lag"], float(ALL["lag"].max()), kind="numerical", what='FINDINGS["max_lag"]')
    expect.close(f["undetected"], int(ALL["lag"].isna().sum()), tol=0, what='FINDINGS["undetected"]')


@check("FINDINGS: false alarms", concept="prob.conditional",
       feedback="Over all seven markets' flagged days pooled: the share whose label is neither bear nor high_volatility.")
def findings_false(s):
    f = s.findings(FIELDS)
    expect.close(f["false_alarm_share"], FALSE, kind="numerical", what='FINDINGS["false_alarm_share"]')


@check("FINDINGS: switching on each market", concept="qr.regime_conditional",
       feedback="On each market, the switching weights and holding through the engine from the day after its first flag, "
       "cash at the USD 3M yield / 252: how many of the seven had a higher Sharpe ratio and a smaller worst fall switching.")
def findings_switch(s):
    f = s.findings(FIELDS)
    expect.close(f["switch_better_sharpe"], BETTER, tol=0, what='FINDINGS["switch_better_sharpe"]')
    expect.close(f["switch_smaller_drawdown"], SMALLER, tol=0, what='FINDINGS["switch_smaller_drawdown"]')


@check("The verdict follows from the evidence", concept="qr.regime_caveats",
       feedback="A flag is what could be known; the label is what is known afterwards. Ask whether the flag ever told the "
       "firm the label, and how often it was wrong.")
def verdict(s):
    f = s.findings(FIELDS)
    expect.true(not f["regime_known_at_the_time"], f'`FINDINGS["regime_known_at_the_time"]`: {FALSE:.0%} of flagged days were not stress by the labels, which were never available on the day.')


@check("report.md: findings and limitations, with the figures", concept="qr.regime_caveats",
       feedback="Your code must write report.md with sections headed Findings and Limitations (30 words each at least), "
       "stating the median and largest lag, the false alarm share and the number of markets where switching improved "
       "the Sharpe ratio.")
def report(s):
    s.report(["Findings", "Limitations"])
    s.expect_figures_reported({"the median lag": float(ALL["lag"].median()), "the largest lag": float(ALL["lag"].max()),
                               "the false alarm share": FALSE, "the markets where switching helped": BETTER})


@check("Nothing passed in is changed", category="quality", concept="qr.regime_caveats",
       feedback="Sort and group copies.")
def no_mutation(s):
    lv, lab = MARKETS["v1"]
    s.expect_no_mutation("detection_lags", flags_of(lv), lab.copy())


@check("Hidden check", hidden=True, category="edge", concept="qr.regime_caveats",
       feedback="A hidden check builds labels with a spell that began before the flags, a bear spell running straight into a "
       "high-volatility one, and a spell the flag never catches, in shuffled order: the early spell is left out, the two "
       "adjacent ones are one spell, and the missed one has a lag of NaN.")
def built(s):
    idx = pd.bdate_range("2031-01-01", periods=40)
    names = (["bear"] * 4 + ["calm"] * 6 + ["bear"] * 3 + ["high_volatility"] * 4 + ["bull"] * 8 + ["high_volatility"] * 5
             + ["calm"] * 10)
    labels = pd.Series(names, index=idx)
    flags = pd.Series(0, index=idx[2:])
    flags.loc[idx[14]] = 1
    flags.loc[idx[20]] = 1
    same_lags(s, flags, labels.sample(frac=1.0, random_state=3), "built labels, shuffled")


@check("Hidden check", hidden=True, category="correctness", concept="qr.regime_indicators",
       feedback="A hidden check runs detection_lags on an environment's own flags and labels: spells and lags come from the "
       "arguments, not from the firm's calendar.")
def env(s):
    lv, lab = MARKETS["regime_change"]
    same_lags(s, flags_of(lv), lab, "another market's flags and labels")

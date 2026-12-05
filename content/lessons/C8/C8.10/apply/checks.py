import numpy as np
import pandas as pd

from qcheck import backtest, check, expect, short

LEVELS = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
LABELS = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
CURVES = pd.read_csv("yield_curves.csv", parse_dates=["date"])
RF = CURVES[(CURVES["currency"] == "USD") & (CURVES["tenor"] == "3M")].set_index("date")["yield"] / 252
FIELDS = {k: "number" for k in ("ret_bull", "ret_calm", "ret_bear", "ret_high_vol", "ret_after_flag", "ret_after_no_flag",
                                 "switch_annual", "switch_sharpe", "switch_max_drawdown", "hold_annual", "hold_sharpe",
                                 "hold_max_drawdown")}
FIELDS.update({"flag_protects": "bool", "explanation": "text"})


def ref_flags(lv, vw=21, tw=63, limit=0.20):
    v = lv.to_numpy()
    r = np.r_[np.nan, v[1:] / v[:-1] - 1]
    out = {}
    for i in range(max(vw, tw - 1), len(v)):
        vol = np.std(r[i - vw + 1:i + 1], ddof=1) * np.sqrt(252)
        out[lv.index[i]] = int(vol > limit or v[i] / v[i - tw + 1:i + 1].mean() - 1 < 0)
    return pd.Series(out)


FLAGS = ref_flags(LEVELS)
R = LEVELS.pct_change().iloc[1:]
NEXT = R.reindex(FLAGS.index).shift(-1)
WINDOW = R[R.index > FLAGS.index[0]].to_frame("INDEX")
SWITCH = backtest(pd.DataFrame({"INDEX": 1.0 - FLAGS}), WINDOW, 0.0, risk_free=RF.reindex(WINDOW.index))
HOLD = backtest(pd.DataFrame({"INDEX": [1.0]}, index=[FLAGS.index[0]]), WINDOW, 0.0, risk_free=RF.reindex(WINDOW.index))


def same_weights(s, lv, label, *args):
    got = s.call("switch_weights", lv, *args)
    ref = 1.0 - ref_flags(lv, *args)
    expect.true(isinstance(got, pd.DataFrame) and list(got.columns) == ["INDEX"],
                f"`switch_weights({label})` should return a DataFrame with one column, INDEX; it returned {short(got)}.")
    expect.true(list(pd.DatetimeIndex(got.index)) == list(ref.index), f"`switch_weights({label})` should have one row per indicator date ({len(ref)}, from {ref.index[0].date()}).")
    bad = got["INDEX"].to_numpy(float) != ref.to_numpy(float)
    expect.true(not bad.any(), f"`switch_weights({label})` is wrong on {int(bad.sum())} day(s), the first {ref.index[int(np.argmax(bad))].date() if bad.any() else ''}.")


@check("switch_weights: out of the index after a stress flag", concept="qr.regime_conditional",
       feedback="At each close with indicators: 1 in INDEX when the firm's stress flag is down, 0 when it is up (the "
       "Implement challenge's regime_indicators with the arguments given).")
def weights(s):
    same_weights(s, LEVELS, "levels")


@check("No look-ahead in the switching weights", concept="qr.look_ahead_bias",
       feedback="Each weight is decided at its own close from levels up to then; the engine then earns the next day.")
def auditor(s):
    s.expect_no_lookahead("switch_weights", LEVELS.copy(), 21, 63, 0.20)


@check("FINDINGS: the index's return in each hindsight regime", concept="qr.regime_conditional",
       feedback="Every daily simple return of the index, grouped by the regime label of its own date: the mean times 252.")
def findings_labels(s):
    f = s.findings(FIELDS)
    by = R.groupby(LABELS.reindex(R.index)).mean() * 252
    for key, name in (("ret_bull", "bull"), ("ret_calm", "calm"), ("ret_bear", "bear"), ("ret_high_vol", "high_volatility")):
        expect.close(f[key], by[name], kind="numerical", what=f'FINDINGS["{key}"]')


@check("FINDINGS: returns after the flag, as the firm would have seen them", concept="prob.conditional",
       feedback="The index's return on the day after each close with indicators, split by that close's flag: the mean "
       "times 252 after a flag and after no flag.")
def findings_after(s):
    f = s.findings(FIELDS)
    expect.close(f["ret_after_flag"], 252 * NEXT[FLAGS == 1].mean(), kind="numerical", what='FINDINGS["ret_after_flag"]')
    expect.close(f["ret_after_no_flag"], 252 * NEXT[FLAGS == 0].mean(), kind="numerical", what='FINDINGS["ret_after_no_flag"]')


@check("FINDINGS: switching against holding", concept="qr.regime_conditional",
       feedback="Both through the engine on the index's daily returns from the day after the first indicator date, cash at "
       "the same-date USD 3M yield / 252; holding is a single target of 1 decided on that first date.")
def findings_engine(s):
    f = s.findings(FIELDS)
    for key, res, k in (("switch_annual", SWITCH, "annual_return"), ("switch_sharpe", SWITCH, "sharpe"), ("switch_max_drawdown", SWITCH, "max_drawdown"),
                        ("hold_annual", HOLD, "annual_return"), ("hold_sharpe", HOLD, "sharpe"), ("hold_max_drawdown", HOLD, "max_drawdown")):
        expect.close(f[key], res[k], kind="numerical", what=f'FINDINGS["{key}"]')


@check("The verdict follows from the evidence", concept="qr.regime_caveats",
       feedback="Compare the index's mean return after flagged closes with that after unflagged ones.")
def verdict(s):
    f = s.findings(FIELDS)
    expect.true(f["flag_protects"] == bool(NEXT[FLAGS == 1].mean() < NEXT[FLAGS == 0].mean()),
                f'`FINDINGS["flag_protects"]`: after a flag the index returned {252 * NEXT[FLAGS == 1].mean():.4f} a year, after no flag {252 * NEXT[FLAGS == 0].mean():.4f}.')


@check("The levels are not changed", category="quality", concept="qr.regime_indicators",
       feedback="Compute into new objects.")
def no_mutation(s):
    s.expect_no_mutation("switch_weights", LEVELS.copy())


@check("Hidden check", hidden=True, category="edge", concept="qr.regime_indicators",
       feedback="A hidden check calls switch_weights on another market's index with other windows and another limit: every "
       "parameter must reach the indicators.")
def other(s):
    m = pd.read_csv("regime_change_market.csv", parse_dates=["date"]).set_index("date")["index"]
    same_weights(s, m, "another_index, 10, 42, 0.3", 10, 42, 0.3)

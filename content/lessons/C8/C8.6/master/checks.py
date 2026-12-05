import numpy as np
import pandas as pd

from qcheck import backtest, check, expect, short

LOCAL = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
FX = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
FX["USD"] = 1.0
CURRENCY = pd.read_csv("securities.csv").set_index("ticker")["currency"]
CURVES = pd.read_csv("yield_curves.csv", parse_dates=["date"])
RF = CURVES[(CURVES["currency"] == "USD") & (CURVES["tenor"] == "3M")].set_index("date")["yield"] / 252
METRICS = ["annual_return", "volatility", "sharpe", "max_drawdown", "average_turnover"]
FIELDS = {**{k: "number" for k in METRICS}, "sharpe_lag2": "number", "cost_drag": "number", "benchmark_sharpe": "number",
          "sharpe_se": "number", "lag_matters": "bool", "explanation": "text"}


def usd(local):
    return pd.DataFrame(local.to_numpy() * FX.reindex(local.index)[CURRENCY[local.columns]].to_numpy(),
                        index=local.index, columns=local.columns)


USD = usd(LOCAL)


def ends(index):
    last = pd.Series(index, index=index).groupby(index.to_period("M")).max()
    return pd.DatetimeIndex(last.to_numpy())


def ref_targets(prices, window=63, n=15):
    """Month ends with a full window: the n lowest trailing volatilities (argsort, ties to the earlier column)."""
    r = prices.pct_change(fill_method=None).to_numpy()
    out = {}
    for day in ends(prices.index):
        i = prices.index.get_loc(day)
        if i < window:
            continue
        block = r[i - window + 1:i + 1]
        vol = np.where(np.isnan(block).any(axis=0), np.inf, np.nanstd(block, axis=0, ddof=1))
        pick = np.argsort(vol, kind="stable")[:n]
        row = np.zeros(prices.shape[1])
        row[pick] = 1.0 / n
        out[day] = row
    return pd.DataFrame(out, index=prices.columns).T


def ref_evaluate(prices, rf, lag=1, cost_bps=10.0, window=63, n=15):
    w = ref_targets(prices, window, n)
    r = prices.pct_change(fill_method=None).iloc[1:]
    r = r[r.index > w.index[0]]
    return backtest(w, r, cost_bps, lag=lag, risk_free=rf.reindex(r.index))


HONEST = ref_evaluate(USD, RF)
LATE = ref_evaluate(USD, RF, lag=2)
FREE = ref_evaluate(USD, RF, cost_bps=0.0)
FIRST = ref_targets(USD).index[0]
_R = USD.pct_change(fill_method=None).iloc[1:]
_R = _R[_R.index > FIRST]
_ME = ends(USD.index)
BENCH = backtest(pd.DataFrame(1 / 60, index=_ME[_ME >= FIRST], columns=USD.columns), _R, 10.0, risk_free=RF)
SE = np.sqrt((252 + HONEST["sharpe"] ** 2 / 2) / len(_R))


def same_targets(s, prices, label, window=63, n=15):
    got = s.call("low_vol_targets", prices, window, n)
    ref = ref_targets(prices, window, n)
    expect.true(isinstance(got, pd.DataFrame), f"`low_vol_targets({label})` should return a DataFrame of weights indexed by month end; it returned {short(got)}.")
    expect.true(list(pd.DatetimeIndex(got.index)) == list(ref.index),
                f"`low_vol_targets({label})` should have one row for each month end with a full window ({len(ref)} rows, "
                f"from {ref.index[0].date()}); it has {len(got)}.")
    g = got.reindex(columns=ref.columns).fillna(0.0).to_numpy(float)
    bad = ~np.isclose(g, ref.to_numpy(), atol=1e-12).all(axis=1)
    expect.true(not bad.any(), f"`low_vol_targets({label})` holds the wrong shares on {int(bad.sum())} month end(s), the first "
                f"{ref.index[int(np.argmax(bad))].date() if bad.any() else ''}.")


def same_metrics(s, prices, label, **kwargs):
    got = s.call("evaluate", prices, RF, **kwargs)
    ref = ref_evaluate(prices, RF, **kwargs)
    expect.true(isinstance(got, dict), f"`evaluate({label})` should return a dict of metrics; it returned {short(got)}.")
    for k in METRICS:
        expect.true(k in got, f"`evaluate({label})` is missing {k!r}.")
        expect.close(got[k], ref[k], kind="numerical", what=f'evaluate({label})["{k}"]')


@check("low_vol_targets: the fifteen calmest shares at each month end", concept="qr.backtest_engine",
       feedback="At the last date of each month: the sample sd of each share's last 63 daily returns (all present), the "
       "15 lowest at 1/15, every other share 0; month ends without 63 returns before them are left out.")
def targets(s):
    same_targets(s, USD, "usd_prices")


@check("No look-ahead: each month end's holdings use only closes up to that day", concept="qr.look_ahead_bias",
       feedback="The auditor cuts the prices at several month ends. A rolling window centred on its date, a volatility "
       "ranked over the whole history, or a month end taken from the full calendar all move when later prices arrive.")
def auditor(s):
    s.expect_no_lookahead("low_vol_targets", USD.copy(), 63, 15)


@check("evaluate: the rotation through the engine, lag 1 and 10 bps", concept="qr.rebalance_timing",
       feedback="Daily returns from the day after the first decision to the end; the targets earn from the row after "
       "their decision (lag 1); 10 bps on every unit traded; cash and the Sharpe ratio use the same-date USD 3M / 252.")
def evaluate_v1(s):
    same_metrics(s, USD, "usd_prices, rf")


@check("FINDINGS: the rotation's metrics", concept="qr.backtest_metrics",
       feedback="The five metrics of evaluate(usd_prices, rf, lag=1, cost_bps=10).")
def findings_metrics(s):
    f = s.findings(FIELDS)
    for k in METRICS:
        expect.close(f[k], HONEST[k], kind="numerical", what=f'FINDINGS["{k}"]')


@check("FINDINGS: lag, costs, benchmark and uncertainty", concept="port.sharpe",
       feedback="sharpe_lag2 trades a day later; cost_drag is the annual return at 0 bps minus at 10 bps; the benchmark "
       "is the sixty shares at 1/60 from the same first month end, lag 1, 10 bps, same days; sharpe_se is "
       "sqrt((252 + S^2/2) / n) with n the days in the backtest.")
def findings_more(s):
    f = s.findings(FIELDS)
    expect.close(f["sharpe_lag2"], LATE["sharpe"], kind="numerical", what='FINDINGS["sharpe_lag2"]')
    expect.close(f["cost_drag"], FREE["annual_return"] - HONEST["annual_return"], kind="numerical", what='FINDINGS["cost_drag"]')
    expect.close(f["benchmark_sharpe"], BENCH["sharpe"], kind="numerical", what='FINDINGS["benchmark_sharpe"]')
    expect.close(f["sharpe_se"], SE, kind="numerical", what='FINDINGS["sharpe_se"]')


@check("The verdict on the lag follows from the evidence", concept="qr.rebalance_timing",
       feedback="Compare the change in the Sharpe ratio from a day's delay with the Sharpe ratio's standard error.")
def verdict(s):
    f = s.findings(FIELDS)
    expect.true(not f["lag_matters"], f'`FINDINGS["lag_matters"]`: a day\'s delay moves the Sharpe ratio by '
                f'{abs(LATE["sharpe"] - HONEST["sharpe"]):.3f}; its standard error is {SE:.2f}.')


@check("report.md: results and limitations, with the figures", concept="qr.backtest_metrics",
       feedback="Your code must write report.md with sections headed Results and Limitations (30 words each at least), "
       "stating the Sharpe ratio at lag 1 and at lag 2, the maximum drawdown and the benchmark's Sharpe ratio.")
def report(s):
    s.report(["Results", "Limitations"])
    s.expect_figures_reported({"the Sharpe ratio": HONEST["sharpe"], "the Sharpe ratio at lag 2": LATE["sharpe"],
                               "the maximum drawdown": HONEST["max_drawdown"], "the benchmark's Sharpe ratio": BENCH["sharpe"]})


@check("Nothing passed in is changed", category="quality", concept="qr.backtest_engine",
       feedback="Compute returns and volatilities into new objects; never fill or reorder the caller's prices.")
def no_mutation(s):
    s.expect_no_mutation("low_vol_targets", USD.copy(), 63, 15)
    s.expect_no_mutation("evaluate", USD.copy(), RF.copy(), 1, 10.0)


@check("Hidden check", hidden=True, category="correctness", concept="qr.rebalance_timing",
       feedback="A hidden check runs evaluate on a market you have not seen, with a longer execution lag and higher "
       "costs: the window, the lag and the costs must come from the arguments, never from this market's dates.")
def other_market(s):
    env = pd.read_parquet("bear_prices.parquet")
    env["date"] = pd.to_datetime(env["date"])
    same_metrics(s, usd(env.pivot(index="date", columns="ticker", values="close")), "another_market, rf, lag=2, cost_bps=25",
                 lag=2, cost_bps=25.0)


@check("Hidden check", hidden=True, category="edge", concept="qr.backtest_engine",
       feedback="A hidden check calls low_vol_targets with a shorter window and fewer shares on another market with some "
       "closes missing: a share with a missing return in its window is left out, and the arguments set the window and "
       "the number held.")
def gaps(s):
    env = pd.read_parquet("high_volatility_prices.parquet")
    env["date"] = pd.to_datetime(env["date"])
    prices = usd(env.pivot(index="date", columns="ticker", values="close"))
    rng = np.random.default_rng(20261209)
    holes = rng.integers(0, prices.size, 400)
    values = prices.to_numpy().copy()
    values.flat[holes] = np.nan
    same_targets(s, pd.DataFrame(values, index=prices.index, columns=prices.columns), "another_market_with_gaps, 21, 10", 21, 10)

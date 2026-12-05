import numpy as np
import pandas as pd

from qcheck import backtest as qbacktest, check, expect, short

PRICES = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
FX = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
FX["USD"] = 1.0
CURRENCY = pd.read_csv("securities.csv").set_index("ticker")["currency"]
CURVES = pd.read_csv("yield_curves.csv", parse_dates=["date"])
RF = CURVES[(CURVES["currency"] == "USD") & (CURVES["tenor"] == "3M")].set_index("date")["yield"] / 252


def usd(local):
    return pd.DataFrame(local.to_numpy() * FX.reindex(local.index)[CURRENCY[local.columns]].to_numpy(),
                        index=local.index, columns=local.columns)


RETURNS = usd(PRICES).pct_change(fill_method=None).iloc[1:]
MONTH_ENDS = pd.DatetimeIndex(RETURNS.index.to_series().groupby([RETURNS.index.year, RETURNS.index.month]).max().to_numpy())
KEYS = ["gross", "net", "turnover", "held", "trades", "annual_return", "volatility", "sharpe", "max_drawdown", "average_turnover"]


def reference(weights, returns, cost_bps=0.0, lag=1, risk_free=None, periods_per_year=252):
    """qcheck.backtest, plus the trades it implies (held minus the drifted weights before each row)."""
    out = qbacktest(weights, returns, cost_bps, lag=lag, periods_per_year=periods_per_year, risk_free=risk_free)
    held = out["held"].to_numpy()
    r = returns.fillna(0.0).to_numpy(float)
    net = out["net"].to_numpy()
    before = np.zeros_like(held)
    for t in range(1, len(held)):
        if 1 + net[t - 1] > 0:
            before[t] = held[t - 1] * (1 + r[t - 1]) / (1 + net[t - 1])
    out["trades"] = pd.DataFrame(held - before, index=returns.index, columns=returns.columns)
    return out


def faulty(same_row=False, no_drift=False):
    """A full engine with one planted fault, for the player's tests."""
    def engine(weights, returns, cost_bps=0.0, lag=1, risk_free=None, periods_per_year=252):
        if same_row:  # a target decided on a row's date earns that same row: look-ahead
            weights = weights.copy()
            idx = returns.index
            weights.index = [idx[max(0, idx.searchsorted(d, side="right") - 1)] - pd.Timedelta(days=1) for d in weights.index]
        out = reference(weights, returns, cost_bps, lag, risk_free, periods_per_year)
        if no_drift:  # weights reset to the last target on every row, as if rebalanced daily for free
            held = out["held"].copy()
            live = out["turnover"] > 0
            held = held.where(live.to_numpy()[:, None]).ffill().fillna(0.0)
            r = returns.fillna(0.0)
            rf = pd.Series(0.0, index=returns.index) if risk_free is None else pd.Series(risk_free).reindex(returns.index).fillna(0.0)
            gross = (held * r).sum(axis=1) + (1 - held.sum(axis=1)) * rf
            out = dict(out, held=held, gross=gross, net=gross - out["turnover"] * cost_bps / 1e4)
        return out
    return engine


def frames_close(got, ref, what):
    expect.true(isinstance(got, (pd.Series, pd.DataFrame)), f"`{what}` should be a pandas object indexed like `returns`, but it is {short(got)}.")
    expect.true(len(got) == len(ref) and list(pd.DatetimeIndex(got.index)) == list(ref.index),
                f"`{what}` should have one row for each row of `returns` ({len(ref)}), in the same order; it has {len(got)}.")
    g = np.asarray(got.reindex(columns=ref.columns) if isinstance(ref, pd.DataFrame) else got, dtype=float)
    e = np.asarray(ref, dtype=float)
    bad = ~np.isclose(g, e, rtol=1e-6, atol=1e-10)
    row = int(np.argwhere(bad)[0][0]) if bad.any() else 0
    expect.true(not bad.any(), f"`{what}` differs from the firm's engine first on {ref.index[row].date()}: "
                f"{short(got.iloc[row])} where {short(ref.iloc[row])} was expected.")


def compare(s, label, weights, returns, keys=KEYS, **kwargs):
    got = s.call("backtest", weights, returns, **kwargs)
    expect.true(isinstance(got, dict), f"`backtest({label})` should return a dict, but it returned {short(got)}.")
    missing = [k for k in keys if k not in got]
    expect.true(not missing, f"`backtest({label})` is missing {missing}.")
    ref = reference(weights, returns, **kwargs)
    for k in keys:
        if isinstance(ref[k], (pd.Series, pd.DataFrame)):
            frames_close(got[k], ref[k], f'backtest({label})["{k}"]')
        else:
            expect.close(got[k], ref[k], kind="numerical", what=f'backtest({label})["{k}"]')
    return got


@check("Two assets, three days: the case worked out by hand", concept="qr.backtest_engine",
       feedback="A target decided before the first row takes effect on the first row; after it, weights drift with "
       "their returns; the first purchase from cash is turnover 1.0.")
def by_hand(s):
    dates = pd.to_datetime(["2026-01-05", "2026-01-06", "2026-01-07"])
    returns = pd.DataFrame({"A": [0.10, 0.00, 0.05], "B": [0.00, 0.10, -0.05]}, index=dates)
    weights = pd.DataFrame({"A": [0.5], "B": [0.5]}, index=pd.to_datetime(["2026-01-02"]))
    got = compare(s, "weights, returns", weights, returns)
    expect.close(got["held"]["A"].iloc[1], 0.55 / 1.05, kind="numerical", what='backtest(...)["held"]["A"] on 2026-01-06')


@check("Rebalanced every day: the sixty shares equally weighted", concept="port.weight_drift",
       feedback="Targets on every row: each row's target takes effect on the next row, and the turnover is the trade "
       "back from the drifted weights to the targets.")
def daily(s):
    w = pd.DataFrame(1 / 60, index=RETURNS.index, columns=RETURNS.columns)
    compare(s, "every_day, returns", w, RETURNS)


@check("Rebalanced monthly with costs and the risk-free rate", concept="qr.backtest_metrics",
       feedback="Between month ends the weights drift with w(1 + r)/(1 + net); costs are bps on the sum of |target - "
       "drifted| on the row the trade takes effect; the Sharpe ratio is on returns in excess of risk_free, and every "
       "metric covers every row of returns.")
def monthly(s):
    w = pd.DataFrame(1 / 60, index=MONTH_ENDS, columns=RETURNS.columns)
    compare(s, "month_ends, returns, cost_bps=10, risk_free=rf", w, RETURNS, cost_bps=10.0, risk_free=RF)


@check("Execution lag and decisions on days with no row", concept="qr.rebalance_timing",
       feedback="A decision on a Saturday takes effect on the first row after it; lag=2 waits one more row. Find the row "
       "with searchsorted on the decision date (side='right'), then add lag - 1.")
def timing(s):
    rng = np.random.default_rng(20261206)
    days = pd.to_datetime(["2024-03-02", "2024-06-30", "2025-01-15", "2025-08-09"])  # two weekends, two business days
    w = pd.DataFrame(rng.dirichlet(np.ones(60), size=4), index=days, columns=RETURNS.columns)
    compare(s, "weekend_targets, returns, cost_bps=5, lag=2", w, RETURNS, cost_bps=5.0, lag=2)


@check("Cash left over earns the risk-free rate", concept="port.twr",
       feedback="Whatever the weights leave over is cash: gross = w'r + (1 - sum(w)) rf on each row, with rf on the "
       "returns' dates (zero where missing).")
def cash(s):
    w = pd.DataFrame(0.0, index=MONTH_ENDS[::3], columns=RETURNS.columns)
    w.iloc[:, :12] = 0.05
    compare(s, "sixty_per_cent_invested, returns, risk_free=rf", w, RETURNS, risk_free=RF)


@check("Two decisions on one row, one after the data, missing returns", category="edge", concept="qr.backtest_engine",
       feedback="When two decisions take effect on the same row the later one wins; a decision whose row falls after "
       "the last row is ignored; a missing return counts as zero; weights may name fewer assets than returns.")
def edges(s):
    r = RETURNS.iloc[:60, :5].copy()
    r.iloc[10:14, 2] = np.nan
    days = pd.to_datetime([str(r.index[4].date()), "2024-01-13", "2024-01-14", "2030-01-01"])
    w = pd.DataFrame({r.columns[0]: [0.5, 0.2, 0.3, 1.0], r.columns[2]: [0.5, 0.4, 0.6, 0.0]}, index=days)
    compare(s, "clashing_targets, five_assets", w, r, cost_bps=20.0)


@check("Nothing passed in is changed", category="quality", concept="qr.backtest_engine",
       feedback="Work on copies: never fill or reorder the caller's weights or returns in place.")
def no_mutation(s):
    w = pd.DataFrame(1 / 60, index=MONTH_ENDS, columns=RETURNS.columns)
    s.expect_no_mutation("backtest", w, RETURNS.copy(), 10.0, 1, RF.copy())


@check("Your tests pass on a correct engine", concept="se.unit_tests",
       feedback="Write at least two `test_` functions that call `backtest` on a small case you can work out by hand and "
       "assert on specific values.")
def tests_sound(s):
    tests = s.tests()
    expect.true(len(tests) >= 2, f"Write at least two `test_` functions; I found {len(tests)}.")
    failed = [(name, message) for name, ok, message in s.run_tests({"backtest": reference}) if not ok]
    expect.true(not failed, f"These tests fail on a correct engine: {failed[:2]}.")


@check("Your tests catch an engine that trades on the decision day's return", concept="qr.rebalance_timing",
       feedback="Decide a target on a row's own date and assert that it earns nothing on that row: the first return it "
       "earns is the next row's.")
def catches_same_row(s):
    s.expect_tests_catch("backtest", faulty(same_row=True), "lets a target earn the return of the day it was decided")


@check("Your tests catch an engine whose weights never drift", concept="port.weight_drift",
       feedback="Hold a 50/50 target through a day on which one asset rises, and assert on the weights (or the return) "
       "the next day.")
def catches_no_drift(s):
    s.expect_tests_catch("backtest", faulty(no_drift=True), "keeps the target weights between trades instead of letting them drift")


@check("Hidden check", hidden=True, category="correctness", concept="qr.backtest_engine",
       feedback="A hidden check runs your engine on another market, rebalanced monthly with costs and cash: every "
       "rule in the brief has to hold on data you have not seen.")
def other_market(s):
    env = pd.read_parquet("liquidity_crisis_prices.parquet")
    env["date"] = pd.to_datetime(env["date"])
    r = usd(env.pivot(index="date", columns="ticker", values="close")).pct_change(fill_method=None).iloc[1:]
    rng = np.random.default_rng(20261207)
    w = pd.DataFrame(rng.dirichlet(np.ones(60), size=len(MONTH_ENDS)) * 0.9, index=MONTH_ENDS, columns=r.columns)
    compare(s, "another_market", w, r, cost_bps=25.0, risk_free=RF)

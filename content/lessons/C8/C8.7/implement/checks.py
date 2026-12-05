import numpy as np
import pandas as pd

from qcheck import backtest, check, expect, short

LIQ = pd.read_parquet("liquidity.parquet")
PANEL = pd.read_parquet("signal_panel.parquet")


def ref_bps(q, adv, spread, vol, commission=3.0, y=0.5):
    return [commission + s / 2 + 1e4 * y * v * (qq / a) ** 0.5 for qq, a, s, v in zip(q, adv, spread, vol)]


def founder_trades():
    """The founder portfolio's trades (target minus drifted), dated by the formation date that decided them."""
    d = PANEL[PANEL["score"].notna()].sort_values(["date", "company_id"])
    q = d.groupby("date")["score"].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False) + 1)
    top = d[q == 5]
    w = top.assign(weight=1.0 / top.groupby("date")["company_id"].transform("count")).pivot(index="date", columns="company_id", values="weight").fillna(0.0)
    r = PANEL.pivot(index="return_date", columns="company_id", values="next_return").sort_index()
    out = backtest(w, r, 0.0, periods_per_year=12)
    held, ret, net = out["held"].to_numpy(), r.reindex(columns=out["held"].columns).fillna(0).to_numpy(), out["net"].to_numpy()
    before = np.vstack([np.zeros(held.shape[1]), held[:-1] * (1 + ret[:-1]) / (1 + net[:-1, None])])
    trades = pd.DataFrame(held - before, index=w.index, columns=out["held"].columns)  # row k was decided on formation date k
    long = trades.stack().rename("trade").reset_index()
    long.columns = ["date", "company_id", "trade"]
    return long[long["trade"].abs() > 1e-15].reset_index(drop=True)


def ref_costs(trades, aum, commission=3.0, y=0.5):
    t = trades[trades["trade"] != 0].merge(LIQ, on=["date", "company_id"])
    a = t["trade"].abs().to_numpy()
    c = np.array(ref_bps(a * aum, t["adv_usd_m"], t["spread_bps"], t["daily_vol"], commission, y))
    return pd.Series(a * c / 1e4).groupby(t["date"].to_numpy()).sum()


@check("trade_cost_bps: one trade worked out by hand", concept="qr.cost_models",
       feedback="Commission plus half the quoted spread plus 10,000 x impact_coef x daily_vol x sqrt(trade / ADV), all in "
       "bps of the value traded.")
def by_hand(s):
    s.expect_call("trade_cost_bps", 1.0, 4.0, 20.0, 0.02, returns=63.0, tol=1e-9)


@check("trade_cost_bps on whole columns at once", concept="qr.slippage",
       feedback="Accept arrays or Series and return one cost per trade, in the same order: NumPy's element-wise "
       "arithmetic and np.sqrt do this without a loop.")
def vectorised(s):
    day = LIQ[LIQ["date"] == "2025-06-30"].head(300)
    q = np.linspace(0.05, 5.0, len(day))
    got = s.call("trade_cost_bps", q, day["adv_usd_m"], day["spread_bps"], day["daily_vol"])
    expect.seq_close(list(np.asarray(got, float)), ref_bps(q, day["adv_usd_m"], day["spread_bps"], day["daily_vol"]), tol=1e-9,
                     what="trade_cost_bps(trades, adv, spread, vol)")


@check("The commission and the impact coefficient are arguments", category="edge", concept="qr.cost_models",
       feedback="Use the commission_bps and impact_coef you are given; a trade of zero pays commission and half the spread.")
def arguments(s):
    s.expect_call("trade_cost_bps", 2.5, 10.0, 30.0, 0.03, commission_bps=1.0, impact_coef=1.0, returns=1.0 + 15.0 + 150.0, tol=1e-9)
    s.expect_call("trade_cost_bps", 0.0, 10.0, 30.0, 0.03, returns=18.0, tol=1e-9)


@check("portfolio_costs: three trades on two dates", concept="qr.net_of_cost",
       feedback="Each trade's size is |trade| x AUM in USD millions, priced with the liquidity row of its own date and "
       "company; a date's cost is the sum of |trade| x cost / 10,000, a fraction of the portfolio.")
def small(s):
    liq = pd.DataFrame({"date": pd.to_datetime(["2025-01-31", "2025-01-31", "2025-02-28", "2025-02-28"]),
                        "company_id": [7, 9, 7, 9], "adv_usd_m": [4.0, 1.0, 1.0, 9.0],
                        "spread_bps": [20.0, 40.0, 60.0, 10.0], "daily_vol": [0.02, 0.01, 0.02, 0.03]})
    trades = pd.DataFrame({"date": pd.to_datetime(["2025-01-31", "2025-01-31", "2025-02-28"]),
                           "company_id": [7, 9, 9], "trade": [0.01, -0.02, 0.01]})
    got = s.call("portfolio_costs", trades, liq, 100.0)
    # 0.01 x (3 + 10 + 50); 0.02 x (3 + 20 + 50 x sqrt(2)); 0.01 x (3 + 5 + 150 x sqrt(1/9))
    want = [0.01 * 63 / 1e4 + 0.02 * (23 + 50 * 2 ** 0.5) / 1e4, 0.01 * 58 / 1e4]
    expect.true(isinstance(got, pd.Series), f"`portfolio_costs(...)` should return a Series indexed by date; it returned {short(got)}.")
    expect.true(list(pd.DatetimeIndex(got.index)) == list(pd.to_datetime(["2025-01-31", "2025-02-28"])),
                "`portfolio_costs(...)` should be indexed by the trades' dates, in order.")
    expect.seq_close(list(got.to_numpy(float)), want, tol=1e-12, what="portfolio_costs(three_trades, liquidity, 100)")


@check("portfolio_costs: the founder portfolio's trades at USD 100m", concept="qr.net_of_cost",
       feedback="Buys and sales both pay; merge on date and company_id so that each trade meets its own month's "
       "liquidity, and skip trades of zero.")
def founder(s):
    trades = founder_trades()
    got = s.call("portfolio_costs", trades, LIQ, 100.0)
    ref = ref_costs(trades, 100.0)
    expect.true(isinstance(got, pd.Series) and len(got) == len(ref), f"`portfolio_costs(founder_trades, liquidity, 100)` should have one value per date ({len(ref)}).")
    expect.seq_close(list(got.to_numpy(float)), list(ref.to_numpy()), tol=1e-12, what="portfolio_costs(founder_trades, liquidity, 100)")


@check("break_even_bps", concept="qr.net_of_cost",
       feedback="Annual turnover is the mean monthly turnover times 12; the break-even cost is the annual gross active "
       "return over it, in bps.")
def break_even(s):
    s.expect_call("break_even_bps", 0.04, [1.0, 1.2, 1.4], returns=0.04 / 14.4 * 1e4, tol=1e-9)
    s.expect_call("break_even_bps", 0.005, pd.Series([0.1376] * 65), returns=0.005 / (12 * 0.1376) * 1e4, tol=1e-9)


@check("Nothing passed in is changed", category="quality", concept="qr.cost_models",
       feedback="Merge and filter into new objects; never add columns to the caller's trades or liquidity tables.")
def no_mutation(s):
    trades = founder_trades().head(500)
    s.expect_no_mutation("portfolio_costs", trades, LIQ.head(5000).copy(), 100.0)

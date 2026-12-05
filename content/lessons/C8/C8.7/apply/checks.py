import numpy as np
import pandas as pd

from qcheck import backtest, check, expect, short

PANEL = pd.read_parquet("research_panel.parquet")
LIQ = pd.read_parquet("liquidity.parquet")
R = PANEL.pivot(index="return_date", columns="company_id", values="next_return").sort_index()
RF = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")["RF"]
SIGNALS = PANEL.drop(columns=["next_return", "return_date"])
FIELDS = {"gross_active": "number", "gross_active_t": "number", "turnover": "number", "break_even_bps": "number",
          "cost_bps": "number", "annual_cost": "number", "net_active": "number", "net_active_t": "number",
          "survives_costs": "bool", "explanation": "text"}


def z(x):
    lo, hi = np.percentile(x, [1, 99])
    x = np.clip(x, lo, hi)
    return (x - x.mean()) / x.std(ddof=1)


def ref_targets(frame, returns):
    out = []
    for d, g in frame.groupby("date"):
        if d not in returns.index:
            continue
        g = g.sort_values("company_id")
        last = returns.loc[d].reindex(g["company_id"]).to_numpy()
        ok = (g["bm"].to_numpy() > 0) & ~np.isnan(last)
        g, last = g[ok], last[ok]
        score = z(np.log(g["bm"].to_numpy())) + z(-last)
        rank = pd.Series(score).rank(method="first").to_numpy()
        chosen = g["company_id"].to_numpy()[rank > np.quantile(np.arange(1, len(g) + 1), 0.8)]
        out.append(pd.DataFrame({"date": d, "company_id": chosen, "weight": 1.0 / len(chosen)}))
    return pd.concat(out, ignore_index=True)


def wide(t):
    return t.pivot(index="date", columns="company_id", values="weight").fillna(0.0)


TOP = ref_targets(SIGNALS, R)
GROSS = backtest(wide(TOP), R, 0.0, periods_per_year=12, risk_free=RF)
ALL = SIGNALS[["date", "company_id"]].assign(weight=1.0 / SIGNALS.groupby("date")["company_id"].transform("count"))
BENCH = backtest(wide(ALL), R, 0.0, periods_per_year=12, risk_free=RF)
MONTHS = R.index[R.index > TOP["date"].min()]
ACTIVE = (GROSS["net"] - BENCH["net"]).loc[MONTHS]
TURN = GROSS["turnover"].loc[MONTHS]


def ref_cost_by_row(aum):
    held = GROSS["held"].to_numpy()
    r = R.fillna(0.0).to_numpy()
    net = GROSS["net"].to_numpy()
    before = np.vstack([np.zeros(held.shape[1]), held[:-1] * (1 + r[:-1]) / (1 + net[:-1, None])])
    trades = pd.DataFrame(held - before, index=R.index, columns=R.columns).loc[MONTHS]
    dates = sorted(PANEL["date"].unique())
    decided = dict(zip(R.index, dates))
    t = trades.stack().rename("trade").rename_axis(["row", "company_id"]).reset_index()
    t = t[t["trade"].abs() > 1e-15]
    t["date"] = t["row"].map(decided)
    t = t.merge(LIQ, on=["date", "company_id"])
    a = t["trade"].abs()
    c = 3.0 + t["spread_bps"] / 2 + 1e4 * 0.5 * t["daily_vol"] * np.sqrt(a * aum / t["adv_usd_m"])
    return (a * c / 1e4).groupby(t["row"]).sum().reindex(MONTHS).fillna(0.0)


COST = ref_cost_by_row(100.0)
NET = ACTIVE - COST


def same_targets(s, frame, returns, ref, label):
    got = s.call("value_reversal_targets", frame, returns)
    expect.true(isinstance(got, pd.DataFrame) and list(got.columns) == ["date", "company_id", "weight"],
                f"`value_reversal_targets({label})` should return a DataFrame with exactly the columns date, company_id, weight; "
                f"it returned {short(got)}.")
    m = ref.merge(got, on=["date", "company_id"], how="outer", suffixes=("_ref", ""), indicator=True)
    wrong = m["_merge"] != "both"
    expect.true(not wrong.any(), f"`value_reversal_targets({label})` holds {(m['_merge'] == 'right_only').sum()} company-months "
                f"it should not and misses {(m['_merge'] == 'left_only').sum()}, the first on "
                f"{pd.Timestamp(m.loc[wrong, 'date'].min()).date() if wrong.any() else ''}.")
    expect.true(np.allclose(m["weight"], m["weight_ref"], rtol=1e-9), f"`value_reversal_targets({label})` has the right holdings but wrong weights.")
    order = got[["date", "company_id"]].reset_index(drop=True)
    expect.true(order.equals(order.sort_values(["date", "company_id"]).reset_index(drop=True)),
                f"`value_reversal_targets({label})` should be sorted by date, then company_id.")


@check("value_reversal_targets: the cheapest recent losers, equally weighted", concept="qr.cost_models",
       feedback="On each date, among companies with bm > 0 and a return over the month ending that date (the returns row "
       "dated that day): z-scores (winsorised at 1% and 99%, ddof=1) of ln(bm) and of minus that return, added; quintile "
       "5 by qcut on rank(method='first') in company order, equal weights.")
def targets(s):
    same_targets(s, SIGNALS, R, TOP, "panel, returns")


@check("No look-ahead: a month's holdings use only returns earned by then", concept="qr.signal_decay",
       feedback="The auditor cuts the panel and the returns table at several dates. Last month's return at t is the row "
       "of `returns` dated t, never a later row, and every z-score and breakpoint comes from that date alone.")
def auditor(s):
    recent = SIGNALS.loc[SIGNALS["date"] >= "2024-10-31", ["date", "company_id", "mcap", "bm"]].copy()
    s.expect_no_lookahead("value_reversal_targets", recent, R[R.index >= "2024-10-31"].copy(), date_column="date")


@check("FINDINGS: the gross edge and how much it trades", concept="qr.backtest_metrics",
       feedback="Over the months the strategy holds positions (from the first month its first target earns): the monthly "
       "net return minus the equal-weighted benchmark's, times 12, with its t; the mean monthly turnover, the first "
       "purchase included; the break-even cost from those two.")
def findings_gross(s):
    f = s.findings(FIELDS)
    expect.close(f["gross_active"], 12 * ACTIVE.mean(), kind="numerical", what='FINDINGS["gross_active"]')
    expect.close(f["gross_active_t"], ACTIVE.mean() / ACTIVE.std(ddof=1) * np.sqrt(len(ACTIVE)), kind="numerical", what='FINDINGS["gross_active_t"]')
    expect.close(f["turnover"], TURN.mean(), kind="numerical", what='FINDINGS["turnover"]')
    expect.close(f["break_even_bps"], 12 * ACTIVE.mean() / (12 * TURN.mean()) * 1e4, kind="numerical", what='FINDINGS["break_even_bps"]')


@check("FINDINGS: the costs at USD 100 million", concept="qr.net_of_cost",
       feedback="Each trade of the gross run, dated by the formation date that decided it, priced with that month's "
       "liquidity at USD 100m; annual cost = 12 x the mean monthly cost; cost per unit = annual cost over annual turnover.")
def findings_costs(s):
    f = s.findings(FIELDS)
    expect.close(f["annual_cost"], 12 * COST.mean(), kind="numerical", what='FINDINGS["annual_cost"]')
    expect.close(f["cost_bps"], COST.mean() / TURN.mean() * 1e4, kind="numerical", what='FINDINGS["cost_bps"]')


@check("FINDINGS: what is left", concept="qr.net_of_cost",
       feedback="Each month's net active return is its gross active return minus that month's cost (the cost of the trades "
       "that take effect on that row); report 12 times its mean and its t.")
def findings_net(s):
    f = s.findings(FIELDS)
    expect.close(f["net_active"], 12 * NET.mean(), kind="numerical", what='FINDINGS["net_active"]')
    expect.close(f["net_active_t"], NET.mean() / NET.std(ddof=1) * np.sqrt(len(NET)), kind="numerical", what='FINDINGS["net_active_t"]')


@check("The verdict follows from the evidence", concept="qr.net_of_cost",
       feedback="Compare the net active return with zero.")
def verdict(s):
    f = s.findings(FIELDS)
    expect.true(f["survives_costs"] == bool(NET.mean() > 0), f'`FINDINGS["survives_costs"]`: the net active return is {12 * NET.mean():.4f} a year.')


@check("Neither input is changed", category="quality", concept="qr.cost_models",
       feedback="Merge, filter and sort copies; never add a column to the caller's panel or returns.")
def no_mutation(s):
    part = SIGNALS[SIGNALS["date"] >= "2025-06-30"].copy()
    s.expect_no_mutation("value_reversal_targets", part, R.copy())


@check("Hidden check", hidden=True, category="edge", concept="qr.cost_models",
       feedback="A hidden check gives value_reversal_targets a few months in shuffled row order, with a returns table that "
       "lacks some companies: a company with no return for the month ending that date is left out, ties are broken in "
       "company order, and the result is sorted.")
def shuffled(s):
    part = SIGNALS[SIGNALS["date"].isin(pd.to_datetime(["2022-01-31", "2024-07-31", "2026-02-27"]))]
    returns = R.drop(columns=R.columns[::7])
    same_targets(s, part.sample(frac=1.0, random_state=20261210), returns, ref_targets(part, returns), "three shuffled months, fewer returns")

import numpy as np
import pandas as pd

from qcheck import backtest, check, expect, short

PANEL = pd.read_parquet("signal_panel.parquet")
SIGNALS = PANEL.drop(columns=["next_return", "return_date"])
R = PANEL.pivot(index="return_date", columns="company_id", values="next_return").sort_index()
RF = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")["RF"]
FIELDS = {"annual_return": "number", "volatility": "number", "sharpe": "number", "max_drawdown": "number",
          "average_turnover": "number", "benchmark_annual_return": "number", "benchmark_sharpe": "number",
          "active_return": "number", "active_t": "number", "evidence_of_edge": "bool", "explanation": "text"}


def ref_top(frame):
    """Rank within each date by score, ties in company order; the top fifth of ranks, equally weighted."""
    out = []
    for d, g in frame[frame["score"].notna()].groupby("date"):
        g = g.sort_values("company_id")
        n = len(g)
        order = g["score"].rank(method="first").to_numpy()
        cut = np.quantile(np.arange(1, n + 1), 0.8)  # qcut's 80% edge on the ranks 1..n
        chosen = g.loc[order > cut, "company_id"].to_numpy()
        out.append(pd.DataFrame({"date": d, "company_id": chosen, "weight": 1.0 / len(chosen)}))
    return pd.concat(out, ignore_index=True)


def ref_all(frame):
    d = frame[["date", "company_id"]].sort_values(["date", "company_id"])
    return d.assign(weight=1.0 / d.groupby("date")["company_id"].transform("count")).reset_index(drop=True)


def wide(t):
    return t.pivot(index="date", columns="company_id", values="weight").fillna(0.0)


TOP = ref_top(SIGNALS)
PORT = backtest(wide(TOP), R, 0.0, periods_per_year=12, risk_free=RF)
BENCH = backtest(wide(ref_all(SIGNALS)), R, 0.0, periods_per_year=12, risk_free=RF)
ACTIVE = PORT["net"] - BENCH["net"]


def same_targets(s, name, frame, ref, label):
    got = s.call(name, frame)
    expect.true(isinstance(got, pd.DataFrame) and {"date", "company_id", "weight"} <= set(got.columns),
                f"`{name}({label})` should return a DataFrame with columns date, company_id and weight; it returned {short(got)}.")
    expect.true(list(got.columns) == ["date", "company_id", "weight"],
                f"`{name}({label})` should have exactly the columns date, company_id, weight (numbers only, so that the "
                f"look-ahead auditor can compare them); it has {list(got.columns)}.")
    order = got[["date", "company_id"]].reset_index(drop=True)
    expect.true(order.equals(order.sort_values(["date", "company_id"]).reset_index(drop=True)),
                f"`{name}({label})` should be sorted by date, then company_id.")
    m = ref.merge(got, on=["date", "company_id"], how="outer", suffixes=("_ref", ""), indicator=True)
    extra, missing = (m["_merge"] == "right_only").sum(), (m["_merge"] == "left_only").sum()
    if extra or missing:
        first = m.loc[m["_merge"] != "both", "date"].min()
        expect.true(False, f"`{name}({label})` holds {extra} company-months it should not and misses {missing}, the first on "
                    f"{pd.Timestamp(first).date()}.")
    bad = ~np.isclose(m["weight"], m["weight_ref"], rtol=1e-9, atol=1e-12)
    expect.true(not bad.any(), f"`{name}({label})` has the right holdings but {int(bad.sum())} wrong weights.")


@check("founder_targets: the top fifth of the founder score, equally weighted", concept="qr.backtest_engine",
       feedback="On each date: rows with a score, in (date, company_id) order; quintiles with pd.qcut on "
       "rank(method='first'); quintile 5, each weighted 1 over the number of names that date.")
def targets(s):
    same_targets(s, "founder_targets", SIGNALS, TOP, "panel")


@check("No look-ahead: each month's holdings use only that month's data", concept="qr.look_ahead_bias",
       feedback="The auditor cuts the panel at several dates and calls founder_targets again. Each date's holdings may "
       "depend on that date's rows only: no breakpoint or count from the whole history.")
def auditor(s):
    s.expect_no_lookahead("founder_targets", SIGNALS[["date", "company_id", "sector", "mcap", "score"]].copy(), date_column="date")


@check("Rows in any order give the same holdings", category="edge", concept="qr.point_in_time_universe",
       feedback="Founder scores tie; rank(method='first') breaks ties in row order, so sort by date and company_id first.")
def shuffled(s):
    part = SIGNALS[SIGNALS["date"].isin(pd.to_datetime(["2022-03-31", "2024-04-30", "2026-03-31"]))]
    same_targets(s, "founder_targets", part.sample(frac=1.0, random_state=20261208), ref_top(part), "three shuffled months")


@check("benchmark_targets: every company listed that month, equally weighted", concept="qr.point_in_time_universe",
       feedback="The benchmark holds every row of the panel on each date (the universe then, including companies that "
       "later delist), each at 1 over that date's count.")
def bench_targets(s):
    same_targets(s, "benchmark_targets", SIGNALS, ref_all(SIGNALS), "panel")


@check("The panel is not changed", category="quality", concept="qr.backtest_engine",
       feedback="Sort and filter copies; never add a column to the caller's panel.")
def no_mutation(s):
    s.expect_no_mutation("founder_targets", SIGNALS.copy())
    s.expect_no_mutation("benchmark_targets", SIGNALS.copy())


@check("FINDINGS: the founder portfolio's backtest", concept="qr.backtest_metrics",
       feedback="Monthly: returns pivoted by return_date, targets by formation date, periods_per_year=12, risk_free = "
       "factors_monthly.csv's RF; the metrics are the engine's, gross of costs.")
def findings_portfolio(s):
    f = s.findings(FIELDS)
    for k in ("annual_return", "volatility", "sharpe", "max_drawdown", "average_turnover"):
        expect.close(f[k], PORT[k], kind="numerical", what=f'FINDINGS["{k}"]')


@check("FINDINGS: against the benchmark", concept="port.sharpe",
       feedback="The benchmark runs through the same engine on the same months. The active return is the monthly "
       "difference of the two net series: its mean times 12, and its t the mean over sd / sqrt(n).")
def findings_active(s):
    f = s.findings(FIELDS)
    expect.close(f["benchmark_annual_return"], BENCH["annual_return"], kind="numerical", what='FINDINGS["benchmark_annual_return"]')
    expect.close(f["benchmark_sharpe"], BENCH["sharpe"], kind="numerical", what='FINDINGS["benchmark_sharpe"]')
    expect.close(f["active_return"], 12 * ACTIVE.mean(), kind="numerical", what='FINDINGS["active_return"]')
    expect.close(f["active_t"], ACTIVE.mean() / ACTIVE.std(ddof=1) * np.sqrt(len(ACTIVE)), kind="numerical", what='FINDINGS["active_t"]')


@check("The verdict follows from the evidence", concept="qr.backtest_metrics",
       feedback="An active return whose t is well inside plus or minus 1.96 is not evidence of an edge.")
def verdict(s):
    f = s.findings(FIELDS)
    t = ACTIVE.mean() / ACTIVE.std(ddof=1) * np.sqrt(len(ACTIVE))
    expect.true(not f["evidence_of_edge"], f'`FINDINGS["evidence_of_edge"]`: the active return\'s t is {t:.2f}.')

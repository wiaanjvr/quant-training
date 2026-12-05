import math

import numpy as np
import pandas as pd
from qcheck import check, expect, short


PANEL = pd.read_csv("audit_panel.csv", parse_dates=["date", "return_date"])
FACTS = pd.read_csv("founder_facts.csv", parse_dates=["effective_on", "published_on"])
LIQUIDITY = pd.read_csv("liquidity.csv", parse_dates=["date"])
RISK_FREE = pd.read_csv("risk_free.csv", parse_dates=["return_date"]).set_index("return_date")["rf"]
FIELDS = {
    "net_sharpe": "number",
    "gross_sharpe": "number",
    "net_active": "number",
    "gross_active": "number",
    "annual_cost": "number",
    "cost_drag": "number",
    "max_drawdown": "number",
    "vendor_claim_survives": "bool",
    "explanation": "text",
}


def reference_score():
    rows = []
    for date in sorted(PANEL["date"].unique()):
        block = PANEL.loc[PANEL["date"] == date].sort_values("company_id")
        state = (
            FACTS.loc[FACTS["published_on"] <= date]
            .sort_values(["company_id", "effective_on", "published_on"])
            .drop_duplicates("company_id", keep="last")
            .set_index("company_id")["founder_stake"]
        )
        joined = block.merge(
            state.rename("stake").reset_index(), on="company_id", how="left"
        )
        joined = joined.loc[joined["stake"].fillna(0.0) > 0].copy()
        low, high = joined["stake"].quantile([0.01, 0.99])
        winsorised = joined["stake"].clip(low, high)
        joined["score"] = (
            (winsorised - winsorised.groupby(joined["sector"]).transform("mean"))
            / winsorised.groupby(joined["sector"]).transform("std")
        ).where(winsorised.groupby(joined["sector"]).transform("size") >= 5)
        rows.append(joined[["date", "company_id", "score"]])
    return pd.concat(rows, ignore_index=True).sort_values(
        ["date", "company_id"]
    ).reset_index(drop=True)


def reference_targets(scores):
    active = PANEL[["date", "company_id"]].drop_duplicates()
    scores = scores.merge(active, on=["date", "company_id"], how="inner").dropna()
    scores = scores.sort_values(["date", "company_id"])
    order = scores.groupby("date")["score"].rank(method="first")
    # Apply qcut independently on each date, as target_weights must do.
    chosen = scores.loc[
        scores.groupby("date")["score"].transform(
            lambda values: pd.qcut(values.rank(method="first"), 5, labels=False) + 1
        ) == 5,
        ["date", "company_id"],
    ].copy()
    chosen["weight"] = 1 / chosen.groupby("date")["company_id"].transform("count")
    return chosen.sort_values(["date", "company_id"]).reset_index(drop=True)


def reference_engine(weights, returns, risk_free):
    """Alternative implementation of the C8 event loop, kept local for independent checking."""
    dates = returns.index
    targets = weights.reindex(columns=returns.columns).fillna(0.0)
    effective = dates.searchsorted(targets.index, side="right")
    decisions = {}
    for row, values in zip(effective, targets.to_numpy(float)):
        if row < len(dates):
            decisions[int(row)] = values
    matrix = returns.fillna(0.0).to_numpy(float)
    held = np.zeros_like(matrix)
    trades = np.zeros_like(matrix)
    gross = np.zeros(len(dates))
    weights_now = np.zeros(matrix.shape[1])
    rf = pd.Series(risk_free).reindex(dates).fillna(0.0).to_numpy(float)
    for row in range(len(dates)):
        if row in decisions:
            trades[row] = decisions[row] - weights_now
            weights_now = decisions[row].copy()
        held[row] = weights_now
        gross[row] = weights_now @ matrix[row] + (1 - weights_now.sum()) * rf[row]
        denominator = 1 + gross[row]
        weights_now = (
            weights_now * (1 + matrix[row]) / denominator
            if denominator > 0
            else np.zeros_like(weights_now)
        )
    return {
        "gross": pd.Series(gross, index=dates),
        "trades": pd.DataFrame(trades, index=dates, columns=returns.columns),
    }


def reference_costs(trades, decision_dates, aum):
    t = trades.loc[trades["trade"] != 0].copy()
    t["date"] = t["return_date"].map(decision_dates)
    t = t.merge(LIQUIDITY, on=["date", "company_id"], how="inner")
    q = t["trade"].abs() * aum
    bps = 3.0 + t["spread_bps"] / 2 + 1e4 * 0.5 * t["daily_vol"] * np.sqrt(q / t["adv_usd_m"])
    value = t["trade"].abs() * bps / 1e4
    return value.groupby(t["date"]).sum().sort_index()


def reference_backtest(scores, aum):
    returns = PANEL.pivot(index="return_date", columns="company_id", values="next_return").sort_index()
    formation = PANEL[["date", "return_date"]].drop_duplicates()
    decision_dates = dict(zip(formation["return_date"], formation["date"]))
    target_long = reference_targets(scores)
    target = target_long.pivot(index="date", columns="company_id", values="weight").reindex(
        columns=returns.columns
    ).fillna(0.0)
    benchmark_long = PANEL[["date", "company_id"]].sort_values(["date", "company_id"]).copy()
    benchmark_long["weight"] = 1 / benchmark_long.groupby("date")["company_id"].transform("count")
    benchmark = benchmark_long.pivot(index="date", columns="company_id", values="weight").reindex(
        columns=returns.columns
    ).fillna(0.0)
    rf = RISK_FREE.reindex(returns.index).fillna(0.0)

    def run(weights):
        gross = reference_engine(weights, returns, rf)
        trades = (
            gross["trades"].stack().rename("trade").rename_axis(
                ["return_date", "company_id"]
            ).reset_index()
        )
        costs = reference_costs(trades, decision_dates, aum)
        return_dates = dict(zip(formation["date"], formation["return_date"]))
        costs = costs.rename(index=return_dates)
        return gross["gross"].sub(costs, fill_value=0.0), gross

    net, strategy = run(target)
    benchmark_net, benchmark_run = run(benchmark)
    net_growth = (1 + net).cumprod()
    gross_growth = (1 + strategy["gross"]).cumprod()
    net_excess = net - rf
    gross_excess = strategy["gross"] - rf
    return {
        "net": net,
        "benchmark_net": benchmark_net,
        "gross": strategy["gross"],
        "sharpe": float(net_excess.mean() / net_excess.std(ddof=1) * math.sqrt(12)),
        "gross_sharpe": float(gross_excess.mean() / gross_excess.std(ddof=1) * math.sqrt(12)),
        "gross_active": float(12 * (strategy["gross"] - benchmark_run["gross"]).mean()),
        "net_active": float(12 * (net - benchmark_net).mean()),
        "annual_cost": float(12 * strategy["gross"].sub(net).mean()),
        "cost_drag": float(
            gross_growth.iloc[-1] ** (12 / len(net)) - net_growth.iloc[-1] ** (12 / len(net))
        ),
        "max_drawdown": float((net_growth / net_growth.cummax() - 1).min()),
    }


@check(
    "The targets are the fifth score quintile on every formation date",
    concept="qr.signal_construction",
    feedback="Drop missing scores, rank first within date, use qcut on the rank, hold bucket five and equal-weight its rows.",
)
def targets(s):
    scores = reference_score()
    got = s.call("target_weights", PANEL, scores)
    wanted = reference_targets(scores)
    expect.true(
        isinstance(got, pd.DataFrame)
        and list(got.columns) == ["date", "company_id", "weight"],
        f"target_weights returned the wrong table: {short(got)}",
    )
    expect.equal(len(got), len(wanted), what="len(target_weights(...))")
    pd.testing.assert_frame_equal(got, wanted, check_exact=False, rtol=1e-10, atol=1e-12)
    expect.close(float(got.groupby("date")["weight"].sum().mean()), 1.0, tol=1e-12)


@check(
    "A later score or panel row cannot change an earlier target",
    concept="qr.look_ahead_bias",
    feedback="Cut the active panel and dated scores together. A formation date's target must come only from names and scores available on that date.",
)
def no_lookahead_targets(s):
    scores = reference_score()
    s.expect_no_lookahead(
        "target_weights",
        PANEL[["date", "company_id"]].copy(),
        scores[["date", "company_id", "score"]].copy(),
        probes=5,
        date_column="date",
    )


@check(
    "The gross path uses strict next-row timing and drift",
    concept="qr.rebalance_timing",
    feedback="Weights decided on the formation date cannot earn that formation month's return. The first held row is dated after the target and drift continues between trades.",
)
def timing(s):
    scores = reference_score()
    got = s.call("costed_backtest", PANEL, scores, LIQUIDITY, RISK_FREE, 25.0)
    wanted = reference_backtest(scores, 25.0)
    np.testing.assert_allclose(
        got["gross"].to_numpy(float), wanted["gross"].to_numpy(float), rtol=1e-10, atol=1e-12
    )
    expect.true(got["gross"].index.min() > scores["date"].min(), "The signal's date return was earned.")


@check(
    "Per-name liquidity costs replace a flat charge",
    category="numerical",
    concept="qr.cost_models",
    feedback="Map trades to their decision dates, merge the date and company with liquidity, and sum commission, half spread and square-root impact in units of portfolio value.",
)
def costs(s):
    scores = reference_score()
    got = s.call("costed_backtest", PANEL, scores, LIQUIDITY, RISK_FREE, 25.0)
    wanted = reference_backtest(scores, 25.0)
    np.testing.assert_allclose(
        got["net"].to_numpy(float), wanted["net"].to_numpy(float), rtol=1e-10, atol=1e-12
    )
    expect.close(got["annual_cost"], 0.006540443674735228, tol=2e-9, what="annual liquidity cost")


@check(
    "The benchmark uses the live universe and the same trading convention",
    concept="qr.point_in_time_universe",
    feedback="Benchmark every company present on each formation date and charge its actual drift trades. Do not compare against only final survivors or an untraded benchmark.",
)
def benchmark(s):
    scores = reference_score()
    got = s.call("costed_backtest", PANEL, scores, LIQUIDITY, RISK_FREE, 25.0)
    wanted = reference_backtest(scores, 25.0)
    np.testing.assert_allclose(
        got["benchmark_net"].to_numpy(float), wanted["benchmark_net"].to_numpy(float), rtol=1e-10, atol=1e-12
    )


@check(
    "Return, risk, active return and cost figures reconcile",
    category="numerical",
    concept="qr.net_of_cost",
    feedback="Subtract same-date risk-free rates for Sharpe; use the whole monthly series, and define geometric cost drag as gross compound annual return minus net compound annual return.",
)
def figures(s):
    scores = reference_score()
    got = s.call("costed_backtest", PANEL, scores, LIQUIDITY, RISK_FREE, 25.0)
    wanted = reference_backtest(scores, 25.0)
    expected = {
        "sharpe": 0.17122517027316062,
        "gross_active": 0.01623796072984457,
        "net_active": 0.011533144656517598,
        "annual_cost": 0.006540443674735228,
        "cost_drag": 0.006917710248937725,
        "max_drawdown": -0.3008723224210039,
    }
    for key, value in expected.items():
        expect.close(got[key], value, tol=2e-9, what=f"costed_backtest(...)[{key!r}]")
    expect.close(wanted["cost_drag"], got["cost_drag"], tol=1e-10)


@check(
    "More AUM raises impact but does not rewrite gross returns",
    category="edge",
    concept="qr.slippage",
    feedback="Square-root impact uses the USD millions of each trade, so larger AUM raises that part of the cost. Gross holdings and returns stay the same.",
)
def aum_scale(s):
    scores = reference_score()
    small = s.call("costed_backtest", PANEL, scores, LIQUIDITY, RISK_FREE, 25.0)
    large = s.call("costed_backtest", PANEL, scores, LIQUIDITY, RISK_FREE, 250.0)
    np.testing.assert_allclose(small["gross"], large["gross"], rtol=0, atol=1e-12)
    expect.true(large["annual_cost"] > small["annual_cost"], "A larger order must cost more per portfolio.")
    expect.true(large["cost_drag"] >= small["cost_drag"], "The added impact must increase cost drag.")
    expect.raises(
        ValueError,
        s.fn("costed_backtest"),
        PANEL,
        scores,
        LIQUIDITY,
        RISK_FREE,
        np.nan,
    )
    expect.raises(
        ValueError,
        s.fn("costed_backtest"),
        PANEL,
        scores,
        LIQUIDITY,
        RISK_FREE,
        np.inf,
    )


@check(
    "Targets survive another formation panel without hard-coded columns",
    hidden=True,
    category="edge",
    concept="qr.backtest_engine",
    feedback="Use the supplied panel and scores, not the vendor's company count. Preserve labels and build weights only from names active on each date.",
)
def hidden_targets(s):
    scores = pd.DataFrame(
        {
            "date": pd.to_datetime(["2030-01-31"] * 11),
            "company_id": range(1, 12),
            "score": np.arange(11, dtype=float),
        }
    )
    panel = scores[["date", "company_id"]]
    got = s.call("target_weights", panel, scores)
    expect.true(
        set(got["company_id"]) == set((10, 11)),
        "An eleven-name rank puts the final two names in the top qcut bucket.",
    )
    expect.seq_close(
        got["weight"].to_numpy(float), np.full(2, 1 / 2), tol=1e-12, what="hidden target weights"
    )


@check(
    "Inputs are not changed",
    hidden=True,
    category="quality",
    concept="se.unit_tests",
    feedback="Pivot, merge and sort into new objects. The evidence, score and liquidity tables must remain reusable for the next audit.",
)
def hidden_mutation(s):
    scores = reference_score()
    s.expect_no_mutation("target_weights", PANEL.copy(), scores.copy())
    s.expect_no_mutation(
        "costed_backtest", PANEL.copy(), scores.copy(), LIQUIDITY.copy(), RISK_FREE.copy(), 25.0
    )


@check(
    "A trade without dated liquidity is refused",
    hidden=True,
    category="edge",
    concept="qr.cost_models",
    feedback="An inner merge must not make a missing spread or ADV disappear from the cost. Raise ValueError for any priced trade whose liquidity row is absent.",
)
def hidden_missing_liquidity(s):
    scores = reference_score()
    first = reference_targets(scores).iloc[0]
    missing = LIQUIDITY.loc[
        ~(
            LIQUIDITY["date"].eq(first["date"])
            & LIQUIDITY["company_id"].eq(first["company_id"])
        )
    ].copy()
    expect.raises(
        ValueError,
        s.fn("costed_backtest"),
        PANEL.copy(),
        scores,
        missing,
        RISK_FREE.copy(),
        25.0,
    )


@check(
    "FINDINGS rejects the vendor claim without a performance reward",
    concept="qr.backtest_metrics",
    feedback="Copy the helper's figures and test the exact claim threshold. The claim surviving is evidence about the arithmetic, not a mark for performance.",
)
def findings(s):
    found = s.findings(FIELDS, min_words=30)
    scores = reference_score()
    wanted = reference_backtest(scores, 25.0)
    mapping = {
        "net_sharpe": wanted["sharpe"],
        "gross_sharpe": wanted["gross_sharpe"],
        "net_active": wanted["net_active"],
        "gross_active": wanted["gross_active"],
        "annual_cost": wanted["annual_cost"],
        "cost_drag": wanted["cost_drag"],
        "max_drawdown": wanted["max_drawdown"],
    }
    for key, value in mapping.items():
        expect.close(found[key], value, tol=2e-9, what=f"FINDINGS[{key!r}]")
    expect.true(not found["vendor_claim_survives"], "The honest monthly net Sharpe cannot reproduce 3.06.")

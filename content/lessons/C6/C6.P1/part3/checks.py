import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

PRICES = pd.read_csv("prices.csv", parse_dates=["date"])
FX = pd.read_csv("fx_rates.csv", parse_dates=["date"])
USD = FX.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
HOLD, ACC, CLI = pd.read_csv("holdings.csv"), pd.read_csv("accounts.csv"), pd.read_csv("clients.csv")
LIB = {"bear": ("2023-11-08", "2026-02-10"), "high_volatility": ("2024-03-25", "2024-09-25"),
       "regime_change": ("2025-05-15", "2026-07-16"), "rate_shock": ("2024-08-21", "2025-01-08"),
       "liquidity_crisis": ("2024-10-30", "2024-12-23")}
HIST = {n: pd.read_parquet(f"{n}_prices.parquet") for n in LIB}
COLS = ("value", "volatility", "var_99", "es_99", "max_drawdown", "hhi", "worst_scenario", "worst_scenario_pnl", "exceedances")


def ref_row(client, prices):
    """One client from arrays: weights today, constant-weight returns, the figures, the replays and the backtest."""
    rows = HOLD.merge(ACC, on="account_id")
    rows = rows[rows["client_id"] == client]
    base = CLI.set_index("client_id").at[client, "base_currency"]
    q = rows.groupby("ticker")["quantity"].sum()
    c = rows.groupby("ticker")["currency"].first()
    p = prices.copy()
    p["date"] = pd.to_datetime(p["date"])
    closes = p[p["ticker"].isin(q.index)].pivot(index="date", columns="ticker", values="close")[q.index]
    fxb = np.column_stack([(USD[c[t]] / USD[base]).reindex(closes.index).to_numpy() for t in q.index])
    L = closes.to_numpy() * fxb
    v = L[-1] * q.to_numpy()
    w = v / v.sum()
    r = (L[1:] / L[:-1] - 1) @ w
    q99 = np.quantile(r, 0.01)
    g = np.cumprod(np.r_[1.0, 1 + r])
    f = np.array([-np.quantile(r[t - 250:t], 0.01) for t in range(250, len(r))])
    pnl = {}
    for name, (a, b) in LIB.items():
        h = HIST[name]
        h = h[h["ticker"].isin(q.index)].copy()
        h["date"] = pd.to_datetime(h["date"])
        pa = h[h["date"] == pd.Timestamp(a)].set_index("ticker")["close"][q.index].to_numpy()
        pb = h[h["date"] == pd.Timestamp(b)].set_index("ticker")["close"][q.index].to_numpy()
        xa = np.array([USD.at[pd.Timestamp(a), c[t]] / USD.at[pd.Timestamp(a), base] for t in q.index])
        xb = np.array([USD.at[pd.Timestamp(b), c[t]] / USD.at[pd.Timestamp(b), base] for t in q.index])
        pnl[name] = float(w @ ((pb / pa) * (xb / xa) - 1))
    worst = min(pnl, key=pnl.get)
    return {"value": v.sum(), "volatility": r.std(ddof=1) * math.sqrt(252), "var_99": -q99, "es_99": -r[r <= q99].mean(),
            "max_drawdown": (g / np.maximum.accumulate(g) - 1).min(), "hhi": (w ** 2).sum(), "worst_scenario": worst,
            "worst_scenario_pnl": pnl[worst], "exceedances": int((r[250:] < -f).sum())}


def compare(s, table, client, prices, label):
    ref = ref_row(client, prices)
    for k in COLS:
        if k in ("worst_scenario", "exceedances"):
            expect.equal(table.at[client, k] if k == "worst_scenario" else int(table.at[client, k]), ref[k],
                         what=f"{label}.loc[{client!r}, {k!r}]")
        else:
            expect.close(float(table.at[client, k]), float(ref[k]), rel=1e-8, what=f"{label}.loc[{client!r}, {k!r}]")


def good_pack():
    return {"value": 1e6, "returns_used": 782, "volatility": 0.15, "ewma_volatility": 0.12, "var_99": 0.024, "es_99": 0.033,
            "var_95_month": 0.07, "max_drawdown": -0.18, "hhi": 0.07, "top5_share": 0.4,
            "currency_exposure": {"USD": 1.0}, "contributions": pd.Series({"A": 0.6, "B": 0.4})}


@check("A pack that cannot be right is refused", concept="se.assertions",
       feedback="check_pack returns None for a sound pack and raises AssertionError, with a message saying what it found, "
       "for a missing key, a NaN, ES below VaR, an impossible drawdown, contributions not adding to 1, or zero volatility.")
def refuses(s):
    expect.true(s.call("check_pack", good_pack()) is None, "check_pack(a sound pack) should return None.")
    broken = [("es_99", 0.01), ("max_drawdown", 0.05), ("volatility", 0.0), ("var_99", float("nan")),
              ("currency_exposure", {"USD": float("nan")}),
              ("contributions", pd.Series({"A": 0.6, "B": 0.3})),
              ("contributions", pd.Series({"A": 0.6, "B": float("nan")}))]
    for key, value in broken:
        pack = good_pack()
        pack[key] = value
        expect.raises(AssertionError, s.fn("check_pack"), pack, what=f"check_pack(a pack with {key} = {value!r})")
    pack = good_pack()
    del pack["hhi"]
    expect.raises(AssertionError, s.fn("check_pack"), pack, what="check_pack(a pack without 'hhi')")


@check("Every client, in its own currency", concept="risk.expected_shortfall",
       feedback="One row per client with holdings, each measured in its own base currency with the part 1 and 2 functions: "
       "today's weights, every return, the worst of the five replays and the 99% backtest's exceedances.")
def table(s):
    got = s.var("table") if s.has("table") else None
    got = s.call("pack_all", HOLD, ACC, CLI, PRICES, FX, HIST) if not isinstance(got, pd.DataFrame) else got
    expect.true(isinstance(got, pd.DataFrame) and set(COLS) <= set(got.columns)
                and set(got.index) == set(HOLD.merge(ACC, on="account_id")["client_id"]),
                f"`pack_all(...)` should be a DataFrame indexed by every client with holdings, with columns {', '.join(COLS)}; "
                f"it is {short(got)}.")
    for client in ("C030", "C023", "C009"):
        compare(s, got, client, PRICES, "pack_all(...)")


@check("The dashboard", concept="ds.plotly_interactive",
       feedback="Return a plotly Figure made with make_subplots: at least three panels with subplot titles, a title on every "
       "axis that carries a number, and bars whose axis is not cut above zero.")
def dashboard(s):
    import plotly.graph_objects as go
    t = pd.DataFrame({"value": [2.5e6, 4.1e6, 1.2e6], "volatility": [0.15, 0.12, 0.19], "var_99": [0.024, 0.019, 0.031],
                      "es_99": [0.033, 0.027, 0.044], "max_drawdown": [-0.18, -0.12, -0.27], "hhi": [0.07, 0.11, 0.2],
                      "worst_scenario": ["bear", "regime_change", "bear"], "worst_scenario_pnl": [-0.6, -0.45, -0.72],
                      "exceedances": [9, 4, 12]}, index=["C1", "C2", "C3"])
    fig = s.call("dashboard", t)
    expect.true(isinstance(fig, go.Figure), f"`dashboard(table)` should return a plotly Figure; it returned {short(fig)}.")
    titles = [a.text for a in fig.layout.annotations if a.text]
    expect.true(len(titles) >= 3, f"The dashboard should have at least three titled panels; it has {len(titles)} panel titles.")
    expect.true(any(isinstance(tr, go.Bar) for tr in fig.data), "The dashboard should draw at least one figure as bars.")
    for tr in fig.data:
        horizontal = isinstance(tr, go.Bar) and tr.orientation == "h"
        ref = (tr.xaxis or "x") if horizontal else (tr.yaxis or "y")
        key = ("xaxis" if horizontal else "yaxis") + ref[1:]
        axis = fig.layout[key]
        expect.true(bool(axis.title.text), f"The axis {key}, which carries the numbers of '{tr.name}', has no title: say what they are.")
        if isinstance(tr, go.Bar) and axis.range is not None:
            lo, hi = axis.range
            expect.true(min(lo, hi) <= 0 <= max(lo, hi), f"The axis {key} is cut at {axis.range}: bars must start at zero.")


@check("The weekly note", concept="ds.chart_design",
       feedback="report.md needs Summary, Exceptions and Limitations (at least 15 words each); Summary must state the largest "
       "1-day 99% VaR and the median across clients, written from the computed table.")
def note(s):
    s.report(["Summary", "Exceptions", "Limitations"], min_words=15)
    t = s.var("table") if s.has("table") else None
    if not isinstance(t, pd.DataFrame):
        t = s.call("pack_all", HOLD, ACC, CLI, PRICES, FX, HIST)
    s.expect_figures_reported({"the largest 1-day 99% VaR": float(t["var_99"].max()), "the median": float(t["var_99"].median())})


@check("Nothing it is given changes", category="quality", concept="risk.concentration",
       feedback="Merge, filter and pivot copies; holdings, accounts, clients, prices, rates and histories must come back "
       "unchanged.")
def no_mutation(s):
    few = HOLD[HOLD["account_id"].isin(ACC[ACC["client_id"].isin(["C030", "C001"])]["account_id"])]
    s.expect_no_mutation("pack_all", few.copy(), ACC.copy(), CLI.copy(), PRICES.copy(), FX.copy(), {"bear": HIST["bear"].copy()})


@check("Hidden check", hidden=True, category="correctness", concept="risk.historical_scenarios",
       feedback="A hidden run of the whole pack for a few clients on a price history that never happened: your rows differ "
       "from the reference. Nothing may depend on the firm's own prices, on every client being present, or on the price "
       "table having only date, ticker and close.")
def other_market(s):
    few = HOLD[HOLD["account_id"].isin(ACC[ACC["client_id"].isin(["C005", "C021", "C036"])]["account_id"])]
    env = HIST["regime_change"]
    got = s.call("pack_all", few, ACC, CLI, env, FX, HIST)
    expect.true(isinstance(got, pd.DataFrame) and set(got.index) == {"C005", "C021", "C036"},
                f"`pack_all` on three clients should have three rows; it has {short(getattr(got, 'index', got))}.")
    for client in ("C005", "C021", "C036"):
        compare(s, got, client, env, "pack_all(a hidden market)")

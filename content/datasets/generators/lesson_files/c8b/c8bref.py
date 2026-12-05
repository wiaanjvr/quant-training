"""Independent references for C8.6 to C8.11 (docs/briefs/c8_definitions.md sections 9 to 14), used by the figure
scripts in this folder to compute every number the lessons quote. Independent of the player-facing solutions.

Run scripts here with the sandbox Python: ../../../../../backend/sandbox/.venv/bin/python <script>.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]  # repository root
CONTENT = ROOT / "content"
V1 = CONTENT / "datasets" / "v1"
LESSON_DATA = CONTENT / "datasets" / "lessons" / "C8"
sys.path.insert(0, str(ROOT / "backend" / "sandbox"))
from qcheck import backtest  # noqa: E402  (the firm's reference engine)

FACTORS = CONTENT / "lessons" / "C8" / "C8.4" / "files" / "factors_monthly.csv"


# ---------------------------------------------------------------- monthly screening world
def panel(name="signal_panel.parquet"):
    return pd.read_parquet(LESSON_DATA / name)


def returns_table(p):
    return p.pivot(index="return_date", columns="company_id", values="next_return").sort_index()


def monthly_rf(index):
    f = pd.read_csv(FACTORS, parse_dates=["date"]).set_index("date")
    return f["RF"].reindex(index)


def long_to_wide(frame, value="weight"):
    return frame.pivot(index="date", columns="company_id", values=value).fillna(0.0)


def quintile_top(p, column, q=5):
    """Long targets: top q-tile of `column` among rows with it, equal weights (rows in date, company_id order)."""
    d = p[p[column].notna()].sort_values(["date", "company_id"], kind="stable")
    g = d.groupby("date")[column].transform(lambda s: pd.qcut(s.rank(method="first"), q, labels=False) + 1)
    top = d[g == q]
    w = 1.0 / top.groupby("date")["company_id"].transform("count")
    return pd.DataFrame({"date": top["date"].values, "company_id": top["company_id"].values, "weight": w.values})


def equal_weight_all(p):
    d = p.sort_values(["date", "company_id"], kind="stable")
    w = 1.0 / d.groupby("date")["company_id"].transform("count")
    return pd.DataFrame({"date": d["date"].values, "company_id": d["company_id"].values, "weight": w.values})


def trades_from(result, returns):
    """Per-asset trades (target minus drifted) from qcheck.backtest's held weights."""
    held = result["held"].to_numpy()
    r = returns.reindex(columns=result["held"].columns).fillna(0.0).to_numpy()
    net = result["net"].to_numpy()
    before = np.zeros_like(held)
    for t in range(1, len(held)):
        before[t] = held[t - 1] * (1 + r[t - 1]) / (1 + net[t - 1]) if 1 + net[t - 1] > 0 else 0.0
    trades = held - before
    trades[np.abs(trades) < 1e-15] = 0.0
    return pd.DataFrame(trades, index=result["held"].index, columns=result["held"].columns)


def active_stats(port, bench):
    act = port - bench
    n = len(act)
    return {"active": 12 * act.mean(), "te": act.std(ddof=1) * np.sqrt(12),
            "t": act.mean() / (act.std(ddof=1) / np.sqrt(n)), "months": n}


# ---------------------------------------------------------------- daily sixty-share world
def usd_prices(local=None):
    """Wide USD closes of the sixty shares (v1 market, or an environment's local closes)."""
    sec = pd.read_csv(V1 / "market" / "securities.csv").set_index("ticker")
    fx = pd.read_csv(V1 / "market" / "fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
    fx["USD"] = 1.0
    if local is None:
        local = pd.read_csv(V1 / "market" / "prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
    rate = fx.reindex(local.index)[sec["currency"].reindex(local.columns).to_numpy()].to_numpy()
    return pd.DataFrame(local.to_numpy() * rate, index=local.index, columns=local.columns)


def environment(name):
    p = pd.read_parquet(V1 / "environments" / f"{name}_prices.parquet")
    p["date"] = pd.to_datetime(p["date"])
    local = p.pivot(index="date", columns="ticker", values="close")
    return usd_prices(local), p


def daily_rf():
    yc = pd.read_csv(V1 / "finance" / "yield_curves.csv", parse_dates=["date"])
    return yc[(yc["currency"] == "USD") & (yc["tenor"] == "3M")].set_index("date")["yield"] / 252


def month_ends(index):
    s = pd.Series(index, index=index)
    return pd.DatetimeIndex(s.groupby([index.year, index.month]).max().to_numpy())


def low_vol_targets(prices, window=63, n=15):
    """C8.6 Master: at each month end, the n shares with the lowest trailing vol of `window` daily returns, 1/n each."""
    r = prices.pct_change(fill_method=None)
    rows = {}
    for d in month_ends(prices.index):
        i = prices.index.get_loc(d)
        if i < window:
            continue
        part = r.iloc[i - window + 1:i + 1]
        ok = part.notna().all()
        vol = part.loc[:, ok].std(ddof=1)
        chosen = vol.sort_values(kind="stable").index[:n]
        row = pd.Series(0.0, index=prices.columns)
        row[chosen] = 1.0 / n
        rows[d] = row
    return pd.DataFrame(rows).T


def evaluate_low_vol(prices, risk_free, lag=1, cost_bps=10.0, window=63, n=15):
    w = low_vol_targets(prices, window, n)
    r = prices.pct_change(fill_method=None).iloc[1:]
    r = r[r.index > w.index[0]]
    return backtest(w, r, cost_bps, lag=lag, risk_free=risk_free.reindex(r.index).fillna(0.0))


# ---------------------------------------------------------------- C8.7: value and reversal, costs, capacity
def liquidity():
    return pd.read_parquet(LESSON_DATA / "liquidity.parquet")


def zscore(x):
    x = x.clip(x.quantile(0.01), x.quantile(0.99))
    return (x - x.mean()) / x.std(ddof=1)


def value_reversal(p, returns):
    """Long targets: top fifth of z(ln bm) + z(-last month's return), among companies with bm > 0 and a last return."""
    d = p[["date", "company_id", "bm"]].copy()
    stacked = returns.stack().rename("last").rename_axis(["date", "company_id"]).reset_index()
    d = d.merge(stacked, on=["date", "company_id"], how="left")
    d = d[(d["bm"] > 0) & d["last"].notna()].sort_values(["date", "company_id"], kind="stable")
    d["composite"] = d.groupby("date")["bm"].transform(lambda b: zscore(np.log(b))) + d.groupby("date")["last"].transform(lambda r: zscore(-r))
    g = d.groupby("date")["composite"].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False) + 1)
    top = d[g == 5]
    w = 1.0 / top.groupby("date")["company_id"].transform("count")
    return pd.DataFrame({"date": top["date"].values, "company_id": top["company_id"].values, "weight": w.values}), d


def cost_bps(q_usd_m, adv, spread, vol, commission=3.0, y=0.5):
    return commission + spread / 2 + 1e4 * y * vol * np.sqrt(q_usd_m / adv)


def trade_costs(trades, decision_of_row, liq, aum, commission=3.0, y=0.5, spread_mult=1.0, adv_mult=1.0):
    """Monthly cost (fraction of the portfolio) of the gross run's trades, each priced with its decision date's liquidity.
    Also returns the fixed (commission + half spread) and impact parts, and impact per sqrt(AUM)."""
    t = trades.stack().rename("trade").rename_axis(["row", "company_id"]).reset_index()
    t = t[t["trade"].abs() > 0]
    t["date"] = t["row"].map(decision_of_row)
    t = t.merge(liq, on=["date", "company_id"], how="left")
    a = t["trade"].abs()
    spread = t["spread_bps"] * spread_mult
    adv = t["adv_usd_m"] * adv_mult
    fixed = a * (commission + spread / 2) / 1e4
    impact_unit = a * y * t["daily_vol"] * np.sqrt(a / adv)  # times sqrt(AUM) gives the impact fraction
    t["cost"] = fixed + impact_unit * np.sqrt(aum)
    t["fixed"], t["impact_unit"] = fixed, impact_unit
    by = t.groupby("row")[["cost", "fixed", "impact_unit"]].sum()
    return by, t


# ---------------------------------------------------------------- C8.8: momentum, reversal, half-lives, crash exposure
def month_end_closes(prices):
    return prices.loc[month_ends(prices.index)]


def momentum_scores(monthly, lookback=6, skip=1):
    return monthly.shift(skip) / monthly.shift(lookback) - 1


def xs_spread(scores, monthly, n=12):
    """Top n minus bottom n by score (rank first, column order), equal weights, earned over the next month."""
    nxt = monthly.pct_change(fill_method=None).shift(-1)
    out = {}
    for k, d in enumerate(scores.index[:-1]):
        s = scores.loc[d]
        if s.isna().any():
            continue
        rk = s.rank(method="first")
        r = nxt.loc[d]
        out[scores.index[k + 1]] = r[rk > len(s) - n].mean() - r[rk <= n].mean()
    return pd.Series(out)


def ts_momentum(scores, monthly):
    """Each asset long (+1/N) if its own score is positive, short (-1/N) if negative, earned over the next month."""
    nxt = monthly.pct_change(fill_method=None).shift(-1)
    out = {}
    for k, d in enumerate(scores.index[:-1]):
        s = scores.loc[d]
        if s.isna().any():
            continue
        out[scores.index[k + 1]] = float((np.sign(s) / len(s) * nxt.loc[d]).sum())
    return pd.Series(out)


def ar1(x):
    x = np.asarray(x, float)
    X = np.column_stack([np.ones(len(x) - 1), x[:-1]])
    phi = np.linalg.lstsq(X, x[1:], rcond=None)[0][1]
    return phi, (np.log(0.5) / np.log(phi) if 0 < phi < 1 else (np.inf if phi >= 1 else np.nan))


def beta_gap(prices, market, lookback=6, skip=1, n=12, window=126):
    """At each month end: mean trailing beta (window daily returns on the market) of the top n minus the bottom n."""
    monthly = month_end_closes(prices)
    scores = momentum_scores(monthly, lookback, skip)
    r = prices.pct_change(fill_method=None)
    m = market.pct_change()
    out = {}
    for d in scores.index:
        s = scores.loc[d]
        i = prices.index.get_loc(d)
        if s.isna().any() or i < window:
            continue
        rr = r.iloc[i - window + 1:i + 1].to_numpy()
        mm = m.iloc[i - window + 1:i + 1].to_numpy()
        mc = mm - mm.mean()
        beta = ((rr - rr.mean(axis=0)) * mc[:, None]).sum(axis=0) / (mc @ mc)
        rk = s.rank(method="first").to_numpy()
        out[d] = beta[rk > len(s) - n].mean() - beta[rk <= n].mean()
    return pd.Series(out)


# ---------------------------------------------------------------- C8.9: the dual listing
def dual_listing():
    d = pd.read_csv(HERE / "out" / "dual_listing.csv", parse_dates=["date"]).set_index("date")
    fx = pd.read_csv(V1 / "market" / "fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
    return d, fx


def parity_discount(hopl, honv, gbp, eur, ratio=2.0):
    both = pd.concat([hopl, honv, gbp, eur], axis=1, join="inner").dropna().sort_index()
    return np.log(ratio * both.iloc[:, 0] * both.iloc[:, 2]) - np.log(both.iloc[:, 1] * both.iloc[:, 3])


def df_test(x, constant=True):
    x = np.asarray(x, float)
    dx, lag = np.diff(x), x[:-1]
    X = np.column_stack([np.ones(len(lag)), lag]) if constant else lag[:, None]
    b = np.linalg.lstsq(X, dx, rcond=None)[0]
    e = dx - X @ b
    s2 = e @ e / (len(dx) - X.shape[1])
    se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))
    return b[-1] / se[-1], b[-1]


def zscore_rolling(d, window):
    return ((d - d.rolling(window).mean()) / d.rolling(window).std()).iloc[window - 1:]


def spread_positions(d, window=126, entry=2.0, exit=0.5, stop=4.0):
    z = zscore_rolling(d, window)
    pos, out, cooling = 0, {}, False
    for day, value in z.items():
        if cooling and abs(value) < entry:
            cooling = False
        if pos == 0 and not cooling:
            if value <= -entry:
                pos = 1
            elif value >= entry:
                pos = -1
        elif pos == 1:
            if value <= -stop:
                pos, cooling = 0, True
            elif value >= -exit:
                pos = 0
        elif pos == -1:
            if value >= stop:
                pos, cooling = 0, True
            elif value <= exit:
                pos = 0
        out[day] = pos
    return pd.Series(out, dtype=float)


# ---------------------------------------------------------------- C8.10: regimes
STRESS = ("bear", "high_volatility")


def market_and_labels(env="v1"):
    if env == "v1":
        lv = pd.read_csv(V1 / "market" / "index.csv", parse_dates=["date"]).set_index("date")["level"]
        lab = pd.read_csv(V1 / "market" / "regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
    else:
        m = pd.read_csv(V1 / "environments" / f"{env}_market.csv", parse_dates=["date"]).set_index("date")
        lv, lab = m["index"], m["regime"]
    return lv, lab


def regime_indicators(levels, vol_window=21, trend_window=63, vol_limit=0.20):
    r = levels.pct_change()
    vol = r.rolling(vol_window).std() * np.sqrt(252)
    trend = levels / levels.rolling(trend_window).mean() - 1
    df = pd.DataFrame({"vol": vol, "trend": trend}).dropna()
    df["stress"] = ((df["vol"] > vol_limit) | (df["trend"] < 0)).astype(int)
    return df


def spells(labels, start_from):
    """Runs of consecutive stress-labelled rows starting on or after start_from: (start, end, rows)."""
    s = labels.isin(STRESS).to_numpy()
    idx = labels.index
    out, k = [], 0
    while k < len(s):
        if not s[k]:
            k += 1
            continue
        j = k
        while j + 1 < len(s) and s[j + 1]:
            j += 1
        if idx[k] >= start_from:
            out.append((idx[k], idx[j]))
        k = j + 1
    return out


def detection_lags(flags, labels):
    rows = []
    for a, b in spells(labels, flags.index[0]):
        inside = flags.loc[a:b]
        hit = np.flatnonzero(inside.to_numpy() == 1)
        rows.append({"start": a, "end": b, "days": len(inside), "lag": float(hit[0]) if len(hit) else np.nan})
    return pd.DataFrame(rows, columns=["start", "end", "days", "lag"])


# ---------------------------------------------------------------- C8.11: the thirty founder variations
MEASURES = {"stake": "founder_stake", "score": "score", "signal": "signal"}
GROUPS = (2, 3, 5, 10, 20)


def variation_returns(p):
    """Monthly long-short returns of the thirty variations: measure x number of groups x weighting, top minus bottom."""
    out = {}
    nxt = dict(zip(p["date"], p["return_date"]))
    for short, col in MEASURES.items():
        d = p[p[col].notna() & ((p[col] > 0) if col == "founder_stake" else True)].sort_values(["date", "company_id"], kind="stable")
        for q in GROUPS:
            g = d.groupby("date")[col].transform(lambda s: pd.qcut(s.rank(method="first"), q, labels=False) + 1)
            for wt in ("ew", "vw"):
                legs = {}
                for side, grp in (("top", q), ("bottom", 1)):
                    x = d[g == grp]
                    if wt == "ew":
                        legs[side] = x.groupby("date")["next_return"].mean()
                    else:
                        legs[side] = (x["next_return"] * x["mcap"]).groupby(x["date"]).sum() / x.groupby("date")["mcap"].sum()
                s = legs["top"] - legs["bottom"]
                s.index = s.index.map(nxt)
                out[f"{short}_q{q}_{wt}"] = s
    return pd.DataFrame(out).sort_index()


def ann_sharpe(x, ppy=12):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * np.sqrt(ppy)


def pair_grid():
    out = []
    for w in (63, 126):
        for e in (1.5, 2.0, 2.5):
            for x in (0.0, 0.5):
                for s in (3.0, 4.0):
                    out.append((f"w{w}_e{e}_x{x}_s{s}", (w, e, x, s)))
    return out


def grid_returns(discount, usd, grid, cost=0.0010):
    r = usd.pct_change().iloc[1:]
    spread = r.iloc[:, 0] - r.iloc[:, 1]
    cols = {}
    for name, (w, e, x, s) in grid:
        p = spread_positions(discount, w, e, x, s).reindex(usd.index).fillna(0.0)
        prev = p.shift(1).fillna(0.0)
        prev2 = p.shift(2).fillna(0.0)
        net = prev * (usd.iloc[:, 0].pct_change() - usd.iloc[:, 1].pct_change()) - cost * 2 * (prev - prev2).abs()
        cols[name] = net.iloc[1:]
    return pd.DataFrame(cols)

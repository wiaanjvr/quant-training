import numpy as np
import pandas as pd

from qcheck import backtest, check, expect, short

PANEL = pd.read_parquet("signal_panel.parquet")
LIQ = pd.read_parquet("liquidity.parquet")
R = PANEL.pivot(index="return_date", columns="company_id", values="next_return").sort_index()
DATES = sorted(PANEL["date"].unique())
DECIDED = dict(zip(R.index, DATES))
FIELDS = {"vr_capacity": "number", "vr_net_25": "number", "vr_net_250": "number", "founder_capacity": "number",
          "founder_net_250": "number", "vr_fixed_crisis": "number", "vr_impact_crisis": "number", "vr_capacity_crisis": "number",
          "run_in_sleeve": "bool", "explanation": "text"}


def z(x):
    lo, hi = np.percentile(x, [1, 99])
    x = np.clip(x, lo, hi)
    return (x - x.mean()) / x.std(ddof=1)


def top_fifth(ids, score):
    rank = pd.Series(score).rank(method="first").to_numpy()
    return ids[rank > np.quantile(np.arange(1, len(ids) + 1), 0.8)]


def ref_targets():
    vr, fo = {}, {}
    for d, g in PANEL.groupby("date"):
        g = g.sort_values("company_id")
        s = g[g["score"].notna()]
        fo[d] = top_fifth(s["company_id"].to_numpy(), s["score"].to_numpy())
        if d in R.index:
            last = R.loc[d].reindex(g["company_id"]).to_numpy()
            ok = (g["bm"].to_numpy() > 0) & ~np.isnan(last)
            vr[d] = top_fifth(g["company_id"].to_numpy()[ok], z(np.log(g["bm"].to_numpy()[ok])) + z(-last[ok]))
    def table(chosen):
        return pd.DataFrame([{"date": d, "company_id": c, "weight": 1.0 / len(ids)} for d, ids in chosen.items() for c in ids])
    return table(vr), table(fo)


def wide(t):
    return t.pivot(index="date", columns="company_id", values="weight").fillna(0.0)


EVERY = PANEL[["date", "company_id"]].assign(weight=1.0 / PANEL.groupby("date")["company_id"].transform("count"))
BENCH = backtest(wide(EVERY), R, 0.0, periods_per_year=12)


def gross_trades(targets):
    run = backtest(wide(targets), R, 0.0, periods_per_year=12)
    months = R.index[R.index > targets["date"].min()]
    held, r, net = run["held"].to_numpy(), R.fillna(0.0).to_numpy(), run["net"].to_numpy()
    before = np.vstack([np.zeros(held.shape[1]), held[:-1] * (1 + r[:-1]) / (1 + net[:-1, None])])
    trades = pd.DataFrame(held - before, index=R.index, columns=R.columns).loc[months].stack().rename("trade").reset_index()
    trades.columns = ["row", "company_id", "trade"]
    trades = trades[trades["trade"].abs() > 1e-15]
    trades["date"] = trades["row"].map(DECIDED)
    return 12 * (run["net"] - BENCH["net"]).loc[months].mean(), trades[["date", "company_id", "trade"]].reset_index(drop=True)


def ref_capacity(G, trades, liq, commission=3.0, y=0.5):
    """Monthly sums, then means: F and k from their definitions, each trade at its own liquidity."""
    t = trades[trades["trade"] != 0]
    n = t["date"].nunique()
    t = t.merge(liq, on=["date", "company_id"])
    a = t["trade"].abs().to_numpy()
    fixed = float(np.sum(a * (commission + t["spread_bps"].to_numpy() / 2) / 1e4))
    unit = float(np.sum(a * y * t["daily_vol"].to_numpy() * np.sqrt(a / t["adv_usd_m"].to_numpy())))
    F, k = 12 * fixed / n, 12 * unit / n
    return {"fixed": F, "impact": k, "capacity_usd_m": ((G - F) / k) ** 2 if G > F else 0.0}


VR_T, FO_T = ref_targets()
VR_G, VR_TRADES = gross_trades(VR_T)
FO_G, FO_TRADES = gross_trades(FO_T)
VR = ref_capacity(VR_G, VR_TRADES, LIQ)
FO = ref_capacity(FO_G, FO_TRADES, LIQ)
CRISIS = LIQ.assign(spread_bps=5 * LIQ["spread_bps"], adv_usd_m=0.4 * LIQ["adv_usd_m"])
VR_CRISIS = ref_capacity(VR_G, VR_TRADES, CRISIS)


def net(G, parts, aum):
    return G - parts["fixed"] - parts["impact"] * np.sqrt(aum)


def same_capacity(s, G, trades, liq, label, **kwargs):
    got = s.call("capacity", G, trades, liq, **kwargs)
    ref = ref_capacity(G, trades, liq, **{"commission": kwargs.get("commission_bps", 3.0), "y": kwargs.get("impact_coef", 0.5)})
    expect.true(isinstance(got, dict) and {"fixed", "impact", "capacity_usd_m"} <= set(got),
                f"`capacity({label})` should return a dict with fixed, impact and capacity_usd_m; it returned {short(got)}.")
    for k in ("fixed", "impact", "capacity_usd_m"):
        expect.close(got[k], ref[k], kind="numerical", what=f'capacity({label})["{k}"]')


@check("capacity: two trades worked out by hand", concept="qr.slippage",
       feedback="Over the distinct dates: fixed = 12 x mean of sum |trade| (commission + spread/2) / 10,000; impact = 12 x "
       "mean of sum |trade|^1.5 x impact_coef x daily_vol / sqrt(ADV); capacity = ((G - fixed) / impact)^2, or 0.")
def by_hand(s):
    liq = pd.DataFrame({"date": pd.to_datetime(["2025-03-31"] * 2), "company_id": [1, 2], "adv_usd_m": [1.0, 4.0],
                        "spread_bps": [20.0, 10.0], "daily_vol": [0.02, 0.02]})
    trades = pd.DataFrame({"date": pd.to_datetime(["2025-03-31"] * 2), "company_id": [1, 2], "trade": [0.04, -0.04]})
    # fixed: 12 x 0.08 x ... = 12 x (0.04 x 13 + 0.04 x 8) / 1e4; impact: 12 x 0.5 x 0.02 x 0.008 x (1 + 0.5)
    got = s.call("capacity", 0.01, trades, liq)
    expect.close(got["fixed"], 12 * (0.04 * 13 + 0.04 * 8) / 1e4, kind="numerical", what='capacity(...)["fixed"]')
    expect.close(got["impact"], 12 * 0.5 * 0.02 * 0.04 ** 1.5 * 1.5, kind="numerical", what='capacity(...)["impact"]')
    room = 0.01 - 12 * 0.84 / 1e4
    expect.close(got["capacity_usd_m"], (room / (12 * 0.5 * 0.02 * 0.04 ** 1.5 * 1.5)) ** 2, kind="numerical", what='capacity(...)["capacity_usd_m"]')


@check("capacity: the value-and-reversal portfolio's trades", concept="qr.slippage",
       feedback="Price every nonzero trade with the liquidity row of its own date and company; average the yearly sums "
       "over the distinct dates in the trades.")
def vr_capacity(s):
    same_capacity(s, VR_G, VR_TRADES, LIQ, "vr_gross, vr_trades, liquidity")


@check("FINDINGS: the value-and-reversal portfolio's capacity", concept="qr.net_of_cost",
       feedback="The gross active return over the months the portfolio holds positions, its gross trades by decision "
       "date, then net(A) = G - fixed - impact x sqrt(A) at USD 25m and 250m.")
def findings_vr(s):
    f = s.findings(FIELDS)
    expect.close(f["vr_capacity"], VR["capacity_usd_m"], kind="numerical", what='FINDINGS["vr_capacity"]')
    expect.close(f["vr_net_25"], net(VR_G, VR, 25), kind="numerical", what='FINDINGS["vr_net_25"]')
    expect.close(f["vr_net_250"], net(VR_G, VR, 250), kind="numerical", what='FINDINGS["vr_net_250"]')


@check("FINDINGS: the founder portfolio's capacity", concept="qr.signal_decay",
       feedback="The same calculation for the founder portfolio: its gross active return over all its months and its "
       "own trades.")
def findings_founder(s):
    f = s.findings(FIELDS)
    expect.close(f["founder_capacity"], FO["capacity_usd_m"], kind="numerical", what='FINDINGS["founder_capacity"]')
    expect.close(f["founder_net_250"], net(FO_G, FO, 250), kind="numerical", what='FINDINGS["founder_net_250"]')


@check("FINDINGS: in a liquidity crisis", concept="qr.cost_models",
       feedback="Spreads five times wider and ADV 40% of normal on every row, the same trades and the same gross edge.")
def findings_crisis(s):
    f = s.findings(FIELDS)
    expect.close(f["vr_fixed_crisis"], VR_CRISIS["fixed"], kind="numerical", what='FINDINGS["vr_fixed_crisis"]')
    expect.close(f["vr_impact_crisis"], VR_CRISIS["impact"], kind="numerical", what='FINDINGS["vr_impact_crisis"]')
    expect.close(f["vr_capacity_crisis"], VR_CRISIS["capacity_usd_m"], tol=1e-9, what='FINDINGS["vr_capacity_crisis"]')


@check("The verdict follows from the evidence", concept="qr.slippage",
       feedback="Compare each strategy's net active return at USD 250m with zero.")
def verdict(s):
    f = s.findings(FIELDS)
    expect.true(not f["run_in_sleeve"], f'`FINDINGS["run_in_sleeve"]`: at USD 250m the net active returns are '
                f'{net(VR_G, VR, 250):.4f} and {net(FO_G, FO, 250):.4f} a year.')


@check("report.md: capacity and limitations, with the figures", concept="qr.slippage",
       feedback="Your code must write report.md with sections headed Capacity and Limitations (30 words each at least), "
       "stating both capacities, the value-and-reversal net active return at USD 250m and its fixed costs in a crisis.")
def report(s):
    s.report(["Capacity", "Limitations"])
    s.expect_figures_reported({"the value-and-reversal capacity": VR["capacity_usd_m"], "the founder capacity": FO["capacity_usd_m"],
                               "the net active return at USD 250m": net(VR_G, VR, 250), "the crisis fixed costs": VR_CRISIS["fixed"]})


@check("Nothing passed in is changed", category="quality", concept="qr.cost_models",
       feedback="Merge into new objects; never add a column to the caller's trades or liquidity.")
def no_mutation(s):
    s.expect_no_mutation("capacity", VR_G, VR_TRADES.head(2000).copy(), LIQ.head(20000).copy())


@check("Hidden check", hidden=True, category="correctness", concept="qr.slippage",
       feedback="A hidden check runs capacity on another strategy's trades with its own liquidity, commission and impact "
       "coefficient: every term must come from the arguments, and each trade must meet its own date's liquidity.")
def other(s):
    rng = np.random.default_rng(20261211)
    dates = pd.date_range("2030-01-31", periods=6, freq="ME")
    liq = pd.DataFrame([(d, c) for d in dates for c in range(1, 41)], columns=["date", "company_id"])
    liq["adv_usd_m"] = rng.uniform(0.5, 20, len(liq))
    liq["spread_bps"] = rng.uniform(3, 60, len(liq))
    liq["daily_vol"] = rng.uniform(0.01, 0.04, len(liq))
    trades = liq[["date", "company_id"]].sample(150, random_state=11).reset_index(drop=True)
    trades["trade"] = rng.normal(0, 0.01, len(trades))
    same_capacity(s, 0.05, trades.sample(frac=1.0, random_state=3), liq.sample(frac=1.0, random_state=4),
                  "another strategy, commission_bps=5, impact_coef=0.8", commission_bps=5.0, impact_coef=0.8)


@check("Hidden check", hidden=True, category="edge", concept="qr.slippage",
       feedback="A hidden check gives capacity a gross edge smaller than the fixed costs, and a trade in a company with no "
       "liquidity row that month (it costs nothing): the capacity is then zero, not a negative or imaginary size.")
def no_room(s):
    liq = pd.DataFrame({"date": pd.to_datetime(["2025-03-31"] * 2), "company_id": [1, 2], "adv_usd_m": [1.0, 4.0],
                        "spread_bps": [20.0, 10.0], "daily_vol": [0.02, 0.02]})
    trades = pd.DataFrame({"date": pd.to_datetime(["2025-03-31"] * 3), "company_id": [1, 2, 3], "trade": [0.04, -0.04, -0.01]})
    same_capacity(s, 0.0005, trades, liq, "a thin edge")

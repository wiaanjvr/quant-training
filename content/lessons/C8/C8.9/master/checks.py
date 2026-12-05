import numpy as np
import pandas as pd

from qcheck import check, expect, short

PRICES = pd.read_csv("dual_listing.csv", parse_dates=["date"]).set_index("date")
FX = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
IDX = PRICES.index
DISC = pd.Series(np.log(2 * PRICES["HOPL"].to_numpy() * FX.loc[IDX, "GBP"].to_numpy() / (PRICES["HONV"].to_numpy() * FX.loc[IDX, "EUR"].to_numpy())), index=IDX)
COLUMNS = ["entry", "exit", "side", "entry_discount", "exit_discount", "worst_discount", "days", "gain", "adverse"]
FIELDS = {"trades": "number", "total_gain": "number", "worst_adverse": "number", "worst_adverse_on_capital": "number",
          "longest_days": "number", "carry": "number", "pre_episode_df_t": "number", "free_money": "bool", "explanation": "text"}


def positions(d, window=126, entry=2.0, exit=0.5, stop=4.0):
    v = d.to_numpy()
    out, state, wait = [], 0, False
    for i in range(window - 1, len(v)):
        part = v[i - window + 1:i + 1]
        z = (v[i] - part.mean()) / part.std(ddof=1)
        if wait and abs(z) < entry:
            wait = False
        if state == 0 and not wait:
            state = 1 if z <= -entry else (-1 if z >= entry else 0)
        elif (state == 1 and z <= -stop) or (state == -1 and z >= stop):
            state, wait = 0, True
        elif (state == 1 and z >= -exit) or (state == -1 and z <= exit):
            state = 0
        out.append(state)
    return pd.Series(out, index=d.index[window - 1:], dtype=float)


def ref_log(discount, pos):
    """Runs of equal nonzero positions: each run is a trade from its first day to the first day after it."""
    p = pos.to_numpy()
    d = discount.reindex(pos.index).to_numpy()
    rows, k = [], 0
    while k < len(p):
        if p[k] == 0:
            k += 1
            continue
        j = k
        while j + 1 < len(p) and p[j + 1] == p[k]:
            j += 1
        closed = j + 1 < len(p)
        end = j + 1 if closed else j
        held = d[k:end + 1]
        worst = held.min() if p[k] > 0 else held.max()
        rows.append({"entry": pos.index[k], "exit": pos.index[end] if closed else pd.NaT, "side": p[k],
                     "entry_discount": d[k], "exit_discount": d[end], "worst_discount": worst, "days": end - k,
                     "gain": p[k] * (d[end] - d[k]), "adverse": p[k] * (worst - d[k])})
        k = j + 1
    return pd.DataFrame(rows, columns=COLUMNS)


def df_t(x):
    x = np.asarray(x, float)
    y, z = np.diff(x), x[:-1]
    zc = z - z.mean()
    g = zc @ (y - y.mean()) / (zc @ zc)
    e = (y - y.mean()) - g * zc
    return g / np.sqrt(e @ e / (len(y) - 2) / (zc @ zc))


POS = positions(DISC)
LOG = ref_log(DISC, POS)
WORST = LOG["adverse"].min()


def same_log(s, discount, pos, label):
    got = s.call("trade_log", discount, pos)
    ref = ref_log(discount, pos)
    expect.true(isinstance(got, pd.DataFrame) and set(COLUMNS) <= set(got.columns),
                f"`trade_log({label})` should return a DataFrame with the columns {COLUMNS}; it returned {short(got)}.")
    expect.equal(len(got), len(ref), what=f"len(trade_log({label}))")
    g = got.reset_index(drop=True)
    expect.true(list(pd.DatetimeIndex(g["entry"])) == list(ref["entry"]), f"`trade_log({label})['entry']` should be {list(ref['entry'].dt.date)}.")
    same_exit = [(pd.isna(a) and pd.isna(b)) or a == b for a, b in zip(pd.DatetimeIndex(g["exit"]), ref["exit"])]
    expect.true(all(same_exit), f"`trade_log({label})['exit']` should be {[None if pd.isna(x) else x.date() for x in ref['exit']]} (NaT for a trade still open).")
    for c in ("side", "entry_discount", "exit_discount", "worst_discount", "days", "gain", "adverse"):
        expect.true(np.allclose(g[c].to_numpy(float), ref[c].to_numpy(float), atol=1e-12),
                    f"`trade_log({label})['{c}']` should be {[round(x, 4) for x in ref[c]]}; it is {[round(float(x), 4) for x in g[c]]}.")


@check("trade_log: the rule's trades on Halvard Ostrand", concept="qr.arbitrage_limits",
       feedback="A trade opens on the day the position becomes nonzero (or changes sign) and closes on the first day it "
       "is different; the worst discount is the most adverse close from entry to exit, both included; days count the "
       "rows from entry to exit.")
def log_v1(s):
    same_log(s, DISC, POS, "discount, positions")


@check("FINDINGS: the trades and what they gained", concept="qr.spread_trading",
       feedback="The number of trades and the sum of their gains, side x (exit discount - entry discount).")
def findings_gain(s):
    f = s.findings(FIELDS)
    expect.close(f["trades"], len(LOG), tol=0, what='FINDINGS["trades"]')
    expect.close(f["total_gain"], LOG["gain"].sum(), kind="numerical", what='FINDINGS["total_gain"]')


@check("FINDINGS: the worst moment, the time and the carry", concept="qr.arbitrage_limits",
       feedback="The most negative adverse move; times 25 / 10 for USD 25m a leg on USD 10m of capital; the longest "
       "trade in days; carry = the sum of days x (0.0075 + 0.0050) / 252.")
def findings_risk(s):
    f = s.findings(FIELDS)
    expect.close(f["worst_adverse"], WORST, kind="numerical", what='FINDINGS["worst_adverse"]')
    expect.close(f["worst_adverse_on_capital"], 2.5 * WORST, kind="numerical", what='FINDINGS["worst_adverse_on_capital"]')
    expect.close(f["longest_days"], LOG["days"].max(), tol=0, what='FINDINGS["longest_days"]')
    expect.close(f["carry"], (LOG["days"] * 0.0125 / 252).sum(), kind="numerical", what='FINDINGS["carry"]')


@check("FINDINGS: what the test said before the widening", concept="qr.pairs_cointegration",
       feedback="The Dickey-Fuller t, with a constant, of the discount on the dates before 2025-10-13 only.")
def findings_before(s):
    f = s.findings(FIELDS)
    expect.close(f["pre_episode_df_t"], df_t(DISC[DISC.index < "2025-10-13"]), kind="numerical", what='FINDINGS["pre_episode_df_t"]')


@check("The verdict follows from the evidence", concept="qr.arbitrage_limits",
       feedback="Free money would need a guaranteed, costless, riskless convergence.")
def verdict(s):
    f = s.findings(FIELDS)
    expect.true(not f["free_money"], f'`FINDINGS["free_money"]`: one trade was {2.5 * WORST:.3f} of capital against the firm at its worst.')


@check("report.md: risks and limitations, with the figures", concept="qr.arbitrage_limits",
       feedback="Your code must write report.md with sections headed Risks and Limitations (30 words each at least), "
       "stating the worst loss on capital, the carry, the Dickey-Fuller t before the widening and the total gain.")
def report(s):
    s.report(["Risks", "Limitations"])
    s.expect_figures_reported({"the worst loss on capital": 2.5 * WORST, "the carry": (LOG["days"] * 0.0125 / 252).sum(),
                               "the Dickey-Fuller t before the widening": df_t(DISC[DISC.index < "2025-10-13"]),
                               "the total gain": LOG["gain"].sum()})


@check("Nothing passed in is changed", category="quality", concept="qr.spread_trading",
       feedback="Read the inputs; build the log in a new DataFrame.")
def no_mutation(s):
    s.expect_no_mutation("trade_log", DISC.copy(), POS.copy())


@check("Hidden check", hidden=True, category="edge", concept="qr.spread_trading",
       feedback="A hidden check gives trade_log positions that flip straight from long to short, and a trade still open on "
       "the last day: a flip closes one trade and opens another on the same date, and an open trade has no exit date but "
       "is marked at the last discount.")
def flips(s):
    idx = pd.bdate_range("2031-03-03", periods=12)
    d = pd.Series([0.0, -0.02, -0.05, -0.03, 0.01, 0.04, 0.02, 0.0, -0.01, -0.04, -0.06, -0.05], index=idx)
    pos = pd.Series([0, 1, 1, 1, -1, -1, 0, 0, 1, 1, 1, 1], index=idx, dtype=float)
    same_log(s, d, pos, "a flip and an open trade")


@check("Hidden check", hidden=True, category="correctness", concept="qr.arbitrage_limits",
       feedback="A hidden check runs trade_log on another spread and another rule's positions, starting later than the "
       "discount: look up the discount on the positions' own dates, and take each trade's worst over every close from "
       "its entry to its exit, both included.")
def other(s):
    rng = np.random.default_rng(20261215)
    x = [0.0]
    for t in range(1, 400):
        x.append(0.96 * x[-1] + rng.normal(0, 0.012) + (-0.015 if 150 <= t < 170 else 0.0))
    d = pd.Series(x, index=pd.bdate_range("2030-01-01", periods=400))
    same_log(s, d, positions(d, 50, 1.5, 0.25, 3.0), "another spread, another rule")

import numpy as np
import pandas as pd

from qcheck import backtest, check, expect, short

PRICES = pd.read_csv("dual_listing.csv", parse_dates=["date"]).set_index("date")
FX = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
IDX = PRICES.index
DISC = pd.Series(np.log(2 * PRICES["HOPL"].to_numpy() * FX.loc[IDX, "GBP"].to_numpy() / (PRICES["HONV"].to_numpy() * FX.loc[IDX, "EUR"].to_numpy())), index=IDX)
FIELDS = {"trades": "number", "days_in_market": "number", "stops": "number", "annual_return": "number", "volatility": "number",
          "sharpe": "number", "max_drawdown": "number", "gross_annual_return": "number", "explanation": "text"}


def ref_positions(d, window=126, entry=2.0, exit=0.5, stop=4.0):
    """The rule as a table of states, written independently: returns positions and the number of stop-outs."""
    v = d.to_numpy()
    out, stops = [], 0
    state, wait = 0, False
    for i in range(window - 1, len(v)):
        part = v[i - window + 1:i + 1]
        z = (v[i] - part.mean()) / part.std(ddof=1)
        if wait and -entry < z < entry:
            wait = False
        if state == 0:
            if not wait and z <= -entry:
                state = 1
            elif not wait and z >= entry:
                state = -1
        elif (state == 1 and z <= -stop) or (state == -1 and z >= stop):
            state, wait, stops = 0, True, stops + 1
        elif (state == 1 and z >= -exit) or (state == -1 and z <= exit):
            state = 0
        out.append(state)
    return pd.Series(out, index=d.index[window - 1:], dtype=float), stops


POS, STOPS = ref_positions(DISC)
USD = pd.DataFrame({"HOPL": PRICES["HOPL"] * FX.loc[IDX, "GBP"].to_numpy(), "HONV": PRICES["HONV"] * FX.loc[IDX, "EUR"].to_numpy()})
R = USD.pct_change().iloc[1:]
R = R[R.index > POS.index[0]]
LEGS = pd.DataFrame({"HOPL": POS, "HONV": -POS})
NET = backtest(LEGS, R, 10.0)
GROSS = backtest(LEGS, R, 0.0)


def same_positions(s, d, label, *args):
    got = s.call("spread_positions", d, *args)
    ref, _ = ref_positions(d, *args)
    expect.true(isinstance(got, pd.Series) and list(pd.DatetimeIndex(got.index)) == list(ref.index),
                f"`spread_positions({label})` should return a Series with one position per date from the window-th "
                f"({len(ref)}, from {ref.index[0].date()}); it returned {short(got)}.")
    bad = np.asarray(got, float) != ref.to_numpy()
    expect.true(not bad.any(), f"`spread_positions({label})` differs from the rule on {int(bad.sum())} day(s), the first "
                f"{ref.index[int(np.argmax(bad))].date() if bad.any() else ''}.")


@check("spread_positions: the rule on Halvard Ostrand", concept="qr.spread_trading",
       feedback="Flat: enter +1 when z <= -entry, -1 when z >= entry. Long: out at z >= -exit (converged) or z <= -stop "
       "(stopped). Short: the mirror image. After a stop, no new position until |z| < entry.")
def positions(s):
    same_positions(s, DISC, "discount")


@check("The rule with tighter parameters, where the stop fires", concept="qr.spread_trading",
       feedback="Use the window, entry, exit and stop you are given; a stop-out is followed by a cooling-off period that "
       "ends on the first day |z| is below the entry level.")
def other_params(s):
    same_positions(s, DISC, "discount, 63, 1.5, 0.0, 3.0", 63, 1.5, 0.0, 3.0)


@check("No look-ahead in the positions", concept="qr.look_ahead_bias",
       feedback="The auditor cuts the discount at several dates: a position decided at a close may use the discount up to "
       "that close only.")
def auditor(s):
    s.expect_no_lookahead("spread_positions", DISC.copy(), 126, 2.0, 0.5, 4.0)


@check("FINDINGS: how the rule traded", concept="qr.spread_trading",
       feedback="Trades are days on which a position opens from flat; days in the market are days with a nonzero "
       "position; stops are positions closed by the stop.")
def findings_counts(s):
    f = s.findings(FIELDS)
    prev = POS.shift(1, fill_value=0.0)
    expect.close(f["trades"], int(((POS != 0) & (prev == 0)).sum()), tol=0, what='FINDINGS["trades"]')
    expect.close(f["days_in_market"], int((POS != 0).sum()), tol=0, what='FINDINGS["days_in_market"]')
    expect.close(f["stops"], STOPS, tol=0, what='FINDINGS["stops"]')


@check("FINDINGS: the two legs through the engine", concept="qr.cost_models",
       feedback="Targets every day: HOPL at the position, HONV at minus it; daily US dollar returns from the day after the "
       "first position; 10 bps for the net figures, none for the gross.")
def findings_engine(s):
    f = s.findings(FIELDS)
    for k in ("annual_return", "volatility", "sharpe", "max_drawdown"):
        expect.close(f[k], NET[k], kind="numerical", what=f'FINDINGS["{k}"]')
    expect.close(f["gross_annual_return"], GROSS["annual_return"], kind="numerical", what='FINDINGS["gross_annual_return"]')


@check("The discount is not changed", category="quality", concept="qr.spread_trading",
       feedback="Compute z-scores into a new Series.")
def no_mutation(s):
    s.expect_no_mutation("spread_positions", DISC.copy(), 126, 2.0, 0.5, 4.0)


@check("Hidden check", hidden=True, category="edge", concept="qr.spread_trading",
       feedback="A hidden check runs the rule on a simulated spread that breaks away and later returns, with short and long "
       "positions, stop-outs and cooling off: each branch of the rule, in the order the brief gives.")
def simulated(s):
    rng = np.random.default_rng(20261214)
    x = [0.0]
    for t in range(1, 500):
        jump = -0.02 if 200 <= t < 215 else (0.02 if 350 <= t < 362 else 0.0)
        x.append(0.95 * x[-1] + rng.normal(0, 0.01) + jump)
    d = pd.Series(x, index=pd.bdate_range("2030-01-01", periods=500))
    same_positions(s, d, "a simulated spread, 40, 1.8, 0.3, 3.2", 40, 1.8, 0.3, 3.2)

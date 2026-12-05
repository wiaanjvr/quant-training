import numpy as np
import pandas as pd

from qcheck import check, expect, short

FX = pd.read_csv("fx_rates.csv")
CURVES = pd.read_csv("yield_curves.csv")
FUT = pd.read_csv("usdzar_futures.csv")
KEYS = ["spot", "forward", "points", "premium", "rand_locked", "rand_at_spot"]


def reference(date, delivery, amount):
    spot = 1.0 / float(FX[(FX["date"] == date) & (FX["currency"] == "ZAR")]["usd_per_unit"].iloc[0])
    y = {c: float(CURVES[(CURVES["date"] == date) & (CURVES["currency"] == c) & (CURVES["tenor"] == "6M")]["yield"].iloc[0]) for c in ("ZAR", "USD")}
    days = (pd.Timestamp(delivery) - pd.Timestamp(date)).days
    fwd = spot * (1 + y["ZAR"] * days / 365) / (1 + y["USD"] * days / 360)
    return {"spot": spot, "forward": fwd, "points": (fwd - spot) * 1e4, "premium": fwd / spot - 1,
            "rand_locked": amount * fwd, "rand_at_spot": amount * spot}


def quote(s, date, delivery, amount):
    got = s.call("inheritance_forward", FX, CURVES, date, delivery, amount)
    expect.true(isinstance(got, dict) and all(k in got for k in KEYS),
                f"`inheritance_forward(fx_rates, curves, '{date}', '{delivery}', {amount})` should return a dict with {KEYS}; it returned {short(got)}.")
    return got


@check("The Mahlangus' six-month forward", concept="deriv.fx_forwards",
       feedback="Spot is rand per dollar, 1 / usd_per_unit for ZAR. The rand is the quote currency (6M yield, ACT/365) and the "
       "dollar the base (6M yield, ACT/360); the days run from the trade date to delivery.")
def mahlangu(s):
    got, ref = quote(s, "2026-10-30", "2027-04-30", 4_500_000), reference("2026-10-30", "2027-04-30", 4_500_000)
    for key in ("spot", "forward", "premium"):
        expect.close(got[key], ref[key], rel=1e-10, what=f"inheritance_forward(...)['{key}']")


@check("Points and rand amounts", concept="fin.fx_quotes",
       feedback="Forward points are (forward - spot) x 10,000. The rand locked is the dollar amount times the forward; at spot, "
       "times today's rate.")
def amounts(s):
    got, ref = quote(s, "2026-10-30", "2027-04-30", 4_500_000), reference("2026-10-30", "2027-04-30", 4_500_000)
    expect.close(got["points"], ref["points"], tol=1e-6, what="inheritance_forward(...)['points']")
    for key in ("rand_locked", "rand_at_spot"):
        expect.close(got[key], ref[key], kind="money", what=f"inheritance_forward(...)['{key}']")


@check("Another date and another term", category="edge", concept="deriv.fx_forwards",
       feedback="Read the spot and both 6M yields for the date you are given, and count the actual days to the delivery you "
       "are given; nothing should assume 30 October or 182 days.")
def other_date(s):
    got, ref = quote(s, "2026-04-30", "2026-10-30", 1_000_000), reference("2026-04-30", "2026-10-30", 1_000_000)
    expect.close(got["forward"], ref["forward"], rel=1e-10, what="inheritance_forward(fx_rates, curves, '2026-04-30', '2026-10-30', 1000000)['forward']")
    got, ref = quote(s, "2026-10-30", "2027-01-29", 250_000), reference("2026-10-30", "2027-01-29", 250_000)
    expect.close(got["forward"], ref["forward"], rel=1e-10, what="inheritance_forward(..., '2027-01-29', 250000)['forward']")


def flows(s, contracts, size=10_000):
    got = s.call("margin_flows", FUT, contracts, size)
    same_dates = isinstance(got, pd.DataFrame) and len(got) == len(FUT) and \
        list(pd.to_datetime(pd.Index(got.index))) == list(pd.to_datetime(FUT["date"]))
    expect.true(isinstance(got, pd.DataFrame) and list(got.columns) == ["settlement", "variation", "cumulative"] and same_dates,
                f"`margin_flows(futures, {contracts})` should be a DataFrame indexed by date with columns settlement, variation, "
                f"cumulative; it returned {short(got)}.")
    return got


@check("Daily variation margin on a short position", concept="deriv.futures_margining",
       feedback="Each day the position gains (today's settlement - yesterday's) x size x contracts, in rand; contracts is "
       "negative for a short. The first day has no previous settlement, so nothing moves. cumulative is the running total.")
def variation(s):
    got = flows(s, -100)
    want = np.concatenate([[0.0], np.diff(FUT["settlement"].to_numpy()) * 10_000 * -100])
    expect.seq_close(got["variation"].to_numpy(), list(want), tol=1e-6, what="margin_flows(futures, -100)['variation']")
    expect.seq_close(got["cumulative"].to_numpy(), list(np.cumsum(want)), tol=1e-6, what="margin_flows(futures, -100)['cumulative']")


@check("Long and short are mirror images; the table is not changed", category="edge", concept="fin.leverage_margin",
       feedback="A long position's margin flows are the short position's with the sign reversed, and the total is the change "
       "in the settlement price times size times contracts, whatever the path. Work on a copy of the table.")
def mirror(s):
    long_, short_ = flows(s, 3), flows(s, -3)
    expect.seq_close(long_["variation"].to_numpy(), list(-short_["variation"].to_numpy()), tol=1e-9, what="margin_flows(futures, 3)['variation']")
    expect.close(long_["cumulative"].iloc[-1], (FUT["settlement"].iloc[-1] - FUT["settlement"].iloc[0]) * 10_000 * 3, tol=1e-6,
                 what="margin_flows(futures, 3)['cumulative'] on the last day")
    s.expect_no_mutation("margin_flows", FUT.copy(), -100)


@check("The futures hedge locks in the first price plus the closing basis", concept="deriv.futures_margining",
       feedback="Selling USD 1,000,000 of futures and buying them back when the dollars arrive leaves spot at the close plus "
       "the futures gain: the first settlement price plus the basis (spot minus futures) at the close, per dollar.")
def hedge(s):
    got = s.call("hedge_result", FUT, 1_000_000)
    expect.true(isinstance(got, dict), f"`hedge_result(futures, 1000000)` should return a dict; it returned {short(got)}.")
    first, last = FUT.iloc[0], FUT.iloc[-1]
    gain = (last["settlement"] - first["settlement"]) * 10_000 * -100
    expect.close(got.get("futures_gain"), gain, kind="money", what="hedge_result(...)['futures_gain']")
    expect.close(got.get("effective_rate"), first["settlement"] + (last["spot"] - last["settlement"]), tol=1e-9, what="hedge_result(...)['effective_rate']")
    expect.close(got.get("basis_at_close"), last["spot"] - last["settlement"], tol=1e-12, what="hedge_result(...)['basis_at_close']")
    expect.close(got.get("rand_received"), 1_000_000 * last["spot"] + gain, kind="money", what="hedge_result(...)['rand_received']")


@check("Another amount and contract size; inputs unchanged", category="edge", concept="deriv.futures_margining",
       feedback="The number of contracts is the dollar amount over the contract size, sold short. The effective rate does "
       "not depend on how many dollars are hedged; the rand amounts do. Leave the tables as you found them.")
def scaled(s):
    got = s.call("hedge_result", FUT, 250_000, 5_000)
    first, last = FUT.iloc[0], FUT.iloc[-1]
    expect.close(got.get("contracts"), -50.0, tol=1e-12, what="hedge_result(futures, 250000, 5000)['contracts']")
    expect.close(got.get("effective_rate"), first["settlement"] + last["spot"] - last["settlement"], tol=1e-9,
                 what="hedge_result(futures, 250000, 5000)['effective_rate']")
    s.expect_no_mutation("inheritance_forward", FX.copy(), CURVES.copy(), "2026-10-30", "2027-04-30", 4_500_000)

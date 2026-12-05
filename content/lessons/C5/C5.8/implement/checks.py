import numpy as np
import pandas as pd

from qcheck import backtest, check, expect, short

_nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
BALANCED = pd.Series({"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10})
FLAGSHIP = pd.Series({"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10})
R_BAL = _nav[list(BALANCED.index)].pct_change().iloc[1:]
R_FLAG = _nav[list(FLAGSHIP.index)].pct_change().iloc[1:]
TOL = 1e-10


def reference_decisions(returns, targets, policy):
    """The policy's decisions as target weights indexed by decision date, for qcheck.backtest. Drift is tracked on
    holdings (a common scale does not change w / sum(w)), so the band test is independent of how costs are paid."""
    t = targets.reindex(returns.columns).fillna(0.0).to_numpy(float)
    r = returns.fillna(0.0).to_numpy(float)
    idx = returns.index
    out = {idx[0] - pd.Timedelta(days=1): t.copy()}
    if policy["kind"] == "calendar":
        freq = {"M": "M", "Q": "Q", "Y": "Y"}[policy["every"]]
        ends = set(pd.Series(idx, index=idx).groupby(idx.to_period(freq)).max())
    held = t.copy()
    for i in range(len(idx) - 1):
        held = held * (1 + r[i])
        new = None
        if policy["kind"] == "calendar":
            if idx[i] in ends:
                new = t.copy()
        else:
            share = held / held.sum()
            dev = np.abs(share - t).max()
            if dev > policy["band"]:
                new = t.copy() if policy["to"] == "target" else t + (share - t) * policy["band"] / dev
        if new is not None:
            out[idx[i]] = new
            held = new.copy()
    return pd.DataFrame.from_dict(out, orient="index", columns=returns.columns)


def reference_simulation(returns, targets, policy, cost_bps):
    bt = backtest(reference_decisions(returns, targets, policy), returns, cost_bps)
    return pd.DataFrame({"gross": bt["gross"], "net": bt["net"], "turnover": bt["turnover"]})


def reference_measures(sim, returns, targets):
    daily = returns.fillna(0.0).to_numpy(float) @ targets.reindex(returns.columns).fillna(0.0).to_numpy(float)
    rest = sim.iloc[1:]
    return {"cost": float((rest["gross"] - rest["net"]).mean() * 252),
            "tracking_error": float(np.std(sim["gross"].to_numpy() - daily, ddof=1) * np.sqrt(252)),
            "trades": int((rest["turnover"] > 0).sum()),
            "turnover": float(rest["turnover"].sum() / (len(sim) / 252))}


def compared(s, returns, targets, policy, cost_bps, label):
    got = s.call("simulate_policy", returns, targets, policy, cost_bps)
    expect.true(isinstance(got, pd.DataFrame) and {"gross", "net", "turnover"} <= set(got.columns) and len(got) == len(returns)
                and (got.index == returns.index).all(),
                f"`simulate_policy({label})` should return a DataFrame indexed like returns with gross, net and turnover; it "
                f"returned {short(got)}.")
    ref = reference_simulation(returns, targets, policy, cost_bps)
    for column in ("turnover", "gross", "net"):
        diff = np.abs(got[column].to_numpy(float) - ref[column].to_numpy())
        if diff.max() > TOL:
            day = int(np.argmax(diff > TOL))
            raise_at = returns.index[day].date()
            expect.true(False, f"`simulate_policy({label})['{column}']` first differs from the firm's reference on {raise_at} "
                        f"(row {day}): {got[column].iloc[day]:.10f} against {ref[column].iloc[day]:.10f}.")
    return got


@check("Monthly rebalancing of the balanced model", concept="opt.calendar_threshold",
       feedback="Buy the targets at the close before the first return (turnover 1 on the first row); trade back to the targets "
       "at the close of each month's last date, effective the next row; turnover against the drifted weights; costs on the "
       "row where the trade takes effect.")
def monthly(s):
    compared(s, R_BAL, BALANCED, {"kind": "calendar", "every": "M"}, 10, "balanced returns, targets, monthly, 10")


@check("Quarterly and annual, the flagship", concept="ds.pandas_resample",
       feedback="A period's last date is the last date of that quarter or year present in the index, not a calendar date "
       "the data may not have.")
def quarterly_annual(s):
    compared(s, R_FLAG, FLAGSHIP, {"kind": "calendar", "every": "Q"}, 10, "flagship, quarterly, 10")
    compared(s, R_FLAG, FLAGSHIP, {"kind": "calendar", "every": "Y"}, 10, "flagship, annual, 10")


@check("A 2% band, back to the targets", concept="opt.calendar_threshold",
       feedback="At every close compare each weight, as a share of the holdings' value, with its target; trade back to the "
       "targets the first close any is more than the band away.")
def band_target(s):
    compared(s, R_BAL, BALANCED, {"kind": "band", "band": 0.02, "to": "target"}, 10, "balanced, 2% band to target, 10")


@check("Bands traded to their edge", concept="opt.no_trade_region",
       feedback="Trading to the edge scales the deviation from the targets back until the largest equals the band: "
       "t + (w - t) x band / max |w - t|, with w the weights as shares of the holdings.")
def band_edge(s):
    compared(s, R_BAL, BALANCED, {"kind": "band", "band": 0.02, "to": "edge"}, 10, "balanced, 2% band to edge, 10")
    compared(s, R_FLAG, FLAGSHIP, {"kind": "band", "band": 0.05, "to": "edge"}, 25, "flagship, 5% band to edge, 25")


@check("Costs are paid from cash", category="numerical", concept="port.weight_drift",
       feedback="After a costly row the weights become w (1 + r) / (1 + net): the holdings grow with their own returns and the "
       "cost is carried in cash until the next trade. Deducting it from the holdings instead changes every later row a little.")
def cash_convention(s):
    compared(s, R_BAL, BALANCED, {"kind": "band", "band": 0.05, "to": "target"}, 100, "balanced, 5% band to target, 100")


@check("No day's figures use later returns", concept="opt.rebalancing_simulation",
       feedback="A decision at a close may use only returns up to that close; nothing in a row may depend on later rows.")
def lookahead(s):
    s.expect_no_lookahead("simulate_policy", R_BAL, BALANCED, {"kind": "band", "band": 0.02, "to": "edge"}, 10, probes=5)


@check("policy_measures: cost, tracking error, trades and turnover", concept="opt.rebalancing_simulation",
       feedback="Cost is the mean of gross - net from the second row x 252; tracking error the ddof=1 standard deviation of "
       "gross minus the daily-rebalanced targets' return, x sqrt(252); trades and turnover count from the second row.")
def measures(s):
    sim = reference_simulation(R_BAL, BALANCED, {"kind": "calendar", "every": "M"}, 10)
    got = s.call("policy_measures", sim, R_BAL, BALANCED)
    ref = reference_measures(sim, R_BAL, BALANCED)
    expect.true(isinstance(got, dict) and set(ref) <= set(got), f"`policy_measures(...)` should return a dict with {sorted(ref)}; it returned {short(got)}.")
    for key in ("cost", "tracking_error", "turnover"):
        expect.close(float(got[key]), ref[key], rel=1e-9, what=f"policy_measures(monthly balanced)['{key}']")
    expect.equal(int(got["trades"]), ref["trades"], what="policy_measures(monthly balanced)['trades']")


@check("Inputs are left unchanged", category="quality", concept="port.weight_drift",
       feedback="Work on copies of the returns, targets and policy.")
def no_mutation(s):
    s.expect_no_mutation("simulate_policy", R_BAL.copy(), BALANCED.copy(), {"kind": "band", "band": 0.05, "to": "edge"}, 10)


def environment():
    env = pd.read_parquet("bear_prices.parquet")
    env["date"] = pd.to_datetime(env["date"])
    closes = env.pivot(index="date", columns="ticker", values="close")
    names = ["ABE", "CGP", "FEL", "JNF", "KSC", "NGB", "PNF", "WRH"]
    return closes[names].pct_change().iloc[1:], pd.Series(1 / 8, index=names)


@check("Hidden check", hidden=True, category="numerical", concept="opt.no_trade_region",
       feedback="A hidden market the code never saw, eight shares in a long bear market, a band traded to its edge and dear "
       "trading. Drift, the band test on shares of the holdings, the edge and the cost rules must all hold every day.")
def hidden_environment(s):
    returns, targets = environment()
    compared(s, returns, targets, {"kind": "band", "band": 0.03, "to": "edge"}, 25, "hidden market")


@check("Hidden check", hidden=True, category="edge", concept="opt.calendar_threshold",
       feedback="A hidden case where the returns hold an asset the targets leave out and the targets come in another order: "
       "an asset without a target has target zero, and assets are matched by name.")
def hidden_alignment(s):
    returns, targets = environment()
    targets = targets.iloc[::-1].iloc[:6] / targets.iloc[:6].sum()
    compared(s, returns, targets, {"kind": "calendar", "every": "Q"}, 15, "hidden case")

import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

NAV = pd.read_csv("managers.csv", parse_dates=["date"]).set_index("date")
_idx = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
_c = pd.read_csv("yield_curves.csv", parse_dates=["date"])
YIELDS = _c[(_c["currency"] == "USD") & (_c["tenor"] == "3M")].set_index("date")["yield"]
RET = NAV.pct_change().iloc[1:]
MKT = _idx.pct_change().iloc[1:]
_Y = dict(zip(YIELDS.index, YIELDS))
EX = {m: pd.Series([r - _Y[d] / 252 for d, r in RET[m].items()], index=RET.index) for m in RET.columns}
MEX = pd.Series([r - _Y[d] / 252 for d, r in MKT.items()], index=MKT.index)


def sd(x):
    x = np.asarray(x, dtype=float)
    return math.sqrt(sum((v - x.mean()) ** 2 for v in x) / (len(x) - 1))


@check("Excess returns use the same date's yield", concept="port.sharpe",
       feedback="Subtract the 3M yield of the same date divided by 252, matching the two Series by date (the yields may "
       "cover more dates and arrive in another order).")
def excess(s):
    shuffled = YIELDS.sample(frac=1.0, random_state=4)
    got = s.call("excess_returns", RET["linden"], shuffled)
    expect.true(isinstance(got, pd.Series) and list(got.index) == list(RET.index),
                f"`excess_returns(returns, yields)` should be a Series on the returns' dates; it returned {short(got)}.")
    expect.seq_close(got.to_numpy(), list(EX["linden"]), tol=1e-15, what="excess_returns(returns, yields)")


@check("Sharpe ratios of both managers", concept="port.sharpe",
       feedback="Mean daily excess return over its sample standard deviation (n - 1), times sqrt(252).")
def sharpe(s):
    for m in RET.columns:
        e = EX[m]
        expect.close(s.call("sharpe_ratio", e), e.mean() / sd(e) * math.sqrt(252), rel=1e-9, what=f"sharpe_ratio({m}_excess)")


@check("Downside deviation over every day", concept="port.sortino",
       feedback="Square only the shortfalls below zero, count the other days as zero, average over all n days and take the "
       "square root. Four days of 0.02, -0.01, 0.03, -0.02 give a downside deviation of about 0.0112.")
def sortino(s):
    e = [0.02, -0.01, 0.03, -0.02]
    expect.close(s.call("sortino_ratio", e), 0.005 / math.sqrt(0.0005 / 4) * math.sqrt(252), rel=1e-9,
                 what="sortino_ratio([0.02, -0.01, 0.03, -0.02])")
    w = EX["wexcombe"]
    dd = math.sqrt(sum(min(v, 0.0) ** 2 for v in w) / len(w))
    expect.close(s.call("sortino_ratio", w), w.mean() / dd * math.sqrt(252), rel=1e-9, what="sortino_ratio(wexcombe_excess)")


@check("Treynor ratio with the regression beta", concept="port.treynor",
       feedback="Beta is the slope of the OLS regression of the fund's excess returns on the market's, with an intercept: "
       "Cov(e, m) / Var(m). Treynor is mean(e) x 252 over beta.")
def treynor(s):
    for m in RET.columns:
        beta = np.polyfit(MEX.to_numpy(), EX[m].to_numpy(), 1)[0]
        expect.close(s.call("treynor_ratio", EX[m], MEX), EX[m].mean() * 252 / beta, rel=1e-9, what=f"treynor_ratio({m}_excess, market_excess)")


@check("Information ratio and tracking error", concept="port.information_ratio",
       feedback="Active return is the daily difference from the benchmark. The tracking error is its sample standard "
       "deviation times sqrt(252); the information ratio is its mean over that standard deviation, times sqrt(252). Not "
       "the tracking difference, which compounds the whole period.")
def info(s):
    got = s.call("information_ratio", RET["wexcombe"], MKT)
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`information_ratio(returns, benchmark)` should return a tuple "
                f"(information_ratio, tracking_error); it returned {short(got)}.")
    a = RET["wexcombe"] - MKT
    expect.close(got[0], a.mean() / sd(a) * math.sqrt(252), rel=1e-9, what="information_ratio(wexcombe, index)[0]")
    expect.close(got[1], sd(a) * math.sqrt(252), rel=1e-9, what="information_ratio(wexcombe, index)[1]")


@check("The standard error of a Sharpe ratio", concept="port.sharpe",
       feedback="sqrt(252) x sqrt((1 + S_d^2 / 2) / n), with S_d the daily Sharpe ratio: about one over the square root "
       "of the years of data.")
def standard_error(s):
    for m in RET.columns:
        e = EX[m]
        daily = e.mean() / sd(e)
        expect.close(s.call("sharpe_standard_error", e), math.sqrt(252 * (1 + daily**2 / 2) / len(e)), rel=1e-9,
                     what=f"sharpe_standard_error({m}_excess)")


@check("Lists and arrays work as well as Series", category="edge", concept="stat.annualisation",
       feedback="Convert inputs with np.asarray(x, dtype=float), and compute the same thing whatever the container.")
def containers(s):
    e = EX["linden"]
    ref = e.mean() / sd(e) * math.sqrt(252)
    expect.close(s.call("sharpe_ratio", list(e)), ref, rel=1e-9, what="sharpe_ratio(list)")
    expect.close(s.call("sharpe_ratio", e.to_numpy()), ref, rel=1e-9, what="sharpe_ratio(array)")


@check("Nothing passed in is changed", category="quality", concept="port.sharpe",
       feedback="Compute on copies or new arrays; never clip or sort the caller's returns in place.")
def no_mutation(s):
    s.expect_no_mutation("sortino_ratio", EX["wexcombe"].copy())
    s.expect_no_mutation("excess_returns", RET["linden"].copy(), YIELDS.copy())
    s.expect_no_mutation("information_ratio", RET["linden"].copy(), MKT.copy())

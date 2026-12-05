import numpy as np
import pandas as pd

from qcheck import check, expect


def _sharpe(x):
    return float(x.mean() / x.std(ddof=1) * np.sqrt(252))


def _run(s, lag):
    w, r = s.var("weights"), s.var("returns")
    return (w.shift(lag).fillna(0.0) * r).sum(axis=1)


@check("sharpe_peek computed")
def e1(s):
    expect.close(s.var("sharpe_peek"), _sharpe(_run(s, 0)), rel=1e-6, what="sharpe_peek")


@check("sharpe_lag2 computed")
def e2(s):
    expect.close(s.var("sharpe_lag2"), _sharpe(_run(s, 2)), rel=1e-6, what="sharpe_lag2")


@check("turnover_daily and cost_drag computed")
def e3(s):
    w = s.var("weights")
    turnover = float(w.diff().abs().sum(axis=1).iloc[1:].mean())
    expect.close(s.var("turnover_daily"), turnover, rel=1e-3, what="turnover_daily")
    expect.close(s.var("cost_drag"), turnover * 10 / 1e4 * 252, rel=1e-3, what="cost_drag")


@check("sharpe_2025 computed")
def e4(s):
    honest = _run(s, 1)
    expect.close(s.var("sharpe_2025"), _sharpe(honest[honest.index >= "2025-01-01"]), rel=1e-6, what="sharpe_2025")

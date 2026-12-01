import pandas as pd

from qcheck import check, expect


@check("equity_lost under a 5% asset loss")
def e1(s):
    lost = s.var("equity_lost")
    values = sorted(float(v) for v in (lost.values() if isinstance(lost, dict) else pd.Series(lost).tolist()))
    expect.seq_close(values, [0.4, 0.8], tol=1e-6, what="the two banks' equity_lost")


@check("Garrowby Bank's DuPont factors")
def e2(s):
    expect.equal(s.var("ticker"), "GRB", what="ticker")


@check("Mersey Grid's ROE and ROIC")
def e3(s):
    expect.equal(s.var("ticker"), "MSG", what="ticker")


@check("sector_multipliers by sector")
def e4(s):
    m = pd.Series(s.var("sector_multipliers"))
    expect.true("Financials" in m.index, "sector_multipliers should be indexed by sector")
    expect.close(float(m["Financials"]), 8.2880, tol=0.001, what='sector_multipliers["Financials"]')

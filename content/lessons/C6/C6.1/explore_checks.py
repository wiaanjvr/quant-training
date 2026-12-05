import pandas as pd

from qcheck import check, expect


@check("A slower EWMA")
def e1(s):
    expect.true(abs(float(s.var("lam")) - 0.97) < 1e-12, "Set lam = 0.97 and run again.")


@check("A 21-day window")
def e2(s):
    expect.true(int(s.var("window")) == 21, "Set window = 21 and run again.")


@check("A centred window")
def e3(s):
    centred = s.var("centred")
    expect.true(isinstance(centred, pd.Series), "centred should be a Series of annualised volatilities by date.")
    expect.close(float(centred.loc["2025-10-10"]), 0.265071, tol=2e-3, what='centred.loc["2025-10-10"]')


@check("Autocorrelations of absolute returns")
def e4(s):
    expect.seq_close([float(x) for x in s.var("abs_autocorr")], [0.3119, 0.3098, 0.2526, 0.1787, 0.2507], tol=2e-3,
                     what="abs_autocorr")

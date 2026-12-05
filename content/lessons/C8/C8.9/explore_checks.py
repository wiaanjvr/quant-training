import numpy as np
import pandas as pd

from qcheck import check, expect

P = pd.read_csv("dual_listing.csv", parse_dates=["date"]).set_index("date")
FX = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit").reindex(P.index)
D = np.log(2 * P["HOPL"] * FX["GBP"]) - np.log(P["HONV"] * FX["EUR"])


def df_t(x):
    x = np.asarray(x, float)
    X = np.column_stack([np.ones(len(x) - 1), x[:-1]])
    dx = np.diff(x)
    c = np.linalg.lstsq(X, dx, rcond=None)[0]
    e = dx - X @ c
    return c[1] / np.sqrt(e @ e / (len(dx) - 2) * np.linalg.inv(X.T @ X)[1, 1])


@check("df_london computed")
def e1(s):
    expect.close(s.var("df_london"), df_t(np.log(P["HOPL"] * FX["GBP"])), rel=1e-6, what="df_london")


@check("df_local computed")
def e2(s):
    expect.close(s.var("df_local"), df_t(np.log(2 * P["HOPL"]) - np.log(P["HONV"])), rel=1e-6, what="df_local")


@check("df_before computed")
def e3(s):
    expect.close(s.var("df_before"), df_t(D[D.index < "2025-10-13"]), rel=1e-6, what="df_before")


@check("widest computed")
def e4(s):
    expect.close(s.var("widest"), float(D.min()), rel=1e-9, what="widest")

import numpy as np
import pandas as pd

from qcheck import check, expect


def frame():
    p = pd.read_csv("fund_prices.csv")
    return p.pivot(index="date", columns="fund_id", values="nav").sort_index().pct_change().iloc[1:]


@check("w raised to 0.1 or more with gold")
def e1(s):
    expect.true(s.var("candidate") == "KGLD" and float(s.var("w")) >= 0.1, "Keep `candidate = \"KGLD\"` and set `w = 0.1`.")


@check("candidate set to HAEF")
def e2(s):
    expect.true(s.var("candidate") == "HAEF" and float(s.var("w")) > 0, "Set `candidate = \"HAEF\"` and `w = 0.1`.")


@check("a correlation heatmap")
def e3(s):
    import matplotlib.pyplot as plt
    from matplotlib.collections import QuadMesh

    found = any(isinstance(c, QuadMesh) for n in plt.get_fignums() for ax in plt.figure(n).axes for c in ax.collections)
    expect.true(found, "Draw the heatmap with `sns.heatmap(returns.corr(), ...)`.")


@check("bad_day_gold")
def e4(s):
    r = frame()
    b = 0.6 * r["MWEI"] + 0.4 * r["SGBE"]
    want = float(r["KGLD"][b <= b.quantile(0.05)].mean())
    expect.close(s.var("bad_day_gold"), want, tol=1e-9, what="bad_day_gold")

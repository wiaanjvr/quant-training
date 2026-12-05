import pandas as pd

from qcheck import check, expect

ROWS = [("BRE", 5200, 0.061, 0.018), ("BWS", 2010, 0.000, -0.042), ("CFA", 1350, 0.034, 0.006), ("FLM", 980, 0.048, 0.011),
        ("GRB", 8400, 0.072, 0.025), ("GWC", 1720, 0.029, -0.008), ("HBR", 640, 0.055, 0.002), ("LWO", 410, 0.051, -0.015),
        ("MDO", 6100, 0.044, 0.014), ("QWL", 530, 0.066, 0.031), ("STC", 2900, 0.021, -0.004), ("TRS", 3300, 0.012, -0.020)]
CAPS = {t: c for t, c, _, _ in ROWS}
SIGNAL = {t: y for t, _, y, _ in ROWS}
RETURNS = {t: r for t, _, _, r in ROWS}


def reference(caps, signal, returns):
    d = pd.DataFrame({"cap": caps, "sig": signal, "r": returns})
    lo, hi = d["sig"].quantile(0.3), d["sig"].quantile(0.7)
    legs = [d[d["sig"] >= hi], d[d["sig"] <= lo]]
    return [(x["cap"] * x["r"]).sum() / x["cap"].sum() for x in legs]


@check("The month's spread", concept="port.long_short_factors",
       feedback="Breakpoints at the 30th and 70th percentiles of the yields, ends included in each leg; each leg weighted "
       "by market cap; long the high yields minus short the low ones.")
def month(s):
    long, short = reference(CAPS, SIGNAL, RETURNS)
    expect.close(s.call("spread", CAPS, SIGNAL, RETURNS), long - short, kind="closed_form", what="spread(caps, signal, returns)")


@check("Weighted by market cap, not equally", concept="port.long_short_factors",
       feedback="A share's weight in its leg is its market cap over the leg's total market cap.")
def weights(s):
    caps = {t: (1.0 if t in ("GRB", "BRE") else c) for t, c in CAPS.items()}
    long, short = reference(caps, SIGNAL, RETURNS)
    expect.close(s.call("spread", caps, SIGNAL, RETURNS), long - short, kind="closed_form",
                 what="spread(caps, signal, returns) with two caps changed")


@check("A share exactly on a breakpoint belongs to the leg", category="edge", concept="port.long_short_factors",
       feedback="Use 'at or above' the high breakpoint and 'at or below' the low one. With eleven shares the breakpoints "
       "land exactly on two of the yields.")
def ties(s):
    signal = {t: v for t, v in zip(list(SIGNAL)[:11], [0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.09, 0.10, 0.11])}
    caps = {t: CAPS[t] for t in signal}
    returns = {t: RETURNS[t] for t in signal}
    long, short = reference(caps, signal, returns)
    expect.close(s.call("spread", caps, signal, returns), long - short, kind="closed_form", what="spread(...) with eleven shares")

import statistics

from qcheck import check, expect

CALLED = [2_500_000, 2_000_000, 2_000_000, 1_500_000, 1_000_000, 500_000, 0, 0]
DIST = [0, 0, 300_000, 1_100_000, 1_800_000, 2_600_000, 1_500_000, 3_200_000]
NAV = 5_230_728
TRUE = [-0.12, 0.05, 0.09, -0.04, 0.11, 0.02, 0.07, -0.03]


def flows():
    net = [d - c for c, d in zip(CALLED, DIST)]
    return net[:-1] + [net[-1] + NAV]


@check("the IRR by bisection")
def e1(s):
    from scipy.optimize import brentq
    f = flows()
    target = brentq(lambda r: sum(x / (1 + r) ** t for t, x in enumerate(f)), -0.5, 1.0, xtol=1e-14)
    expect.close(s.var("irr"), target, tol=1e-7, what="irr")


@check("the multiples")
def e2(s):
    expect.close(s.var("paid_in"), sum(CALLED), tol=0.5, what="paid_in")
    expect.close(s.var("distributed"), sum(DIST), tol=0.5, what="distributed")
    expect.close(s.var("dpi"), sum(DIST) / sum(CALLED), tol=1e-9, what="dpi")
    expect.close(s.var("tvpi"), (sum(DIST) + NAV) / sum(CALLED), tol=1e-9, what="tvpi")


@check("the cash J-curve")
def e3(s):
    net = [d - c for c, d in zip(CALLED, DIST)]
    running, total = [], 0
    for x in net:
        total += x
        running.append(total)
    expect.seq_close(list(s.var("cumulative")), running, tol=0.5, what="cumulative")
    expect.close(s.var("trough"), min(running), tol=0.5, what="trough")


@check("smoothing hides volatility")
def e4(s):
    prev, rep = 0.03, []
    for r in TRUE:
        prev = 0.2 * r + 0.8 * prev
        rep.append(prev)
    expect.seq_close(list(s.var("reported")), rep, tol=1e-12, what="reported")
    expect.close(s.var("vol_true"), statistics.stdev(TRUE) * 2, tol=1e-12, what="vol_true")
    expect.close(s.var("vol_reported"), statistics.stdev(rep) * 2, tol=1e-12, what="vol_reported")

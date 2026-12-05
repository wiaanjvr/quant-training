import numpy as np

from qcheck import check, expect, short

W = np.array([0.565, 0.350, 0.085])
T = np.array([0.50, 0.40, 0.10])


@check("The Okonjos, back to target and to the edge", concept="opt.no_trade_region",
       feedback="Back to the target trades the whole deviation; to the edge scales the deviation by band / its largest "
       "entry, so the largest gap becomes exactly the band.")
def okonjo(s):
    new, turnover = s.call("band_trade", W, T, 0.04, "target")
    expect.seq_close(list(new), list(T), tol=1e-12, what="band_trade(w, t, 0.04, 'target')[0]")
    expect.close(turnover, 0.13, tol=1e-12, what="band_trade(w, t, 0.04, 'target')[1]")
    new, turnover = s.call("band_trade", W, T, 0.04, "edge")
    edge = T + (W - T) * 0.04 / 0.065
    expect.seq_close(list(new), list(edge), tol=1e-12, what="band_trade(w, t, 0.04, 'edge')[0]")
    expect.close(turnover, float(np.abs(edge - W).sum()), tol=1e-12, what="band_trade(w, t, 0.04, 'edge')[1]")


@check("Inside the band, nothing trades", category="edge", concept="opt.calendar_threshold",
       feedback="A band policy trades only when some weight is more than the band from its target.")
def inside(s):
    new, turnover = s.call("band_trade", W, T, 0.07, "edge")
    expect.seq_close(list(new), list(W), tol=0, what="band_trade(w, t, 0.07, 'edge')[0]")
    expect.close(turnover, 0.0, tol=0, what="band_trade(w, t, 0.07, 'edge')[1]")


@check("The edge keeps the budget", concept="opt.no_trade_region",
       feedback="The deviations sum to zero, so scaling them keeps the weights summing to one; the largest gap is the band.")
def budget(s):
    w = np.array([0.30, 0.25, 0.25, 0.20])
    t = np.array([0.25, 0.25, 0.25, 0.25])
    new, _ = s.call("band_trade", w, t, 0.02, "edge")
    expect.close(float(np.sum(new)), 1.0, tol=1e-12, what="band_trade(four funds)[0].sum()")
    expect.close(float(np.abs(np.asarray(new) - t).max()), 0.02, tol=1e-12, what="largest gap after the edge trade")

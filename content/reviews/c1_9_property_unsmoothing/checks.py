import numpy as np

from qcheck import check, expect

REPORTED = [0.011, 0.012, 0.008, 0.004, 0.006, 0.010, 0.014, 0.013]


def ref(rep, alpha, prev):
    rep = np.array(rep)
    lag = np.concatenate([[prev], rep[:-1]])
    true = rep / alpha - lag * (1 - alpha) / alpha
    return true.tolist(), float(np.std(rep, ddof=1) * 2), float(np.std(true, ddof=1) * 2)


@check("The property fund unsmoothed", concept="fin.illiquidity",
       feedback="Take (1 - alpha) times the previous report out of each report, then divide by alpha. The first quarter's previous report is `previous`.")
def series(s):
    result = s.call("unsmooth", list(REPORTED), 0.3, 0.010)
    expect.true(isinstance(result, tuple) and len(result) == 3, f"`unsmooth(...)` should return (true, vol_reported, vol_true); it returned {result!r}.")
    want = ref(REPORTED, 0.3, 0.010)
    expect.seq_close(list(result[0]), want[0], tol=1e-12, what="the unsmoothed returns")


@check("Both volatilities, annualised from quarters", concept="fin.illiquidity",
       feedback="Sample standard deviation (statistics.stdev) times 2: four quarters a year.")
def vols(s):
    _, vol_rep, vol_true = s.call("unsmooth", list(REPORTED), 0.3, 0.010)
    want = ref(REPORTED, 0.3, 0.010)
    expect.close(vol_rep, want[1], kind="closed_form", what="vol_reported")
    expect.close(vol_true, want[2], kind="closed_form", what="vol_true")


@check("Alpha of 1 means no smoothing", category="edge", concept="fin.illiquidity")
def no_smoothing(s):
    true, _, _ = s.call("unsmooth", list(REPORTED), 1.0, 0.25)
    expect.seq_close(list(true), REPORTED, tol=1e-12, what="the unsmoothed returns with alpha 1")

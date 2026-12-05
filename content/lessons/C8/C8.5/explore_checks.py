import numpy as np

from qcheck import check, expect


def _fit(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    xc, yc = x - x.mean(), y - y.mean()
    slope = (xc @ yc) / (xc @ xc)
    resid = yc - slope * xc
    se = np.sqrt(resid @ resid / (len(y) - 2) / (xc @ xc))
    return slope, slope / se, 1 - (resid @ resid) / (yc @ yc)


def _acf(x, k):
    d = np.asarray(x, float) - np.mean(x)
    return float((d[k:] * d[:-k]).sum() / (d * d).sum())


@check("r2_changes computed")
def e1(s):
    a, b = np.asarray(s.var("a"), float), np.asarray(s.var("b"), float)
    expect.close(s.var("r2_changes"), _fit(np.diff(b), np.diff(a))[2], tol=1e-8, what="r2_changes")


@check("false_alarms computed")
def e2(s):
    value = float(s.var("false_alarms"))
    expect.true(0.75 <= value <= 0.95, f"`false_alarms` is {value:.3f}; with 500 pairs of 250-step walks it should be "
                "about 0.85. Count a pair when the absolute t-statistic of the slope is above 1.96.")


@check("df_walk and df_ar1 computed")
def e3(s):
    a, ar1 = np.asarray(s.var("a"), float), np.asarray(s.var("ar1"), float)
    expect.close(s.var("df_walk"), _fit(a[:-1], np.diff(a))[1], tol=1e-6, what="df_walk")
    expect.close(s.var("df_ar1"), _fit(ar1[:-1], np.diff(ar1))[1], tol=1e-6, what="df_ar1")


@check("acf_level and acf_change computed")
def e4(s):
    a = np.asarray(s.var("a"), float)
    expect.close(s.var("acf_level"), _acf(a, 1), tol=1e-9, what="acf_level")
    expect.close(s.var("acf_change"), _acf(np.diff(a), 1), tol=1e-9, what="acf_change")

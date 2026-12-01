import numpy as np
import pandas as pd

from qcheck import check, expect, short

_c = pd.read_csv("yield_curves.csv", parse_dates=["date"])
CHANGES = _c[_c["currency"] == "GBP"].pivot(index="date", columns="tenor", values="yield")[["3M", "2Y", "5Y", "10Y", "30Y"]].diff().dropna()


def reference(frame):
    """One auxiliary regression per column, with an intercept."""
    F = frame.to_numpy(float)
    out = []
    for j in range(F.shape[1]):
        X = np.column_stack([np.ones(len(F)), np.delete(F, j, axis=1)])
        coef = np.linalg.lstsq(X, F[:, j], rcond=None)[0]
        e = F[:, j] - X @ coef
        out.append(1 / (e @ e / ((F[:, j] - F[:, j].mean()) ** 2).sum()))
    return pd.Series(out, index=frame.columns)


def report(s, frame, label, *threshold):
    got = s.call("inflation_factors", frame, *threshold)
    expect.true(isinstance(got, tuple) and len(got) == 2 and isinstance(got[0], pd.Series),
                f"`inflation_factors({label})` should return (a Series of VIFs, a list of names), but it returned {short(got)}.")
    return got


@check("The GBP curve's VIFs", concept="stat.multicollinearity",
       feedback="Each tenor's VIF is 1 / (1 - R-squared) of that tenor's daily change regressed on the other four, with an intercept.")
def curve(s):
    vifs, _ = report(s, CHANGES, "changes")
    expect.equal(list(vifs.index), list(CHANGES.columns), what="list(inflation_factors(changes)[0].index)")
    for name, want in reference(CHANGES).items():
        expect.close(vifs[name], want, rel=1e-6, what=f'inflation_factors(changes)[0]["{name}"]')


@check("The flagged tenors", concept="stat.assumption_checks",
       feedback="List, in the columns' order, the names whose VIF is above the threshold, 10 unless another is given.")
def flagged(s):
    _, names = report(s, CHANGES, "changes")
    expect.equal(list(names), ["2Y", "5Y", "10Y", "30Y"], what="inflation_factors(changes)[1]")


@check("Another threshold and other regressors", category="edge", concept="stat.multicollinearity",
       feedback="Use the threshold you are given, and work for any columns: here three, one built from the other two.")
def other(s):
    rng = np.random.default_rng(20261292)
    a, b = rng.normal(size=200), rng.normal(size=200)
    frame = pd.DataFrame({"a": a, "b": b, "mix": 0.6 * a + 0.4 * b + rng.normal(0, 0.2, 200)})
    vifs, names = report(s, frame, "three columns, 5", 5)
    want = reference(frame)
    for name in frame.columns:
        expect.close(vifs[name], want[name], rel=1e-6, what=f'inflation_factors(three columns, 5)[0]["{name}"]')
    expect.equal(list(names), [n for n in frame.columns if want[n] > 5], what="inflation_factors(three columns, 5)[1]")

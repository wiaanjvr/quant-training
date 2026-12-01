import numpy as np

from qcheck import check, expect


@check("The portfolio's volatility, measured directly")
def e1(s):
    X, w, direct = s.var("X"), s.var("w"), s.var("direct")
    expect.true(abs(float(direct) - float((X @ w).std(ddof=1) * np.sqrt(252))) < 1e-12, "`direct` should be `(X @ w).std(ddof=1) * np.sqrt(252)`.")


@check("The bond allocation moved into equities")
def e2(s):
    w = s.var("w")
    expect.true(np.allclose(w, [0.75, 0.15, 0.0, 0.10]), "Set `w = np.array([0.75, 0.15, 0.0, 0.10])`.")


@check("np.cov given the matrix the wrong way round")
def e3(s):
    wrong, X = s.var("wrong"), s.var("X")
    expect.true(getattr(wrong, "shape", None) == (X.shape[0], X.shape[0]), "`wrong` should be `np.cov(X)`.")


@check("The correlation matrix as a heatmap")
def e4(s):
    import matplotlib.pyplot as plt

    found = False
    for number in plt.get_fignums():
        for ax in plt.figure(number).axes:
            for mesh in ax.collections:
                clim = getattr(mesh, "get_clim", lambda: (None, None))()
                if clim[0] is not None and clim[1] is not None and abs(clim[0] + 1) < 1e-9 and abs(clim[1] - 1) < 1e-9:
                    found = True
    expect.true(found, "Draw `sns.heatmap(corr, vmin=-1, vmax=1, center=0, ...)`.")

import numpy as np

from qcheck import check, expect


@check("Explained variance ratios, and how many reach 80%")
def e1(s):
    variances = s.var("variances")
    ratio = np.asarray(s.var("ratio"), dtype=float)
    expect.true(ratio.shape == variances.shape and np.allclose(ratio, variances / variances.sum()),
                "`ratio` should be `variances / variances.sum()`.")
    expect.true(int(s.var("needed")) == int(np.searchsorted(np.cumsum(ratio), 0.8) + 1), "`needed` should count the components to 80%.")


@check("A scree plot")
def e2(s):
    import matplotlib.pyplot as plt

    bars = sum(len(ax.patches) for n in plt.get_fignums() for ax in plt.figure(n).axes)
    expect.true(bars >= 5, "Draw the ratios as bars: `ax.bar(range(1, 16), ratio[:15])`.")


@check("The first component against the equally weighted sleeve")
def e3(s):
    scores, X = s.var("scores"), s.var("X")
    expect.true(abs(float(s.var("market_corr")) - float(np.corrcoef(scores[:, 0], X.mean(axis=1))[0, 1])) < 1e-12,
                "`market_corr` should be `np.corrcoef(scores[:, 0], X.mean(axis=1))[0, 1]`.")


@check("The first component's share in the high-volatility spells")
def e4(s):
    X, regime = s.var("X"), s.var("regime")
    hv = X[regime == "high_volatility"]
    values = np.linalg.eigvalsh(np.cov(hv, rowvar=False))
    expect.true(abs(float(s.var("share_hv")) - float(values[-1] / values.sum())) < 1e-9,
                "`share_hv` should be the first component's share of the variance on the high-volatility days.")

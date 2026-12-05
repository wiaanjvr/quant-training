import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

FACTORS = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")
SIX = ["MKT_RF", "SMB", "HML", "MOM", "QUAL", "LOWVOL"]
ASSET = ["EQUITY", "BOND", "GOLD"]
_fund = pd.read_csv("wrenfield_returns.csv", parse_dates=["date"]).set_index("date")["return"]
_strategies = pd.read_csv("strategies_returns.csv", parse_dates=["date"]).pivot(index="date", columns="strategy", values="return")
BOOKS = pd.concat([_fund.rename("Wrenfield Smaller Companies Fund"), _strategies], axis=1).sub(FACTORS["RF"], axis=0)
ASSETS = pd.read_csv("asset_factors_daily.csv", parse_dates=["date"]).set_index("date")
MODELS = pd.read_csv("model_portfolios_daily.csv", parse_dates=["date"]).set_index("date").sub(ASSETS["RF"], axis=0)
NAMES = tuple(BOOKS.columns) + tuple(MODELS.columns)
FIELDS = {"wrenfield_alpha": "number", "wrenfield_alpha_t": "number", "quality_qual_loading": "number",
          "quality_qual_range": "number", "flagship_equity_loading": "number", "flagship_bond_loading": "number",
          "flagship_alpha": "number", "holm_survivors": "number", "least_explained": NAMES, "limitations": "text"}


def fit(y, F, ppy, lags):
    """Normal equations with a Newey-West (or, at 0 lags, White) sandwich summed over pairs of dates."""
    data = pd.concat([y.rename("__y__"), F], axis=1).dropna()
    yv = data.pop("__y__").to_numpy(float)
    X = np.column_stack([np.ones(len(yv))] + [data[c].to_numpy(float) for c in data.columns])
    n, k = X.shape
    b = np.linalg.solve(X.T @ X, X.T @ yv)
    e = yv - X @ b
    g = X * e[:, None]
    S = g.T @ g
    for lag in range(1, lags + 1):
        for t in range(lag, n):
            S += (1 - lag / (lags + 1)) * (np.outer(g[t], g[t - lag]) + np.outer(g[t - lag], g[t]))
    inv = np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(inv @ S @ inv))
    t = b[0] / se[0]
    return {"alpha": ppy * b[0], "alpha_t": t, "p": 2 * stats.t.sf(abs(t), n - k), "betas": dict(zip(data.columns, b[1:])),
            "resid": np.sqrt(e @ e / (n - k) * ppy)}


def rolling_range(y, F, name, window=36):
    data = pd.concat([y.rename("__y__"), F], axis=1).dropna()
    col = 1 + list(F.columns).index(name)
    values = []
    for end in range(window, len(data) + 1):
        part = data.iloc[end - window:end]
        X = np.column_stack([np.ones(window), part[list(F.columns)].to_numpy(float)])
        values.append(np.linalg.solve(X.T @ X, X.T @ part["__y__"].to_numpy(float))[col])
    return max(values) - min(values)


BOOK = {n: fit(BOOKS[n], FACTORS[SIX], 12, 3) for n in BOOKS}
MODEL = {n: fit(MODELS[n], ASSETS[ASSET], 252, 0) for n in MODELS}
_p = sorted((f["p"], n) for n, f in BOOK.items())
SURVIVORS = 0
for k, (p, _) in enumerate(_p):
    if p > 0.05 / (len(_p) - k):
        break
    SURVIVORS += 1
QUAL_RANGE = rolling_range(BOOKS["Vale Quality Equity"], FACTORS[SIX], "QUAL")
LEAST = max(list(BOOK.items()) + list(MODEL.items()), key=lambda item: item[1]["resid"])[0]
LOADINGS = np.array([[BOOK[n]["betas"][f] for f in SIX] for n in BOOKS])


def heatmap_axes():
    for number in plt.get_fignums():
        for ax in plt.figure(number).axes:
            labels = {t.get_text() for t in ax.get_xticklabels()} | {t.get_text() for t in ax.get_yticklabels()}
            if set(SIX) <= labels and (ax.images or any(type(c).__name__ == "QuadMesh" for c in ax.collections)):
                return ax
    return None


@check("FINDINGS: the equity books", concept="port.fama_french",
       feedback="Wrenfield's figures come from its six-factor regression (3 Newey-West lags, alpha times 12); the quality "
       "range is the highest minus the lowest of Vale Quality Equity's 36-month rolling QUAL loading.")
def books(s):
    found = s.findings(FIELDS)
    expect.close(found["wrenfield_alpha"], BOOK["Wrenfield Smaller Companies Fund"]["alpha"], kind="numerical", what='FINDINGS["wrenfield_alpha"]')
    expect.close(found["wrenfield_alpha_t"], BOOK["Wrenfield Smaller Companies Fund"]["alpha_t"], kind="numerical", what='FINDINGS["wrenfield_alpha_t"]')
    expect.close(found["quality_qual_loading"], BOOK["Vale Quality Equity"]["betas"]["QUAL"], kind="numerical", what='FINDINGS["quality_qual_loading"]')
    expect.close(found["quality_qual_range"], QUAL_RANGE, kind="numerical", what='FINDINGS["quality_qual_range"]')


@check("FINDINGS: the flagship on the asset-class factors", concept="port.factor_models",
       feedback="The flagship's daily return minus RF, regressed on EQUITY, BOND and GOLD together, White's standard "
       "errors, alpha times 252.")
def flagship(s):
    found = s.findings(FIELDS)
    expect.close(found["flagship_equity_loading"], MODEL["flagship"]["betas"]["EQUITY"], kind="numerical", what='FINDINGS["flagship_equity_loading"]')
    expect.close(found["flagship_bond_loading"], MODEL["flagship"]["betas"]["BOND"], kind="numerical", what='FINDINGS["flagship_bond_loading"]')
    expect.close(found["flagship_alpha"], MODEL["flagship"]["alpha"], kind="numerical", what='FINDINGS["flagship_alpha"]')


@check("FINDINGS: what survives, and what is least explained", concept="stat.multiple_testing",
       feedback="Holm at 5% across the four equity books' alpha p-values; the least explained portfolio has the largest "
       "annualised residual volatility among all nine.")
def survivors(s):
    found = s.findings(FIELDS)
    expect.equal(int(found["holm_survivors"]), SURVIVORS, what='FINDINGS["holm_survivors"]')
    expect.equal(found["least_explained"], LEAST, what='FINDINGS["least_explained"]')


@check("report.md: six sections", concept="port.factor_models",
       feedback="Your code must write report.md with sections headed Summary, Method, Exposures, Stability, Unexplained "
       "and Limitations, each with at least 30 words.")
def sections(s):
    s.report(["Summary", "Method", "Exposures", "Stability", "Unexplained", "Limitations"])


@check("report.md states the figures the code computed", concept="se.reproducibility",
       feedback="Write each figure from the computed value (an f-string), as a decimal or a percentage: Wrenfield's "
       "six-factor alpha, Vale Quality Equity's QUAL loading, the flagship's equity loading and the rolling QUAL range.")
def figures(s):
    s.expect_figures_reported({"Wrenfield's six-factor alpha": BOOK["Wrenfield Smaller Companies Fund"]["alpha"],
                               "Vale Quality Equity's QUAL loading": BOOK["Vale Quality Equity"]["betas"]["QUAL"],
                               "the flagship's equity loading": MODEL["flagship"]["betas"]["EQUITY"],
                               "the range of the rolling QUAL loading": QUAL_RANGE})


@check("A heatmap of the books' loadings", concept="ds.heatmaps",
       feedback="Draw the four books' loadings on the six factors as a heatmap (imshow, pcolormesh or seaborn's "
       "heatmap), with the factor names as tick labels on one axis.")
def heatmap(s):
    expect.true(heatmap_axes() is not None, "I could not find a heatmap whose tick labels include the six factor names.")


@check("Hidden check", hidden=True, category="correctness", concept="ds.heatmaps",
       feedback="A hidden check reads the numbers behind your heatmap. They should be the four equity books' loadings on "
       "the six factors, one row or column per book, not their t-statistics, ranges or any other table.")
def heatmap_values(s):
    ax = heatmap_axes()
    expect.true(ax is not None, "no heatmap")
    data = np.asarray(ax.images[0].get_array() if ax.images else
                      next(c for c in ax.collections if type(c).__name__ == "QuadMesh").get_array(), dtype=float)
    flat = np.sort(data.ravel())
    expect.true(flat.size == LOADINGS.size and np.allclose(flat, np.sort(LOADINGS.ravel()), atol=1e-6), "heatmap values")


@check("Hidden check", hidden=True, category="correctness", concept="se.reproducibility",
       feedback="A hidden check reruns your own exposures function on Wrenfield and the flagship. Your FINDINGS did not "
       "reproduce from it exactly: every figure must come from the code that computed it, never typed in.")
def reproduces(s):
    found = s.findings(FIELDS)
    mine = s.call("exposures", BOOKS["Wrenfield Smaller Companies Fund"], FACTORS[SIX], 12, 3)
    expect.close(found["wrenfield_alpha"], mine["alpha"], tol=1e-12, what="wrenfield_alpha")
    mine = s.call("exposures", MODELS["flagship"], ASSETS[ASSET], 252, 0)
    expect.close(found["flagship_equity_loading"], mine["betas"]["EQUITY"], tol=1e-12, what="flagship_equity_loading")

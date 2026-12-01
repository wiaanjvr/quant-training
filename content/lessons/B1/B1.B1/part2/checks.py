import csv
import math

import numpy as np
import pandas as pd

from qcheck import CheckFailed, chart_title, check, expect, short

_CACHE = {}
PROFILES = ["conservative", "balanced", "growth"]


def inputs():
    """Sleeve (tickers, sectors), targets {profile: {sector: weight}}, and the normal and stress estimates."""
    if "W" not in _CACHE:
        with open("equity_sleeve.csv", encoding="utf-8", newline="") as handle:
            sleeve = list(csv.DictReader(handle))
        tickers = [row["ticker"] for row in sleeve]
        sectors_of = [row["sector"] for row in sleeve]
        sectors = sorted(set(sectors_of))
        targets = {}
        with open("model_portfolios.csv", encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                targets.setdefault(row["risk_profile"], {})[row["sector"]] = float(row["target_weight"])
        counts = {s: sectors_of.count(s) for s in sectors}
        W = np.array([[targets[p].get(sectors_of[i], 0.0) / counts[sectors_of[i]] for i in range(len(tickers))] for p in PROFILES])
        with open("sleeve_history.csv", encoding="utf-8", newline="") as handle:
            reader = csv.reader(handle)
            next(reader)
            rows = list(reader)
        X = np.array([[float(v) if v else math.nan for v in row[1:]] for row in rows])
        with open("regimes.csv", encoding="utf-8", newline="") as handle:
            regime = {row["date"]: row["regime"] for row in csv.DictReader(handle)}
        stress = np.array([regime[row[0]] == "high_volatility" for row in rows])
        _CACHE.update(W=W, sectors=sectors, sectors_of=sectors_of, normal=estimate(X), stress=estimate(X[stress]))
    return _CACHE


def estimate(X, floor=1e-6):
    frame = pd.DataFrame(X)
    C, vol = frame.corr().to_numpy(), frame.std().to_numpy()
    values, V = np.linalg.eigh(C)
    if values[0] < floor:
        B = (V * np.maximum(values, floor)) @ V.T
        d = np.sqrt(np.diag(B))
        C = B / d[:, None] / d[None, :]
    return C * vol[:, None] * vol[None, :]


def frames():
    return pd.read_csv("model_portfolios.csv"), pd.read_csv("equity_sleeve.csv")


def weights(s, models, sleeve, profiles, what):
    W = s.call("model_weights", models, sleeve, profiles)
    W = np.asarray(W, dtype=float) if W is not None else None
    if W is None or W.shape != (len(profiles), len(sleeve)):
        raise CheckFailed(f"`{what}` should have shape {(len(profiles), len(sleeve))}, but gave {short(W)}.")
    return W


def reference_shares(W, Sigma, sectors_of, sectors):
    S = np.array([[1.0 if sectors_of[i] == s else 0.0 for s in sectors] for i in range(len(sectors_of))])
    contributions = W * (W @ Sigma)
    return contributions @ S / contributions.sum(axis=1, keepdims=True)


@check(
    "model_weights: the three house models in the sleeve",
    concept="la.matrix_multiplication",
    feedback="Each sector's target is split equally among the sleeve's names in that sector: a profile-by-sector "
    "table times a sector-by-name table, with each sector's column divided by its number of names. Rows follow "
    "`profiles`, columns the sleeve's rows, and each row adds up to one.",
)
def house_models(s):
    data = inputs()
    models, sleeve = frames()
    W = weights(s, models, sleeve, PROFILES, "model_weights(models, sleeve, profiles)")
    bad = ~np.isclose(W, data["W"], rtol=1e-12, atol=1e-15)
    if bad.any():
        i, j = (int(k) for k in np.argwhere(bad)[0])
        expect.close(float(W[i, j]), float(data["W"][i, j]), kind="closed_form", what=f"the {PROFILES[i]} model's weight in {sleeve['ticker'][j]}")
    expect.true(np.allclose(W.sum(axis=1), 1.0), "Each model's weights should add up to one.")


@check(
    "model_volatility: every model at once, normal and stress",
    concept="la.quadratic_forms",
    feedback="Each model's daily variance is w' Sigma w; for all of them at once it is the diagonal of W Sigma W', "
    "which `((W @ Sigma) * W).sum(axis=1)` gives without forming the whole matrix. Annualise with the square root "
    "of 252 days.",
)
def volatility(s):
    data = inputs()
    W = data["W"]
    for label in ("normal", "stress"):
        Sigma = data[label]
        found = np.asarray(s.call("model_volatility", W, Sigma), dtype=float)
        expected = np.sqrt(np.einsum("ij,jk,ik->i", W, Sigma, W) * 252)
        expect.true(found.shape == (3,), f"`model_volatility(W, Sigma)` should have shape (3,), not {found.shape}.")
        for k, profile in enumerate(PROFILES):
            expect.close(float(found[k]), float(expected[k]), rel=1e-9, what=f"the {profile} model's {label} volatility")


@check(
    "model_volatility does not loop over the models",
    category="efficiency",
    concept="ds.numpy_vectorisation",
    feedback="Compute every model's variance in one expression: `((W @ Sigma) * W).sum(axis=1)` or `np.einsum`. A "
    "loop or comprehension over the rows of W does the same work one model at a time.",
)
def vectorised(s):
    looped = s.uses_loop(within="model_volatility") or s.uses_comprehension(within="model_volatility")
    expect.true(not looped, "`model_volatility` loops over the models.")


@check(
    "sector_shares: each sector's share of each model's variance",
    concept="la.quadratic_forms",
    feedback="A name's contribution is w_i (Sigma w)_i; a sector's is the sum over its names; the shares divide by "
    "w' Sigma w, so each row adds up to one. Columns are the sectors in alphabetical order, rows the profiles.",
)
def shares(s):
    data = inputs()
    models, sleeve = frames()
    found = s.call("sector_shares", data["W"], data["normal"], sleeve, PROFILES)
    if not isinstance(found, pd.DataFrame):
        raise CheckFailed(f"`sector_shares(...)` should give a DataFrame, but gave {short(found)}.")
    expect.equal(list(found.index), PROFILES, what="sector_shares(...).index")
    expect.equal(list(found.columns), data["sectors"], what="sector_shares(...).columns")
    expected = reference_shares(data["W"], data["normal"], data["sectors_of"], data["sectors"])
    expect.true(np.allclose(found.to_numpy(dtype=float), expected, rtol=1e-9, atol=1e-12),
                "Some sector's share differs from w_i (Sigma w)_i summed over its names, over w' Sigma w.")


@check(
    "risk_heatmap: the shares, labelled, on a scale from zero",
    concept="ds.heatmaps",
    feedback="Draw the DataFrame itself, so that its index labels the rows and its columns label the columns; set "
    "`vmin=0` so that the colour scale starts at zero; annotate the cells and give the chart a title. Return the figure.",
)
def heatmap(s):
    import matplotlib.figure

    data = inputs()
    expected = reference_shares(data["W"], data["normal"], data["sectors_of"], data["sectors"])
    frame = pd.DataFrame(expected, index=PROFILES, columns=data["sectors"])
    fig = s.call("risk_heatmap", frame)
    expect.true(isinstance(fig, matplotlib.figure.Figure), f"`risk_heatmap(shares)` should return a Figure, not {type(fig).__name__}.")
    ax = fig.axes[0]
    meshes = [c for c in [*ax.collections, *ax.images]      # sns.heatmap or pcolormesh, or imshow
              if hasattr(c, "get_array") and c.get_array() is not None and np.size(c.get_array()) == expected.size]
    expect.true(bool(meshes), "The heatmap should colour one cell per model and sector.")
    values = np.asarray(meshes[0].get_array(), dtype=float).reshape(expected.shape)
    expect.true(np.allclose(values, expected, rtol=1e-9), "The heatmap's cells should be the shares, profiles as rows and sectors as columns.")
    expect.true(abs(meshes[0].get_clim()[0]) < 1e-12, f"The colour scale starts at {meshes[0].get_clim()[0]:.3g}; start it at zero.")
    labels = {t.get_text() for t in ax.get_yticklabels()} | {t.get_text() for t in ax.get_xticklabels()}
    expect.true(set(PROFILES) <= labels and "Technology" in labels, "Label the rows with the profiles and the columns with the sectors.")
    expect.true(bool(chart_title(ax)), "Give the heatmap a title.")
    fig = s.call("risk_heatmap", frame.loc[["balanced"]])
    meshes = [c for c in [*fig.axes[0].collections, *fig.axes[0].images]
              if hasattr(c, "get_array") and c.get_array() is not None and np.size(c.get_array()) == 10]
    expect.true(bool(meshes) and abs(meshes[0].get_clim()[0]) < 1e-12,
                "For the balanced model alone, whose smallest share is about 0.04, the colour scale should still start at zero.")


@check(
    "simulate_models: reproducible, nothing global, the covariance of each model",
    concept="la.cholesky",
    feedback="Draw the forty names' shocks from `rng`, make them correlated with the Cholesky factor (`Z @ L.T`), and "
    "combine them with every model's weights (`@ W.T`). The simulated models then have covariance W Sigma W'.",
)
def simulated(s):
    data = inputs()
    W, Sigma = data["W"], data["stress"]
    s.expect_reproducible("simulate_models", W, Sigma, 20)
    expect.true(not s.uses_global_random(within="simulate_models"), "`simulate_models` draws from global random state.")
    n = 40_000
    found = np.asarray(s.call("simulate_models", W, Sigma, n, rng=np.random.default_rng(20261210)), dtype=float)
    expect.true(found.shape == (n, 3), f"`simulate_models(W, Sigma, {n}, rng)` should have shape ({n}, 3), not {found.shape}.")
    M = W @ Sigma @ W.T
    S = np.cov(found, rowvar=False)
    for j, k in [(0, 0), (1, 1), (2, 2), (0, 2)]:
        se = float(np.sqrt((M[j, j] * M[k, k] + M[j, k] ** 2) / n))
        expect.estimate(S[j, k], float(M[j, k]), se, what=f"the simulated covariance of models {j} and {k}")


@check(
    "Nothing you are given is modified",
    category="quality",
    concept="la.matrix_multiplication",
    feedback="Build new arrays and tables; never write into `W`, `Sigma`, `models` or `sleeve`.",
)
def untouched(s):
    data = inputs()
    models, sleeve = frames()
    s.expect_no_mutation("model_weights", models, sleeve, PROFILES)
    s.expect_no_mutation("model_volatility", data["W"], data["normal"])
    s.expect_no_mutation("sector_shares", data["W"], data["normal"], sleeve, PROFILES)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.matrix_multiplication",
    feedback="Hidden cases ask for the profiles in another order and for a subset of them, and pass a model whose "
    "targets name a sector the sleeve does not hold, which must be refused with ValueError: the model cannot be "
    "implemented.",
)
def other_models(s):
    data = inputs()
    models, sleeve = frames()
    W = weights(s, models, sleeve, ["growth", "conservative"], "model_weights(...)")
    expect.true(np.allclose(W, data["W"][[2, 0]], rtol=1e-12, atol=1e-15), "The rows should follow the profiles in the order given.")
    extra = pd.concat([models, pd.DataFrame([{"risk_profile": "income", "sector": "Shipping", "target_weight": 0.2},
                                             {"risk_profile": "income", "sector": "Utilities", "target_weight": 0.8}])], ignore_index=True)
    expect.raises(ValueError, s.fn("model_weights"), extra, sleeve.copy(), ["income"], what="model_weights(...)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.quadratic_forms",
    feedback="A hidden case passes a long-short portfolio and a single model as a one-row W. The same formulas hold: "
    "a sector that hedges the rest has a negative share, and the shares still add up to one.",
)
def long_short(s):
    data = inputs()
    models, sleeve = frames()
    W = (data["W"][2] - data["W"][0])[None, :]
    found = np.asarray(s.call("model_volatility", W, data["normal"]), dtype=float)
    expect.close(float(found[0]), float(np.sqrt(W[0] @ data["normal"] @ W[0] * 252)), rel=1e-9, what="model_volatility(...)")
    table = s.call("sector_shares", W, data["normal"], sleeve, ["growth minus conservative"])
    expected = reference_shares(W, data["normal"], data["sectors_of"], data["sectors"])
    expect.true(np.allclose(table.to_numpy(dtype=float), expected, rtol=1e-9, atol=1e-12), "sector_shares(...) differs for a long-short portfolio.")

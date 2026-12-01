import csv

import numpy as np

from qcheck import CheckFailed, check, expect, short

_CACHE = {}


def book():
    """X (T x n), W (m x n) at the last close, S (n x k), read with csv only."""
    if "book" not in _CACHE:
        with open("prices.csv", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        tickers = sorted({row["ticker"] for row in rows})
        dates = sorted({row["date"] for row in rows})
        close = {(row["date"], row["ticker"]): float(row["close"]) for row in rows}
        P = np.array([[close[(d, t)] for t in tickers] for d in dates])
        X = P[1:] / P[:-1] - 1
        with open("holdings.csv", encoding="utf-8", newline="") as handle:
            held = list(csv.DictReader(handle))
        accounts = sorted({row["account_id"] for row in held})
        V = np.zeros((len(accounts), len(tickers)))
        for row in held:
            V[accounts.index(row["account_id"]), tickers.index(row["ticker"])] = float(row["market_value"])
        W = V / V.sum(axis=1, keepdims=True)
        with open("securities.csv", encoding="utf-8", newline="") as handle:
            sector_of = {row["ticker"]: row["sector"] for row in csv.DictReader(handle)}
        sectors = sorted(set(sector_of.values()))
        S = np.array([[1.0 if sector_of[t] == name else 0.0 for name in sectors] for t in tickers])
        _CACHE["book"] = (X, W, S)
    X, W, S = _CACHE["book"]
    return X.copy(), W.copy(), S.copy()


def expect_matrix(actual, expected, what, kind="closed_form"):
    expected = np.asarray(expected, dtype=float)
    if actual is None:
        raise CheckFailed(f"`{what}` gave None. A function with no `return` statement returns None.")
    if not isinstance(actual, np.ndarray):
        raise CheckFailed(f"`{what}` should give a NumPy array, but it gave {short(actual)} ({type(actual).__name__}).")
    if actual.shape != expected.shape:
        raise CheckFailed(f"`{what}` has shape {actual.shape}; it should have shape {expected.shape}.")
    diff = np.abs(actual.astype(float) - expected)
    allowed = np.maximum(1e-12, 1e-9 * np.abs(expected))
    if not (diff <= allowed).all():
        index = [int(i) for i in np.argwhere(~(diff <= allowed))[0]]
        expect.close(float(actual[tuple(index)]), float(expected[tuple(index)]), kind=kind, what=f"{what}{index}")


# Three days, three tickers, three accounts: every size the same, so a wrong product still runs.
SQ_X = np.array([[0.01, 0.02, -0.03], [0.00, -0.01, 0.04], [0.02, 0.00, 0.01]])
SQ_W = np.array([[0.5, 0.5, 0.0], [0.2, 0.3, 0.5], [0.0, 0.1, 0.9]])
SQ_S = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 1.0, 0.0]])


@check(
    "account_history: one row per day, one column per account",
    concept="la.matmul_shapes",
    feedback="Days by tickers, times tickers by accounts, gives days by accounts. `W` has the tickers in its "
    "columns, so it must be transposed before it can stand on the right of `X`.",
)
def history_shape(s):
    X, W, S = book()
    expect_matrix(s.call("account_history", X, W), X @ W.transpose(), "account_history(X, W)")


@check(
    "account_history: each entry is a day's returns dotted with an account's weights",
    concept="la.matrix_multiplication",
    feedback="Entry [t, i] should equal `X[t] @ W[i]`: day t's returns weighted by account i's weights.",
)
def history_entries(s):
    X, W, S = book()
    H = s.call("account_history", X, W)
    expect.true(isinstance(H, np.ndarray) and H.shape == (X.shape[0], W.shape[0]),
                f"`account_history(X, W)` should have shape {(X.shape[0], W.shape[0])}, but it is {short(H)}.")
    for t, i in [(0, 0), (100, 5), (781, 71), (400, 26)]:
        expected = sum(X[t, j] * W[i, j] for j in range(X.shape[1]))
        expect.close(float(H[t, i]), expected, kind="closed_form", what=f"account_history(X, W)[{t}, {i}]")


@check(
    "sector_weights: every account's weight in every sector, rows adding up to one",
    concept="la.matrix_multiplication",
    feedback="Accounts by tickers, times tickers by sectors: each entry adds up an account's weights over the "
    "tickers in one sector. Because each ticker is in exactly one sector, every row still adds up to one.",
)
def weights_by_sector(s):
    X, W, S = book()
    found = s.call("sector_weights", W, S)
    expect_matrix(found, W @ S, "sector_weights(W, S)")
    expect_matrix(found.sum(axis=1), np.ones(W.shape[0]), "sector_weights(W, S).sum(axis=1)")


@check(
    "sector_contributions: the breakdown adds up to each account's return",
    concept="la.matrix_multiplication",
    feedback="A position contributes its weight times its return. Multiply `W` by `r` element-wise (the "
    "`(n,)` returns broadcast along every row) to get each position's contribution, then add the "
    "contributions up within each sector with `S`. Multiplying sector weights by sector-summed returns adds "
    "the wrong things together.",
)
def contributions(s):
    X, W, S = book()
    r = X[-1]
    expected = np.array([[sum(W[i, j] * r[j] * S[j, c] for j in range(W.shape[1])) for c in range(S.shape[1])]
                         for i in range(W.shape[0])])
    found = s.call("sector_contributions", W, r, S)
    expect_matrix(found, expected, "sector_contributions(W, r, S)")
    expect_matrix(found.sum(axis=1), W @ r, "sector_contributions(W, r, S).sum(axis=1)")


@check(
    "sector_contributions on the worst day in the history",
    category="edge",
    concept="ds.numpy_broadcasting",
    feedback="On a day when everything falls, every contribution is negative and the rows still add up to "
    "each account's return. `W * r` lines `r` up with the columns, one return per ticker.",
)
def worst_day(s):
    X, W, S = book()
    t = int(np.argmin(X.mean(axis=1)))
    found = s.call("sector_contributions", W, X[t], S)
    expect_matrix(found, (W * X[t]) @ S, "sector_contributions(W, X[worst_day], S)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.transpose",
    feedback="A hidden case uses as many days as tickers and as many accounts as both. With every size equal, "
    "a product taken the wrong way round, or without the transpose, runs and returns a table of the right "
    "shape and the wrong numbers. Reason about which index each product must remove.",
)
def all_square(s):
    expect_matrix(s.call("account_history", SQ_X, SQ_W), SQ_X @ SQ_W.transpose(), "account_history(...)")
    expect_matrix(s.call("sector_weights", SQ_W, SQ_S), SQ_W @ SQ_S, "sector_weights(...)")
    expect_matrix(s.call("sector_contributions", SQ_W, SQ_X[0], SQ_S), (SQ_W * SQ_X[0]) @ SQ_S, "sector_contributions(...)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.matmul_shapes",
    feedback="A hidden case has a single account, a single day, and a sector that the account does not hold. "
    "The results stay 2-D, `(1, m)` or `(m, k)`, and a sector with no holdings has a weight and a "
    "contribution of exactly zero.",
)
def thin(s):
    X, W, S = book()
    one_account = W[26:27]
    expect_matrix(s.call("account_history", X[:1], one_account), X[:1] @ one_account.transpose(), "account_history(...)")
    expect_matrix(s.call("sector_weights", one_account, S), one_account @ S, "sector_weights(...)")
    expect_matrix(s.call("sector_contributions", one_account, X[5], S), (one_account * X[5]) @ S, "sector_contributions(...)")


@check(
    "Nothing you are given is modified",
    category="quality",
    concept="la.matrices",
    feedback="The committee pack calls all three on the same matrices. Build new arrays rather than writing "
    "into `X`, `W`, `r` or `S`.",
)
def untouched(s):
    X, W, S = book()
    s.expect_no_mutation("account_history", X[:50], W)
    s.expect_no_mutation("sector_weights", W, S)
    s.expect_no_mutation("sector_contributions", W, X[10], S)

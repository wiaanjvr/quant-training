import csv

import numpy as np

from qcheck import check, expect


def statement_rows(path="kingsbridge_quarterly.csv"):
    with open(path, newline="", encoding="utf-8") as handle:
        return [{"quarter_end": r["quarter_end"], "called": float(r["called"]),
                 "distributed": float(r["distributed"]), "nav": float(r["nav"])} for r in csv.DictReader(handle)]


def index_levels():
    with open("index.csv", newline="", encoding="utf-8") as handle:
        return {r["date"]: float(r["level"]) for r in csv.DictReader(handle)}


def reference(rows, alpha, previous):
    """Vectorised with numpy: value gained per pound of opening NAV, then the model inverted."""
    nav = np.array([r["nav"] for r in rows])
    flows = np.array([r["distributed"] - r["called"] for r in rows])
    rep = (nav[1:] + flows[1:]) / nav[:-1] - 1
    lag = np.concatenate([[previous], rep[:-1]])
    uns = rep / alpha - (1 - alpha) / alpha * lag
    idx = index_levels()
    lv = np.array([idx[r["quarter_end"]] for r in rows])
    lst = lv[1:] / lv[:-1] - 1
    out = {"reported": rep.tolist(), "unsmoothed": uns.tolist(), "listed": lst.tolist()}
    for name, series in (("reported", rep), ("unsmoothed", uns)):
        out[f"annual_{name}"] = float(np.exp(np.log1p(series).sum() * 4 / len(series)) - 1)
    for name, series in (("reported", rep), ("unsmoothed", uns), ("listed", lst)):
        out[f"vol_{name}"] = float(np.std(series, ddof=1) * 2)
        out[f"worst_{name}"] = float(series.min())
    return out


def run(s, rows=None, alpha=0.2, previous=0.033):
    rows = rows if rows is not None else s.call("load_statement", "kingsbridge_quarterly.csv")
    index = s.call("load_index", "index.csv")
    return s.call("smoothing_review", [dict(r) for r in rows], index, alpha, previous)


@check("Reported quarterly returns include the distributions", concept="fin.pooled_vehicles",
       feedback="A distribution paid at the quarter end is value the trust received: add it to the NAV (and take off any call) before dividing by the previous NAV.")
def reported(s):
    got, want = run(s), reference(statement_rows(), 0.2, 0.033)
    expect.seq_close(list(got["reported"]), want["reported"], tol=1e-12, what="review['reported']")


@check("Unsmoothed returns, starting from the previous report", concept="fin.illiquidity",
       feedback="r_t = (r*_t - (1 - alpha) * r*_(t-1)) / alpha. For the first quarter r*_(t-1) is `previous`; after that it is the reported return of the quarter before, not the unsmoothed one.")
def unsmoothed(s):
    got, want = run(s), reference(statement_rows(), 0.2, 0.033)
    expect.equal(len(got["unsmoothed"]), len(want["unsmoothed"]), what="len(review['unsmoothed'])")
    expect.seq_close(list(got["unsmoothed"]), want["unsmoothed"], tol=1e-9, what="review['unsmoothed']")


@check("Listed returns over the same quarters", concept="fin.alternatives",
       feedback="The index level on each quarter-end date of the statement over the level on the previous one, minus one.")
def listed(s):
    got, want = run(s), reference(statement_rows(), 0.2, 0.033)
    expect.seq_close(list(got["listed"]), want["listed"], tol=1e-12, what="review['listed']")


@check("Annual returns compound with the power 4 / n", concept="fin.compounding",
       feedback="Multiply the quarterly growth factors, raise the product to 4 / n for n quarters, and subtract one. The average quarterly return times four ignores compounding.")
def annual(s):
    got, want = run(s), reference(statement_rows(), 0.2, 0.033)
    expect.close(got["annual_reported"], want["annual_reported"], kind="closed_form", what="review['annual_reported']")
    expect.close(got["annual_unsmoothed"], want["annual_unsmoothed"], kind="closed_form", what="review['annual_unsmoothed']")


@check("Volatilities: sample standard deviation times 2", concept="fin.illiquidity",
       feedback="Quarterly data: statistics.stdev (n - 1) times the square root of 4. The square root of 252 is for daily returns.")
def vols(s):
    got, want = run(s), reference(statement_rows(), 0.2, 0.033)
    for name in ("reported", "unsmoothed", "listed"):
        expect.close(got[f"vol_{name}"], want[f"vol_{name}"], kind="closed_form", what=f"review['vol_{name}']")


@check("The worst quarters", concept="fin.illiquidity")
def worst(s):
    got, want = run(s), reference(statement_rows(), 0.2, 0.033)
    for name in ("reported", "unsmoothed", "listed"):
        expect.close(got[f"worst_{name}"], want[f"worst_{name}"], kind="closed_form", what=f"review['worst_{name}']")


@check("The statement is not changed", category="quality", concept="py.dicts")
def no_mutation(s):
    rows = s.call("load_statement", "kingsbridge_quarterly.csv")
    index = s.call("load_index", "index.csv")
    s.expect_no_mutation("smoothing_review", rows, index, 0.2, 0.033)


PROPERTY = [
    {"quarter_end": "2024-06-28", "called": 0.0, "distributed": 0.0, "nav": 4_000_000.0},
    {"quarter_end": "2024-09-30", "called": 500_000.0, "distributed": 0.0, "nav": 4_590_000.0},
    {"quarter_end": "2024-12-31", "called": 0.0, "distributed": 120_000.0, "nav": 4_560_000.0},
    {"quarter_end": "2025-03-31", "called": 250_000.0, "distributed": 0.0, "nav": 4_905_000.0},
    {"quarter_end": "2025-06-30", "called": 0.0, "distributed": 150_000.0, "nav": 4_890_000.0},
    {"quarter_end": "2025-09-30", "called": 0.0, "distributed": 0.0, "nav": 5_010_000.0},
]


@check("Hidden check", hidden=True, concept="fin.illiquidity",
       feedback="Another fund, a property fund with capital calls as well as distributions, a different alpha and a different previous report. Calls are money the investor paid in, so they come off the end value before the return is taken; every other rule is unchanged.")
def hidden_property(s):
    got = run(s, PROPERTY, alpha=0.35, previous=0.012)
    want = reference(PROPERTY, 0.35, 0.012)
    expect.seq_close(list(got["reported"]), want["reported"], tol=1e-12, what="the property fund's reported returns")
    expect.seq_close(list(got["unsmoothed"]), want["unsmoothed"], tol=1e-9, what="the property fund's unsmoothed returns")
    expect.close(got["vol_unsmoothed"], want["vol_unsmoothed"], kind="closed_form", what="the property fund's unsmoothed volatility")


@check("Hidden check", hidden=True, category="edge", concept="fin.illiquidity",
       feedback="With alpha equal to 1 there is no smoothing: the unsmoothed series must equal the reported one exactly, whatever the previous report was.")
def hidden_no_smoothing(s):
    got = run(s, alpha=1.0, previous=0.5)
    expect.seq_close(list(got["unsmoothed"]), list(got["reported"]), tol=1e-12, what="the unsmoothed series when alpha is 1")

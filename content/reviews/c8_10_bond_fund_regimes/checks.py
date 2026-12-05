import numpy as np
import pandas as pd

from qcheck import check, expect, short

F = pd.read_csv("fund_prices.csv", parse_dates=["date"])
LAB = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]


def reference(nav, labels):
    nav = nav.sort_index()
    r = nav.to_numpy()[1:] / nav.to_numpy()[:-1] - 1
    lab = labels.reindex(nav.index[1:]).to_numpy()
    return {k: 252 * r[lab == k].mean() for k in sorted(set(lab[pd.notna(lab)]))}


def agree(s, fund, label):
    nav = F[F["fund_id"] == fund].set_index("date")["nav"]
    got = s.call("returns_by_regime", nav, LAB)
    ref = reference(nav, LAB)
    expect.true(isinstance(got, pd.Series), f"`returns_by_regime({label})` should return a Series indexed by regime; it returned {short(got)}.")
    expect.true(sorted(got.index) == sorted(ref), f"`returns_by_regime({label})` should have one value per regime: {sorted(ref)}.")
    for k, v in ref.items():
        expect.close(got[k], v, kind="numerical", what=f"returns_by_regime({label})[{k!r}]")


@check("The bond fund by regime", concept="qr.regime_conditional",
       feedback="Daily simple returns of the NAV; each labelled by the regime of its own date; the mean per regime times 252.")
def sgbe(s):
    agree(s, "SGBE", "sgbe_nav, labels")


@check("Another fund, rows out of order", category="edge", concept="qr.regime_conditional",
       feedback="Sort the NAVs by date before taking returns.")
def kgld(s):
    nav = F[F["fund_id"] == "KGLD"].set_index("date")["nav"].iloc[::-1]
    got = s.call("returns_by_regime", nav, LAB)
    for k, v in reference(nav, LAB).items():
        expect.close(got[k], v, kind="numerical", what=f"returns_by_regime(reversed_gold_nav, labels)[{k!r}]")


@check("Inputs unchanged", category="quality", concept="qr.regime_conditional",
       feedback="Compute returns into a new Series.")
def no_mutation(s):
    s.expect_no_mutation("returns_by_regime", F[F["fund_id"] == "SGBE"].set_index("date")["nav"].copy(), LAB.copy())

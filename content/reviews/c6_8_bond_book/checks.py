import pandas as pd

from qcheck import check, expect, short

PD = {"AAA": 0.0001, "A": 0.0006, "BBB": 0.0018, "BB": 0.0080, "B": 0.0350}
BOOK = pd.DataFrame({"face": [500_000, 300_000, 2_000_000], "dirty": [101.80, 97.77, 99.2],
                     "duration": [2.45, 7.9, 4.6], "rating": ["BBB", "B", "BB"], "eur_per_unit": [1.0, 1.0, 0.0535]},
                    index=["Fenwick 2029", "Sable 2038", "Rand government 2031"])


def ref(book, recovery=0.40):
    dv = el = 0.0
    for f, d, dur, r, x in book[["face", "dirty", "duration", "rating", "eur_per_unit"]].itertuples(index=False):
        v = f * d / 100 * x
        dv += dur * v / 10_000
        el += PD[r] * (v - recovery * f * x)
    return dv, el


@check("DV01 in euros", concept="risk.rate_sensitivity",
       feedback="Each bond's value in euros is face x dirty / 100 x eur_per_unit; DV01 = duration x value x 0.0001, added up.")
def dv01(s):
    got = s.call("bond_book", BOOK, PD)
    expect.true(isinstance(got, dict) and {"dv01", "expected_loss"} <= set(got), f"`bond_book(...)` should return a dict; it returned {short(got)}.")
    expect.close(float(got["dv01"]), ref(BOOK)[0], rel=1e-12, what='bond_book(bonds, pd_table)["dv01"]')


@check("Expected loss with recovery on face", concept="risk.credit_exposure",
       feedback="PD x (dirty value - recovery x face), both in euros, added up. The recovery is a share of face value.")
def loss(s):
    expect.close(float(s.call("bond_book", BOOK, PD)["expected_loss"]), ref(BOOK)[1], rel=1e-12, what='bond_book(bonds, pd_table)["expected_loss"]')


@check("Another recovery", category="edge", concept="risk.credit_exposure",
       feedback="The recovery argument replaces 0.40 everywhere it is used.")
def recovery(s):
    expect.close(float(s.call("bond_book", BOOK, PD, 0.25)["expected_loss"]), ref(BOOK, 0.25)[1], rel=1e-12,
                 what='bond_book(bonds, pd_table, 0.25)["expected_loss"]')

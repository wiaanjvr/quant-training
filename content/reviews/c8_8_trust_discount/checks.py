import math

import numpy as np
import pandas as pd

from qcheck import check, expect

F = pd.read_csv("fund_prices.csv", parse_dates=["date"])
C = F[F["fund_id"] == "CPIT"].set_index("date")


def reference(nav, price):
    both = pd.concat([nav, price], axis=1, join="inner").dropna().sort_index()
    d = both.iloc[:, 1].to_numpy() / both.iloc[:, 0].to_numpy() - 1
    x, y = d[:-1], d[1:]
    phi = ((x - x.mean()) * (y - y.mean())).sum() / ((x - x.mean()) ** 2).sum()
    return d.mean(), phi, math.log(0.5) / math.log(phi)


def agree(s, nav, price, label):
    got = s.call("discount_reversion", nav, price)
    mean, phi, half = reference(nav, price)
    expect.close(got["mean_discount"], mean, kind="numerical", what=f'discount_reversion({label})["mean_discount"]')
    expect.close(got["phi"], phi, kind="numerical", what=f'discount_reversion({label})["phi"]')
    expect.close(got["half_life"], half, kind="numerical", what=f'discount_reversion({label})["half_life"]')


@check("CPIT's discount", concept="qr.mean_reversion",
       feedback="The discount is price / NAV - 1 each day; phi is the OLS slope of each day's discount on the day before's, "
       "with an intercept; the half-life is ln(0.5) / ln(phi) days.")
def cpit(s):
    agree(s, C["nav"], C["market_price"], "cpit_nav, cpit_price")


@check("Series that do not line up", category="edge", concept="qr.mean_reversion",
       feedback="Use only the dates both series have, in date order.")
def misaligned(s):
    nav = C["nav"].iloc[::-1]
    price = C["market_price"].drop(C.index[100:140])
    agree(s, nav, price, "reversed_nav, price_with_a_gap")


@check("Inputs unchanged", category="quality", concept="qr.mean_reversion",
       feedback="Align copies; never sort or fill the caller's series.")
def no_mutation(s):
    s.expect_no_mutation("discount_reversion", C["nav"].copy(), C["market_price"].copy())

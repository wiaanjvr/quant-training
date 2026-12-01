from qcheck import check, expect

START_ZAR, END_ZAR = 0.051890, 0.059643


@check("rand per dollar and the currency return")
def e1(s):
    expect.close(s.var("zar_per_usd_start"), 1 / START_ZAR, rel=1e-9, what="zar_per_usd_start")
    expect.close(s.var("zar_per_usd_end"), 1 / END_ZAR, rel=1e-9, what="zar_per_usd_end")
    expect.close(s.var("currency_return"), START_ZAR / END_ZAR - 1, tol=1e-9, what="currency_return")


@check("rand return, multiplied and added")
def e2(s):
    fx = START_ZAR / END_ZAR - 1
    expect.close(s.var("rand_return"), 1.08 * (1 + fx) - 1, tol=1e-9, what="rand_return")
    expect.close(s.var("additive"), 0.08 + fx, tol=1e-9, what="additive")


@check("a cross rate")
def e3(s):
    expect.close(s.var("zar_per_gbp"), 1.233958 / END_ZAR, rel=1e-9, what="zar_per_gbp")


@check("a forward, and the day-count effect")
def e4(s):
    spot = 1 / END_ZAR
    expect.close(s.var("forward"), spot * (1 + 0.07498 * 90 / 365) / (1 + 0.04246 * 90 / 360), rel=1e-9, what="forward")
    expect.close(s.var("forward_same_rate"), spot * (1 + 0.04246 * 90 / 365) / (1 + 0.04246 * 90 / 360), rel=1e-9, what="forward_same_rate")

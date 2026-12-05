import pandas as pd

from qcheck import check, expect


def cash(face, clean, c, f, maturity, settle):
    step, settle_ts = pd.DateOffset(months=12 // f), pd.Timestamp(settle)
    nxt = pd.Timestamp(maturity)
    while nxt - step > settle_ts:
        nxt -= step
    prev = nxt - step
    return face / 100 * (clean + 100 * c / f * (settle_ts - prev).days / (nxt - prev).days)


@check("The Farringtons' gilt", concept="fi.accrued_clean_dirty",
       feedback="Add the accrued interest per 100 to the clean price before multiplying by face / 100: actual days since "
       "15 October over the actual days to 15 April.")
def note(s):
    s.expect_call("settlement_cash", 400_000, 90.875, 0.025, 2, "2036-10-15", "2026-12-09",
                  returns=cash(400_000, 90.875, 0.025, 2, "2036-10-15", "2026-12-09"), tol=0.005)


@check("On a coupon date nothing has accrued", category="edge", concept="fi.accrued_clean_dirty",
       feedback="A coupon paid on the settlement date belongs to the seller, and a new period starts with nothing accrued.")
def coupon_date(s):
    s.expect_call("settlement_cash", 400_000, 90.875, 0.025, 2, "2036-10-15", "2026-10-15", returns=363_500.0, tol=0.005)


@check("A euro bond paying once a year", concept="fi.accrued_clean_dirty",
       feedback="With one coupon a year, the coupon per period is the whole annual coupon and the period runs twelve months.")
def annual(s):
    s.expect_call("settlement_cash", 1_000_000, 101.25, 0.0425, 1, "2033-03-01", "2026-12-09",
                  returns=cash(1_000_000, 101.25, 0.0425, 1, "2033-03-01", "2026-12-09"), tol=0.005)

import pandas as pd

from qcheck import check, expect

BONDS = {}


def bond(bond_id):
    if not BONDS:
        BONDS.update(pd.read_csv("bonds.csv").set_index("bond_id").to_dict("index"))
    b = BONDS[bond_id]
    return b["clean_price"], b["coupon_rate"], int(b["coupons_per_year"]), b["price_date"], b["maturity_date"]


_DATES = {}


def ref_dates(f, settlement, maturity):
    """Previous coupon date and remaining coupon dates, by listing every date back from maturity."""
    key = (f, str(pd.Timestamp(settlement)), str(pd.Timestamp(maturity)))
    if key not in _DATES:
        settlement, maturity = pd.Timestamp(settlement), pd.Timestamp(maturity)
        count = f * ((maturity.year - settlement.year) + 2)
        dates = [maturity - pd.DateOffset(months=12 // f * k) for k in range(count + 1)]
        previous = max(d for d in dates if d <= settlement)
        remaining = sorted(d for d in dates if d > settlement)
        _DATES[key] = (previous, remaining)
    return _DATES[key]


def ref_accrued(c, f, settlement, maturity):
    previous, remaining = ref_dates(f, settlement, maturity)
    return 100 * c / f * (pd.Timestamp(settlement) - previous).days / (remaining[0] - previous).days


def ref_dirty(y, c, f, settlement, maturity):
    previous, remaining = ref_dates(f, settlement, maturity)
    w = (remaining[0] - pd.Timestamp(settlement)).days / (remaining[0] - previous).days
    total = 0.0
    for j in range(1, len(remaining) + 1):
        payment = 100 * c / f + (100 if j == len(remaining) else 0)
        total += payment / (1 + y / f) ** (w + j - 1)
    return total


def ref_ytm(clean, c, f, settlement, maturity):
    """Bisection on the pricing error, independent of brentq."""
    target = clean + ref_accrued(c, f, settlement, maturity)
    lo, hi = -0.5, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if ref_dirty(mid, c, f, settlement, maturity) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def args_text(name, *args):
    return f"{name}({', '.join(repr(a) for a in args)})"


@check(
    "accrued_interest: VHB063 on 30 October 2026",
    concept="fin.bond_basics",
    feedback="Find the coupon dates either side of settlement by stepping back from maturity. Accrued interest is "
    "the coupon per period times the share of the period that has passed, counted in actual days.",
)
def accrued_063(s):
    _, c, f, settle, mat = bond("VHB063")
    s.expect_call("accrued_interest", c, f, settle, mat, returns=ref_accrued(c, f, settle, mat), rel=1e-9)


@check("accrued_interest is zero on a coupon date", category="edge", concept="fin.bond_basics")
def accrued_on_coupon(s):
    s.expect_call("accrued_interest", 0.08, 2, "2026-03-01", "2030-03-01", returns=0.0, tol=1e-12)


@check(
    "dirty_price: VHB063 at a yield of 0.10",
    concept="val.cost_of_debt",
    feedback="Each remaining payment is discounted by (1 + y / f) raised to w + j - 1, where w is the fraction of "
    "the current period still to run. The last payment includes the 100 of principal.",
)
def dirty_063(s):
    _, c, f, settle, mat = bond("VHB063")
    s.expect_call("dirty_price", 0.10, c, f, settle, mat, returns=ref_dirty(0.10, c, f, settle, mat), rel=1e-9)


@check("A bond at par on a coupon date is worth 100 at its coupon rate", category="edge", concept="fin.bond_basics")
def par_on_coupon(s):
    s.expect_call("dirty_price", 0.08, 0.08, 2, "2026-03-01", "2030-03-01", returns=100.0, rel=1e-9)


@check(
    "yield_to_maturity: Yarrow's VHB063",
    concept="val.cost_of_debt",
    feedback="The yield is the rate at which your dirty price equals the clean price plus accrued interest. If the "
    "dirty-price check passes, look at the target: solving against the clean price alone gives a yield that is too "
    "high.",
)
def ytm_063(s):
    args = bond("VHB063")
    got = s.call("yield_to_maturity", *args)
    expect.close(got, ref_ytm(*args), kind="numerical", what=args_text("yield_to_maturity", *args))


@check(
    "yield_to_maturity: Yarrow's VHB064",
    concept="val.cost_of_debt",
    feedback="VHB064 pays its coupons on 1 January and 1 July, so on 30 October 2026 the previous coupon date is "
    "1 July 2026 and the next is 1 January 2027. Stepping back from maturity finds both without any special case.",
)
def ytm_064(s):
    args = bond("VHB064")
    got = s.call("yield_to_maturity", *args)
    expect.close(got, ref_ytm(*args), kind="numerical", what=args_text("yield_to_maturity", *args))


@check(
    "Priced at its own yield, a bond returns its dirty price",
    category="numerical",
    concept="val.cost_of_debt",
    feedback="Your three functions disagree with each other: the dirty price at the solved yield should equal "
    "the clean price plus your accrued interest.",
)
def round_trip(s):
    for bond_id in ["VHB051", "VHB057"]:
        clean, c, f, settle, mat = bond(bond_id)
        y = s.call("yield_to_maturity", clean, c, f, settle, mat)
        back = s.call("dirty_price", y, c, f, settle, mat)
        accrued = s.call("accrued_interest", c, f, settle, mat)
        expect.close(back, clean + accrued, rel=1e-8, what=f"dirty_price at the yield of {bond_id}")


@check(
    "Annual coupons: a euro bond",
    category="edge",
    concept="fin.bond_basics",
    feedback="With one coupon a year the step back from maturity is twelve months and the yield compounds once a "
    "year. Use `coupons_per_year` everywhere the frequency appears.",
)
def annual_coupons(s):
    args = bond("VHB013")
    got = s.call("yield_to_maturity", *args)
    expect.close(got, ref_ytm(*args), kind="numerical", what=args_text("yield_to_maturity", *args))


@check(
    "A price no yield in the range can produce raises ValueError",
    category="edge",
    concept="ds.scipy_optimize",
    feedback="Evaluate the pricing error at -0.5 and at 1.0 before calling brentq. If both have the same sign, no "
    "yield in the range fits, and the right answer is an error.",
)
def impossible(s):
    expect.raises(ValueError, s.fn("yield_to_maturity"), 10000.0, 0.105, 2, "2026-10-30", "2032-03-01",
                  what='yield_to_maturity(10000.0, 0.105, 2, "2026-10-30", "2032-03-01")')


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="val.cost_of_debt",
    feedback="Hidden cases include a long bond at a deep discount, a bond with a single payment left, and dates "
    "passed as Timestamps rather than strings. Convert the dates once with `pd.Timestamp`, and make sure a bond "
    "with one remaining payment still finds its previous coupon date.",
)
def hidden_bonds(s):
    clean, c, f, settle, mat = bond("VHB053")
    args = (clean, c, f, pd.Timestamp(settle), pd.Timestamp(mat))
    expect.close(s.call("yield_to_maturity", *args), ref_ytm(*args), kind="numerical", what="yield_to_maturity on a hidden bond")
    args = (99.9, 0.07, 2, "2026-11-20", "2027-01-15")
    expect.close(s.call("yield_to_maturity", *args), ref_ytm(*args), kind="numerical", what="yield_to_maturity on a hidden bond")

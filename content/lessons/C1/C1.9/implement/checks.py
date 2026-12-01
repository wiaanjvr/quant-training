from scipy.optimize import brentq

from qcheck import check, expect

FLOWS = [-2_500_000, -2_000_000, -1_700_000, -400_000, 800_000, 2_100_000, 1_500_000, 8_430_728]


def ref_npv(rate, flows):
    total, factor = 0.0, 1.0
    for flow in flows:
        total += flow / factor
        factor *= 1 + rate
    return total


def ref_irr(flows):
    return brentq(lambda r: ref_npv(r, flows), -0.99, 10.0, xtol=1e-14, rtol=1e-14)


def ref_year(nav, gross, mark, m=0.02, p=0.20):
    fee_m = nav * m
    before = nav + nav * gross - fee_m
    fee_p = p * (before - mark) if before > mark else 0.0
    end = before - fee_p
    return end, fee_m + fee_p, end if end > mark else mark


@check("NPV discounts each flow by its year", concept="fin.time_value",
       feedback="flows[t] arrives at the end of year t, so it is divided by (1 + rate) ** t: the first flow, at t = 0, is not discounted at all.")
def npv_values(s):
    s.expect_call("npv", 0.10, list(FLOWS), returns=ref_npv(0.10, FLOWS), tol=1e-6)
    s.expect_call("npv", 0.0, list(FLOWS), returns=float(sum(FLOWS)), tol=1e-6)


@check("Kingsbridge's IRR since 2018", concept="fin.private_market_returns",
       feedback="Bisection: if the NPV at the midpoint has the same sign as at the low end, the root is above the midpoint, so the midpoint becomes the new low end. Getting this backwards walks away from the root.")
def kingsbridge(s):
    expect.close(s.call("irr", list(FLOWS)), ref_irr(FLOWS), kind="numerical", what="irr(flows)")


@check("A fund that lost money has a negative IRR", concept="fin.private_market_returns")
def losing(s):
    flows = [-1_000_000, -500_000, 200_000, 300_000, 650_000]
    expect.close(s.call("irr", list(flows)), ref_irr(flows), kind="numerical", what="irr(a losing fund's flows)")


@check("The bracket and tolerance are parameters", category="edge", concept="py.default_args")
def bracket(s):
    flows = [-100.0, 30.0, 40.0, 50.0]
    got = s.call("irr", list(flows), low=0.0, high=1.0, tolerance=1e-12)
    expect.close(got, ref_irr(flows), kind="numerical", what="irr(flows, low=0.0, high=1.0, tolerance=1e-12)")


@check("No root in the bracket raises ValueError", category="edge", concept="fin.private_market_returns",
       feedback="If the NPVs at both ends have the same sign, bisection has nothing to find. Check before the loop and raise ValueError rather than return a number.")
def no_root(s):
    fn = s.fn("irr")
    for flows in ([-100.0, -50.0, -20.0], [100.0, 50.0]):
        try:
            result = fn(list(flows))
        except ValueError:
            continue
        except Exception as exc:
            expect.true(False, f"`irr({flows})` raised {type(exc).__name__}, not ValueError.")
        expect.true(False, f"`irr({flows})` returned {result!r}: these flows never change sign, so there is no IRR. Raise ValueError.")


@check("DPI, RVPI and TVPI", concept="fin.private_market_returns",
       feedback="Each multiple divides by the capital paid in: distributions for DPI, the NAV for RVPI, both for TVPI.")
def multiples(s):
    called = [2_500_000, 2_000_000, 2_000_000, 1_500_000, 1_000_000, 500_000, 0, 0]
    dist = [0, 0, 300_000, 1_100_000, 1_800_000, 2_600_000, 1_500_000, 3_200_000]
    got = s.call("multiples", list(called), list(dist), 5_230_728)
    paid, out = 9_500_000, 10_500_000
    expect.close(got["paid_in"], paid, kind="money", what="multiples(...)['paid_in']")
    expect.close(got["distributed"], out, kind="money", what="multiples(...)['distributed']")
    expect.close(got["dpi"], out / paid, kind="closed_form", what="multiples(...)['dpi']")
    expect.close(got["rvpi"], 5_230_728 / paid, kind="closed_form", what="multiples(...)['rvpi']")
    expect.close(got["tvpi"], (out + 5_230_728) / paid, kind="closed_form", what="multiples(...)['tvpi']")


@check("A good year above the mark", concept="fin.fees",
       feedback="Management fee on the starting NAV; then 20% of the value above the mark; the mark rises to the new NAV.")
def good_year(s):
    got = s.call("hedge_fund_year", 1_000_000.0, 0.12, 1_000_000.0)
    expect.true(isinstance(got, tuple) and len(got) == 3, f"`hedge_fund_year(...)` should return (nav_end, fees, new_mark); it returned {got!r}.")
    for value, want, name in zip(got, ref_year(1_000_000.0, 0.12, 1_000_000.0), ("nav_end", "fees", "new_mark")):
        expect.close(value, want, kind="money", what=name)


@check("Below the mark: no performance fee, and the mark stays", category="edge", concept="fin.fees",
       feedback="A year that ends below the high-water mark pays only the management fee, and the mark never moves down.")
def below_mark(s):
    got = s.call("hedge_fund_year", 950_400.0, 0.15, 1_080_000.0)
    for value, want, name in zip(got, ref_year(950_400.0, 0.15, 1_080_000.0), ("nav_end", "fees", "new_mark")):
        expect.close(value, want, kind="money", what=name)


@check("A recovery that crosses the mark pays only on the part above it", concept="fin.fees")
def crossing(s):
    got = s.call("hedge_fund_year", 900_000.0, 0.25, 1_050_000.0, management=0.015, performance=0.10)
    for value, want, name in zip(got, ref_year(900_000.0, 0.25, 1_050_000.0, 0.015, 0.10), ("nav_end", "fees", "new_mark")):
        expect.close(value, want, kind="money", what=name)

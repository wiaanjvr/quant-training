from statistics import NormalDist

from qcheck import check, expect

Z = NormalDist().inv_cdf


def reference(fee, te, power=0.8, level=0.05):
    return ((Z(1 - level / 2) + Z(power)) * te / fee) ** 2


@check("The three managers", concept="stat.power",
       feedback="Square the sum of the normal quantiles at 1 - level / 2 and at the power, times the tracking error over the fee.")
def three(s):
    for fee, te in ((0.005, 0.02), (0.01, 0.04), (0.02, 0.06)):
        expect.close(s.call("years_to_tell", fee, te), reference(fee, te), kind="numerical", what=f"years_to_tell({fee}, {te})")


@check("Other power and level", category="edge", concept="stat.power",
       feedback="Use the power and level you are given: 90% power at a 10% level uses the quantiles at 0.95 and 0.90.")
def other(s):
    expect.close(s.call("years_to_tell", 0.01, 0.03, 0.9, 0.10), reference(0.01, 0.03, 0.9, 0.10), kind="numerical", what="years_to_tell(0.01, 0.03, 0.9, 0.10)")


@check("Only the ratio of fee to tracking error matters", concept="stat.economic_significance",
       feedback="Doubling both the fee and the tracking error leaves the years unchanged; halving the fee alone quadruples them.")
def ratio(s):
    a, b, c = (s.call("years_to_tell", *args) for args in ((0.01, 0.04), (0.02, 0.08), (0.005, 0.04)))
    expect.close(a, b, rel=1e-9, what="years_to_tell(0.02, 0.08)")
    expect.close(c, 4 * a, rel=1e-9, what="years_to_tell(0.005, 0.04)")

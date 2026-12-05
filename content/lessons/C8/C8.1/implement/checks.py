import math

from scipy import stats

from qcheck import check, expect, short

Z = stats.norm.ppf


def ref_hurdle(m, alpha=0.05):
    return Z(1 - alpha / 2 / m)


def ref_months(ic, sd, alpha=0.05, power=0.8, m=1):
    return math.ceil(((ref_hurdle(m, alpha) + Z(power)) * sd / ic) ** 2)


def ref_detect(n, sd, alpha=0.05, power=0.8, m=1):
    return (ref_hurdle(m, alpha) + Z(power)) * sd / math.sqrt(n)


def whole(s, value, expected, what):
    expect.true(not isinstance(value, bool) and isinstance(value, (int, float)) or type(value).__name__.startswith("int"),
                f"`{what}` should be a whole number of months, but it is {short(value)}.")
    expect.true(float(value) == expected, f"`{what}` should be {expected}, but it gave {short(value)}. Round up: a "
                "fraction of a month still needs the whole month.")


@check("hurdle(1) is the ordinary two-sided 5% value", concept="qr.preregistration",
       feedback="One variation at 5%, two-sided: 2.5% in each tail, z = 1.96.")
def single(s):
    expect.close(s.call("hurdle", 1), Z(0.975), kind="closed_form", what="hurdle(1)")


@check("The hurdle rises with the variations the plan allows", concept="stat.multiple_testing",
       feedback="Bonferroni tests each of m variations at alpha / m, and two-sided splits that between the tails: "
       "z at 1 - alpha / (2m).")
def many(s):
    expect.close(s.call("hurdle", 10), ref_hurdle(10), kind="closed_form", what="hurdle(10)")
    expect.close(s.call("hurdle", 30), ref_hurdle(30), kind="closed_form", what="hurdle(30)")
    expect.close(s.call("hurdle", 4, alpha=0.01), ref_hurdle(4, 0.01), kind="closed_form", what="hurdle(4, alpha=0.01)")


@check("Months needed for one test", concept="stat.power",
       feedback="The true mean must sit (hurdle + z for the power) standard errors from zero; one standard error is "
       "ic_sd / sqrt(n). Solve for n and round up.")
def months_single(s):
    whole(s, s.call("required_months", 0.02, 0.05), ref_months(0.02, 0.05), "required_months(0.02, 0.05)")
    whole(s, s.call("required_months", 0.03, 0.06), ref_months(0.03, 0.06), "required_months(0.03, 0.06)")


@check("Months needed when the plan allows variations, or asks for more power", concept="qr.preregistration",
       feedback="The hurdle in the formula is the Bonferroni hurdle for the plan's variations, and z for the power "
       "comes from `power`, not a fixed 0.84.")
def months_many(s):
    whole(s, s.call("required_months", 0.02, 0.05, variations=10), ref_months(0.02, 0.05, m=10),
          "required_months(0.02, 0.05, variations=10)")
    whole(s, s.call("required_months", 0.02, 0.05, power=0.9), ref_months(0.02, 0.05, power=0.9),
          "required_months(0.02, 0.05, power=0.9)")


@check("The smallest detectable IC", concept="stat.power",
       feedback="(hurdle + z for the power) x ic_sd / sqrt(months), with the plan's hurdle.")
def detect(s):
    expect.close(s.call("detectable_ic", 65, 0.05), ref_detect(65, 0.05), kind="closed_form", what="detectable_ic(65, 0.05)")
    expect.close(s.call("detectable_ic", 65, 0.05, variations=10), ref_detect(65, 0.05, m=10), kind="closed_form",
                 what="detectable_ic(65, 0.05, variations=10)")


@check("alpha is an argument, not a constant", category="edge", concept="stat.null_alternative",
       feedback="Every function takes the overall level `alpha`; a plan at 1% has a higher hurdle and needs more months.")
def levels(s):
    whole(s, s.call("required_months", 0.02, 0.05, alpha=0.01), ref_months(0.02, 0.05, alpha=0.01),
          "required_months(0.02, 0.05, alpha=0.01)")
    expect.close(s.call("detectable_ic", 120, 0.04, alpha=0.10, power=0.5, variations=3),
                 ref_detect(120, 0.04, 0.10, 0.5, 3), kind="closed_form",
                 what="detectable_ic(120, 0.04, alpha=0.10, power=0.5, variations=3)")


@check("Impossible inputs raise ValueError", category="edge", concept="qr.research_hypothesis",
       feedback="A plan with no effect to find, no variation to try, or a power of 100% is not a plan: say so with "
       "ValueError rather than returning a number.")
def invalid(s):
    expect.raises(ValueError, s.fn("required_months"), 0.0, 0.05)
    expect.raises(ValueError, s.fn("required_months"), 0.02, -0.05)
    expect.raises(ValueError, s.fn("required_months"), 0.02, 0.05, power=1.0)
    expect.raises(ValueError, s.fn("detectable_ic"), 0, 0.05)
    expect.raises(ValueError, s.fn("hurdle"), 0)
    expect.raises(ValueError, s.fn("hurdle"), 5, alpha=1.5)


@check("The plan's three numbers are printed", concept="qr.preregistration",
       feedback="Print the hurdle for ten variations, the months needed for an IC of 0.02 and the smallest detectable "
       "IC in 65 months, all for ten variations and an IC standard deviation of 0.05.")
def printed(s):
    out = s.stdout
    expect.true(f"{ref_hurdle(10):.2f}" in out or f"{ref_hurdle(10):.3f}" in out, "The output should state the hurdle for ten variations, about 2.81.")
    expect.true(str(ref_months(0.02, 0.05, m=10)) in out, f"The output should state the months needed, {ref_months(0.02, 0.05, m=10)}.")
    expect.true(f"{ref_detect(65, 0.05, m=10):.4f}" in out or f"{ref_detect(65, 0.05, m=10):.3f}" in out,
                "The output should state the smallest detectable IC, about 0.0226.")

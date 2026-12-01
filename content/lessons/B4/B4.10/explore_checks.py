from qcheck import check, expect


@check("p_without computed")
def e1(s):
    value = float(s.var("p_without"))
    expect.true(0.79 < value < 0.85, "p_without should be the permutation p-value for FY2023 without ARDM.")


@check("p_median computed")
def e2(s):
    value = float(s.var("p_median"))
    expect.true(0.52 < value < 0.60, "p_median should be the permutation p-value for FY2023's difference in medians.")


@check("p_stratified computed")
def e3(s):
    value = float(s.var("p_stratified"))
    expect.true(0.08 < value < 0.14, "p_stratified should shuffle FY2024's labels within each sector only.")


@check("p_flip computed")
def e4(s):
    value = float(s.var("p_flip"))
    expect.true(0.76 < value < 0.84, "p_flip should be the sign-flip p-value for Halberd's mean monthly active return.")

from qcheck import check, expect


@check("share_with_discovery is about 0.87")
def e1(s):
    value = s.var("share_with_discovery")
    expect.true(isinstance(value, float) and 0.84 < value < 0.90,
                "share_with_discovery should be the share of families with at least one p-value below 0.05.")


@check("bonferroni_hits counted")
def e2(s):
    expect.true(int(s.var("bonferroni_hits")) == 0, "bonferroni_hits should count research's rules with p <= 0.05 / 40.")


@check("power_36 is about 0.13")
def e3(s):
    value = s.var("power_36")
    expect.true(isinstance(value, float) and 0.10 < value < 0.17, "power_36 should be the share of edge records with p below 0.05.")


@check("power_long at 377 months is about 0.80")
def e4(s):
    expect.true(s.var("months") == 377, "Set months = 377.")
    value = s.var("power_long")
    expect.true(isinstance(value, float) and 0.76 < value < 0.84, "power_long should be the share of 377-month records with p below 0.05.")

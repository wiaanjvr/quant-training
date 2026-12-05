from qcheck import check, expect


@check("A slower desk")
def e1(s):
    expect.true(abs(float(s.var("participation")) - 0.10) < 1e-12, "Set participation = 0.10 and run again.")


@check("The crisis")
def e2(s):
    expect.true(s.var("market") == "crisis", 'Set market = "crisis" and run again.')


@check("A staged sale")
def e3(s):
    expect.true(int(s.var("sell_bmh")) == 2_000_000, "Set sell_bmh = 2_000_000 and run again.")


@check("Beaumont Hotels alone, by the closed form")
def e4(s):
    expect.true(abs(float(s.var("bmh_alone")) - 71_705_721) < 2_000,
                "bmh_alone should be Beaumont Hotels' own market part, z x daily volatility x value x "
                "sqrt((d + 1)(2d + 1) / (6d)), at today's 116 days and 20% participation.")

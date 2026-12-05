from qcheck import check, expect


@check("recovery lowered to 20%")
def e1(s):
    expect.close(s.var("recovery"), 0.20, tol=1e-12, what="recovery")


@check("bond switched to Yarrow Provisions")
def e2(s):
    expect.true(s.var("bond_id") == "VHB063", 'Set bond_id = "VHB063" and run again.')


@check("pd_10y computed")
def e3(s):
    expect.close(s.var("pd_10y"), 0.39521, tol=2e-4, what="pd_10y")


@check("spread_dv01 computed")
def e4(s):
    expect.close(s.var("spread_dv01"), 528.31, tol=0.5, what="spread_dv01")

from qcheck import check, expect


@check("SGBE nudged down one standard error")
def e1(s):
    nudge = dict(s.var("nudge"))
    expect.true(nudge == {"SGBE": -1}, 'Set nudge = {"SGBE": -1}.')


@check("MWEF added to the funds")
def e2(s):
    expect.true("MWEF" in list(s.var("funds")), 'Add "MWEF" to the list of funds.')


@check("Capped at 60%, no short positions")
def e3(s):
    expect.true(s.var("cap") == 0.6, "Set cap = 0.6.")


@check("mwei_se computed")
def e4(s):
    expect.close(s.var("mwei_se"), 0.094177, tol=2e-4, what="mwei_se")

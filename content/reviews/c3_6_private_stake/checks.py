from qcheck import check, expect


@check("The Farringtons' 18% of Kilnsey is about EUR 8.39m", concept="val.ev_bridge",
       feedback="A cash-free, debt-free price is an enterprise value. Take off the borrowings and the lease "
       "liabilities, add the cash, and only then apply the family's stake.")
def farrington(s):
    actual = s.call("family_proceeds", 62.0, 14.5, 3.2, 4.1, 0.18)
    expect.close(actual, (62.0 - 14.5 - 4.1 + 3.2) * 0.18, rel=1e-9, what="family_proceeds(62.0, 14.5, 3.2, 4.1, 0.18)")


@check("Cash goes to the sellers; borrowings and leases come off", concept="val.ev_bridge")
def signs(s):
    expect.close(s.call("family_proceeds", 100.0, 0.0, 10.0, 0.0, 1.0), 110.0, rel=1e-9, what="family_proceeds(100.0, 0.0, 10.0, 0.0, 1.0)")
    expect.close(s.call("family_proceeds", 100.0, 10.0, 0.0, 0.0, 1.0), 90.0, rel=1e-9, what="family_proceeds(100.0, 10.0, 0.0, 0.0, 1.0)")
    expect.close(s.call("family_proceeds", 100.0, 0.0, 0.0, 10.0, 1.0), 90.0, rel=1e-9, what="family_proceeds(100.0, 0.0, 0.0, 10.0, 1.0)")


@check("The stake is a decimal share of the equity", concept="val.ev_bridge")
def stake(s):
    expect.close(s.call("family_proceeds", 40.0, 8.0, 2.0, 0.0, 0.25), 8.5, rel=1e-9, what="family_proceeds(40.0, 8.0, 2.0, 0.0, 0.25)")


@check("Debts larger than the price leave the shareholders with nothing, not less", category="edge",
       concept="val.ev_bridge",
       feedback="Limited liability: a shareholder's loss stops at the value of the shares. Floor the equity "
       "at zero before applying the stake.")
def underwater(s):
    s.expect_call("family_proceeds", 20.0, 30.0, 1.0, 2.0, 0.18, returns=0.0, tol=1e-12)

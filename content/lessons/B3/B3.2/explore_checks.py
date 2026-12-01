import numpy as np

from qcheck import check, expect


@check("p_equity_given_bond: the reverse condition")
def e1(s):
    expect.close(s.var("p_equity_given_bond"), 126 / 365, tol=1e-9, what="p_equity_given_bond")


@check("threshold lowered to -2%")
def e2(s):
    expect.true(s.var("threshold") <= -0.02 + 1e-12, "set threshold to -0.02")


@check("lift: the conditional over the unconditional")
def e3(s):
    expected = s.var("p_bond_given_equity") / s.var("p_bond")
    expect.close(s.var("lift"), expected, rel=1e-9, what="lift")


@check("p_wrh_given_fel: two shares falling together")
def e4(s):
    expect.close(s.var("p_wrh_given_fel"), 17 / 41, tol=1e-9, what="p_wrh_given_fel")

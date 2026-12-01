import numpy as np

from qcheck import check, expect


@check("A discount rate of 0.10 added to the grid")
def e1(s):
    waccs = np.asarray(s.var("waccs"), dtype=float)
    expect.true(np.isclose(waccs, 0.10).any(), "waccs should include 0.10")
    expect.true(np.isclose(np.asarray(s.var("grid").index, dtype=float), 0.10).any(), "the grid should have a row for 0.10")


@check("cells_below_price counts the losing cells")
def e2(s):
    grid = s.var("grid")
    expected = int((grid.to_numpy() < s.var("price")).sum())
    expect.equal(int(s.var("cells_below_price")), expected, what="cells_below_price")


@check("A terminal growth equal to a discount rate gives a missing cell")
def e3(s):
    growths = np.asarray(s.var("terminal_growths"), dtype=float)
    expect.true(np.isclose(growths, 0.085).any(), "terminal_growths should include 0.085")
    expect.true(bool(s.var("grid").isna().to_numpy().any()), "the grid should now contain NaN")

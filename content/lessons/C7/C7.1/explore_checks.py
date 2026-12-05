from qcheck import check, expect


@check("settle moved to the next business day")
def e1(s):
    expect.true(s.var("settle") == "2026-11-02", 'Set settle = "2026-11-02" and run again.')


@check("Newton started far from the answer")
def e2(s):
    expect.true(s.error is not None and s.error.get("type") == "ValueError" and "0.3" in s.source,
                "Call newton_yield for VHB021 with start=0.30 and let it run.")


@check("negative_yield computed")
def e3(s):
    expect.close(s.var("negative_yield"), -0.0073153182, tol=1e-7, what="negative_yield")


@check("accrued_30_360 computed")
def e4(s):
    expect.close(s.var("accrued_30_360"), 2.4375 * 179 / 180, tol=1e-6, what="accrued_30_360")

from qcheck import check, expect


@check("one month's contango")
def e1(s):
    expect.close(s.var("contango"), 47.06 / 45.96 - 1, tol=1e-12, what="contango")


@check("a year of rolling with spot unchanged")
def e2(s):
    expect.close(s.var("flat_year"), (45.96 / 47.06) ** 12 - 1, tol=1e-9, what="flat_year")


@check("a call's profit table")
def e3(s):
    want = [max(x - 50.0, 0.0) - 2.0 for x in (40.0, 45.0, 50.0, 55.0, 60.0)]
    expect.seq_close(list(s.var("table")), want, tol=1e-12, what="table")


@check("a physical ETC against spot")
def e4(s):
    expect.close(s.var("kgld_gap"), (36.3130 / 32.6871 - 1) - (1827.42 / 1640.70 - 1), tol=1e-12, what="kgld_gap")

from qcheck import check, expect


@check("Only the last year")
def e1(s):
    expect.true(str(s.var("window_start")) == "2025-10-31" and s.var("frequency") == "daily",
                'Set window_start = "2025-10-31", with frequency = "daily".')
    expect.close(s.var("vol"), 0.169111, tol=1e-4, what="vol")


@check("Monthly returns")
def e2(s):
    expect.true(s.var("frequency") == "monthly" and str(s.var("window_start")) == "2023-11-01",
                'Set frequency = "monthly", with the full window.')


@check("stress_corr computed")
def e3(s):
    expect.close(s.var("stress_corr"), 0.420622, tol=1e-4, what="stress_corr")


@check("sum_of_vols computed")
def e4(s):
    expect.close(s.var("sum_of_vols"), 0.284165, tol=1e-4, what="sum_of_vols")

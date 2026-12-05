from qcheck import check, expect


@check("Top-ups moved to after the bad years")
def e1(s):
    purchases = {str(k)[:10]: float(v) for k, v in dict(s.var("purchases")).items()}
    expect.true(purchases == {"2020-12-31": 1_000_000.0, "2022-12-30": 750_000.0, "2024-12-31": 750_000.0},
                "Set purchases to GBP 1,000,000 on 2020-12-31 and GBP 750,000 on 2022-12-30 and on 2024-12-31.")
    expect.close(s.var("client_mwr"), 0.101514, tol=1e-5, what="client_mwr")


@check("drag_rule computed")
def e2(s):
    expect.close(s.var("drag_rule"), 0.018775, tol=1e-6, what="drag_rule")


@check("Everything invested at the start")
def e3(s):
    purchases = {str(k)[:10]: float(v) for k, v in dict(s.var("purchases")).items()}
    expect.true(purchases == {"2020-12-31": 2_500_000.0}, "Set purchases to GBP 2,500,000 on 2020-12-31 only.")
    expect.close(s.var("client_mwr"), 0.085467, tol=1e-5, what="client_mwr")


@check("log_sum computed")
def e4(s):
    expect.close(s.var("log_sum"), 0.410278, tol=1e-5, what="log_sum")

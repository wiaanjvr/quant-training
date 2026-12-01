from qcheck import check, expect


def reference(cash, rec, rev, growth, margin, capex, dso):
    out = []
    for g in growth:
        rev *= 1 + g
        new = rev * dso / 365
        cash = cash + rev * margin - (new - rec) - capex
        rec = new
        out.append(cash)
    return out


@check("The family business: growth ties cash up in receivables", concept="fin.three_statement_model",
       feedback="Operating cash flow is EBITDA minus the increase in receivables, and receivables follow each year's "
       "revenue at the given days.")
def family(s):
    args = (4.0, 14.79, 60.0, [0.25, 0.25, 0.25], 0.08, 3.0, 90.0)
    expect.seq_close(s.call("cash_forecast", *args), reference(*args), tol=1e-9, what="cash_forecast(...)")


@check("No growth and receivables already in line: cash moves by EBITDA minus capex", category="edge",
       concept="fin.three_statement_model",
       feedback="When revenue and days are unchanged, receivables do not move, so all of EBITDA turns into cash.")
def steady(s):
    args = (10.0, 100.0 * 50.0 / 365.0, 100.0, [0.0, 0.0], 0.10, 3.0, 50.0)
    expect.seq_close(s.call("cash_forecast", *args), [17.0, 24.0], tol=1e-9, what="cash_forecast(10.0, ..., [0.0, 0.0], ...)")


@check("A shrinking business releases cash", concept="fin.three_statement_model",
       feedback="When revenue falls, receivables fall too, and the decrease is cash collected: it adds to operating "
       "cash flow.")
def shrinking(s):
    args = (2.0, 20.0, 100.0, [-0.10, -0.10], 0.05, 1.0, 73.0)
    expect.seq_close(s.call("cash_forecast", *args), reference(*args), tol=1e-9, what="cash_forecast(...) with falling revenue")

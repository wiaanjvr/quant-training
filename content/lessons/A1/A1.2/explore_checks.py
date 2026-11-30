from qcheck import check, expect


@check("strip() removes tabs and newlines")
def e1(s):
    raw = s.var("raw_ticker")
    expect.true(
        isinstance(raw, str) and ("\t" in raw or "\n" in raw),
        "raw_ticker should contain a tab or a newline",
    )
    expect.equal(s.var("clean"), "ORB.N", what="clean")


@check("the commas are removed before float()")
def e2(s):
    expect.close(s.var("as_number"), 1250000.5, tol=1e-6, what="as_number")


@check("formatting loses information")
def e3(s):
    shown = s.var("shown")
    recovered = s.var("recovered")
    original = s.var("period_return")
    expect.true(isinstance(shown, str) and "%" in shown, "shown should be the formatted text")
    expect.true(isinstance(recovered, float), "recovered should be a number again")
    expect.true(1e-9 < abs(recovered - original) < 0.01, "recovered should differ slightly from period_return")

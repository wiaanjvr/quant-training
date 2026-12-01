from qcheck import check, expect


@check("T+1 from a Friday")
def e1(s):
    expect.equal(s.var("settles"), "2026-11-23", what="settles")


@check("a stop triggered in a gap")
def e2(s):
    expect.close(s.var("stop_price"), 52.0, tol=1e-9, what="stop_price")
    expect.equal(tuple(s.var("fill")), ("2026-11-23", 47.80), what="fill")


@check("a date that cannot exist")
def e3(s):
    expect.true(s.error is not None and s.error["type"] == "ValueError", "Run the playground with a trade date that does not exist, so that `date.fromisoformat` raises `ValueError`.")
    expect.true("2026-11-31" in s.source, "Use the date `\"2026-11-31\"`.")

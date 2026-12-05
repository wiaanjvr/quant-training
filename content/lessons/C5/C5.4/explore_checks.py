from qcheck import check, expect


@check("A lower beta floor")
def e1(s):
    m = dict(s.var("mandate"))
    expect.true(tuple(m.get("beta", (0, 0)))[0] <= 0.9285 and list(m.get("exclude", [])) == ["AVP", "CDG"],
                'Set mandate["beta"] = (0.92, 1.05), keeping the exclusion.')


@check("No exclusion")
def e2(s):
    m = dict(s.var("mandate"))
    expect.true(list(m.get("exclude", ["x"])) == [] and tuple(m.get("beta", (0, 0)))[0] == 0.95,
                'Set mandate["exclude"] = [] with the floor at 0.95.')


@check("A 10% position cap")
def e3(s):
    m = dict(s.var("mandate"))
    expect.true(m.get("max_position") == 0.10 and list(m.get("exclude", [])) == ["AVP", "CDG"],
                'Set mandate["max_position"] = 0.10 with the original exclusion.')


@check("The highest attainable beta")
def e4(s):
    expect.close(float(s.var("max_beta")), 0.9285, tol=1e-4, what="max_beta")

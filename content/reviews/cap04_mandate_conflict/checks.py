from qcheck import check, expect


@check("Allowed capacity can meet the budget", concept="opt.mandate_constraints",
       feedback="Count each non-excluded asset at the common cap. Enough capacity is feasible.")
def feasible(s):
    got = s.call("conflict_status", ["A", "B", "C", "D"], {"exclude": ["A"], "max_position": .34})
    expect.equal(got, "feasible", what="a feasible four-asset mandate")


@check("Too few allowed assets is infeasible", concept="opt.infeasibility",
       feedback="The excluded holdings have zero capacity. If the remaining caps total below 1, return infeasible.")
def infeasible(s):
    got = s.call("conflict_status", ["A", "B", "C", "D"], {"exclude": ["A", "B"], "max_position": .30})
    expect.equal(got, "infeasible", what="an infeasible exclusion and cap combination")


@check("Boundary capacity is feasible", category="numerical", concept="opt.linear_constraints",
       feedback="A total capacity exactly equal to one meets the budget when every allowed asset is at its inclusive cap.")
def boundary(s):
    got = s.call("conflict_status", ["A", "B", "C", "D", "E"], {"exclude": ["A"], "max_position": .25})
    expect.equal(got, "feasible", what="an exact capacity boundary")


@check("Missing exclusions mean none are excluded", category="edge", concept="opt.mandate_constraints",
       feedback="Treat a missing exclude key as an empty list, not an error or a universal exclusion.")
def no_exclusions(s):
    got = s.call("conflict_status", ["A", "B"], {"max_position": .5})
    expect.equal(got, "feasible", what="a mandate without exclusions")

from qcheck import check, expect

RATES = {"HNW": 0.15, "UHNW": 0.40}


@check("Overall rate for last year's mix and a 60/40 mix", concept="prob.total_probability",
       feedback="Weight each segment's rate by that segment's share of clients and add them up. A plain average of "
       "the two rates pretends the segments are the same size.")
def overall(s):
    expect.close(s.call("overall_rate", RATES, {"HNW": 0.7, "UHNW": 0.3}), 0.225, kind="closed_form",
                 what='overall_rate(RATES, {"HNW": 0.7, "UHNW": 0.3})')
    expect.close(s.call("overall_rate", RATES, {"HNW": 0.6, "UHNW": 0.4}), 0.25, kind="closed_form",
                 what='overall_rate(RATES, {"HNW": 0.6, "UHNW": 0.4})')
    three = {"HNW": 0.1, "UHNW": 0.3, "Foundation": 0.05}
    expect.close(s.call("overall_rate", three, {"HNW": 0.5, "UHNW": 0.25, "Foundation": 0.25}), 0.1375,
                 kind="closed_form", what="overall_rate with three segments")


@check("Of the requests, the share from UHNW clients", concept="prob.conditional",
       feedback="This is P(UHNW | asked), not P(asked | UHNW): the share of all clients who are UHNW and ask, divided "
       "by the share of all clients who ask.")
def share(s):
    mix = {"HNW": 0.7, "UHNW": 0.3}
    expect.close(s.call("share_of_requests", RATES, mix, "UHNW"), 0.12 / 0.225, kind="closed_form",
                 what='share_of_requests(RATES, MIX, "UHNW")')
    expect.close(s.call("share_of_requests", RATES, mix, "HNW"), 0.105 / 0.225, kind="closed_form",
                 what='share_of_requests(RATES, MIX, "HNW")')


@check("A mix that does not add up to 1 raises ValueError", category="edge", concept="prob.total_probability",
       feedback="The segments must cover every client exactly once, so their shares add up to 1. Anything else is "
       "not a partition, and the law of total probability does not apply.")
def bad_mix(s):
    expect.raises(ValueError, s.fn("overall_rate"), RATES, {"HNW": 0.7, "UHNW": 0.2},
                  what='overall_rate(RATES, {"HNW": 0.7, "UHNW": 0.2})')

from qcheck import check, expect


def reference(rate, y_from, f_from, y_to, f_to):
    g_from = 1.0
    for _ in range(f_from):
        g_from *= 1 + y_from / f_from
    g_to = 1.0
    for _ in range(f_to):
        g_to *= 1 + y_to / f_to
    return (1 + rate) * g_to / g_from - 1


@check(
    "Ashcombe: 8.55% in euros, in sterling",
    concept="val.currency_consistency",
    feedback="Convert each quoted yield with its own coupon frequency first: the euro yield compounds once a year, "
    "sterling's twice. Then swap the risk-free rates by multiplying and dividing growth factors.",
)
def ashcombe(s):
    s.expect_call("rate_for_currency", 0.0855, 0.03176, 1, 0.03621, 2,
                  returns=reference(0.0855, 0.03176, 1, 0.03621, 2), rel=1e-12)


@check("The same currency leaves the rate unchanged", category="edge", concept="val.currency_consistency")
def same_currency(s):
    s.expect_call("rate_for_currency", 0.12197, 0.09186, 2, 0.09186, 2, returns=0.12197, rel=1e-12)


@check(
    "Rand to dollars",
    concept="val.cost_of_equity",
    feedback="A rand rate converted to dollars falls by roughly the gap between the two risk-free rates, but the "
    "conversion multiplies growth factors; subtracting the gap is only an approximation.",
)
def rand_to_dollars(s):
    s.expect_call("rate_for_currency", 0.15897, 0.09186, 2, 0.04054, 2,
                  returns=reference(0.15897, 0.09186, 2, 0.04054, 2), rel=1e-12)

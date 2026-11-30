from qcheck import check, expect

RUNNING_PEAK = (
    "Each value is compared with the highest value reached up to that point. A low that comes before "
    "the high is not a fall from it, and the first value is only the reference until something exceeds it."
)


@check("A fall from 120 to 90 is a drawdown of -0.25", concept="fin.drawdown")
def peak_to_trough(s):
    s.expect_call("max_drawdown", [100.0, 120.0, 90.0, 110.0, 99.0], returns=-0.25)


@check(
    "The peak is the highest value so far, not the overall maximum",
    concept="fin.drawdown",
    feedback=RUNNING_PEAK,
)
def low_before_high(s):
    s.expect_call("max_drawdown", [100.0, 80.0, 150.0, 135.0], returns=-0.2)


@check("A portfolio that never fell has a maximum drawdown of 0.0", category="edge", concept="fin.drawdown")
def never_fell(s):
    s.expect_call("max_drawdown", [100.0, 105.0, 105.0, 130.0], returns=0.0)


@check("current_drawdown measures the latest value against the highest so far", concept="py.accumulators", feedback=RUNNING_PEAK)
def current(s):
    s.expect_call("current_drawdown", [100.0, 120.0, 90.0, 108.0], returns=-0.1)


@check("At a new high the current drawdown is 0.0", category="edge", concept="fin.drawdown")
def at_new_high(s):
    s.expect_call("current_drawdown", [100.0, 90.0, 95.0, 140.0], returns=0.0)


@check(
    "A single valuation has no drawdown",
    category="edge",
    concept="py.accumulators",
    feedback="With one value the running peak is that value, so both drawdowns are 0.0. Check the "
    "starting values of your accumulators.",
)
def single_value(s):
    s.expect_call("max_drawdown", [250_000.0], returns=0.0)
    s.expect_call("current_drawdown", [250_000.0], returns=0.0)

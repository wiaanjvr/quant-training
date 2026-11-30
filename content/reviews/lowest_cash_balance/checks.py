from qcheck import check, expect

RUNNING = (
    "Carry the running balance through the loop, and separately remember the lowest value it has taken. "
    "The answer is neither the largest withdrawal nor the closing balance."
)


@check("The lowest point of a month with deposits and withdrawals", concept="py.accumulators", feedback=RUNNING)
def dips_and_recovers(s):
    s.expect_call("lowest_balance", 1000.0, [-400.0, 250.0, -700.0, 900.0], returns=150.0)


@check(
    "The opening balance counts",
    category="edge",
    concept="py.accumulators",
    feedback="If the account only ever rises, its lowest point was where it started. Think about the "
    "starting value of your accumulator. " + RUNNING,
)
def opening_is_lowest(s):
    s.expect_call("lowest_balance", 100.0, [50.0, -30.0, 400.0], returns=100.0)


@check("With no flows the lowest balance is the opening balance", category="edge", concept="py.accumulators")
def no_flows(s):
    s.expect_call("lowest_balance", 2500.0, [], returns=2500.0)
    result = s.call("first_overdrawn_day", 2500.0, [])
    expect.true(result is None, f"`first_overdrawn_day(2500.0, [])` should be None, but it gave {result!r}.")


@check("The lowest balance can be negative", concept="py.accumulators", feedback=RUNNING)
def goes_negative(s):
    s.expect_call("lowest_balance", 500.0, [-200.0, -400.0, 300.0, -900.0], returns=-700.0)


@check(
    "first_overdrawn_day counts days from 1",
    concept="py.accumulators",
    feedback="The first flow is day 1. Return as soon as the running balance is below zero: later days "
    "do not matter.",
)
def overdrawn_day(s):
    s.expect_call("first_overdrawn_day", 500.0, [-200.0, -400.0, 300.0, -900.0], returns=2)


@check(
    "A balance of exactly zero is not overdrawn, and an account that stays in credit gives None",
    category="edge",
    concept="py.accumulators",
)
def zero_and_never(s):
    s.expect_call("first_overdrawn_day", 100.0, [-100.0, -1.0], returns=2)
    result = s.call("first_overdrawn_day", 100.0, [-100.0, 40.0, -40.0])
    expect.true(result is None, f"`first_overdrawn_day(100.0, [-100.0, 40.0, -40.0])` should be None, but it gave {result!r}.")

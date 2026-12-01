import math

import numpy as np
from scipy.integrate import quad

from qcheck import CheckFailed, check, expect, short


def ref_stream(amount, growth, years, r):
    return quad(lambda s: amount * math.exp(growth * s) * math.exp(-math.log1p(r) * s), 0, years, epsabs=1e-10, epsrel=1e-13)[0]


def ref_commitments(r):
    return [(3, 600_000.0), (6, 400_000.0), (10, ref_stream(40_000.0, 0.025, 15, r))]


def ref_constraints(r, comm, n):
    A = np.array([[(1 + r) ** -t if t <= date else 0.0 for t in range(n)] for date, _ in comm])
    b = np.cumsum([amount * (1 + r) ** -date for date, amount in comm])
    return A, b


def correct(contributions, r, comm):
    due = dict(comm)
    balance, out = 0.0, []
    for t in range(max(due) + 1):
        balance += contributions[t] if t < len(contributions) else 0.0
        if t in due:
            balance -= due[t]
            out.append(balance)
        balance *= 1 + r
    return np.array(out)


def pays_first(contributions, r, comm):
    """Faulty: on a shared date the commitment is paid before that date's contribution arrives."""
    due = dict(comm)
    balance, out = 0.0, []
    for t in range(max(due) + 1):
        if t in due:
            balance -= due[t]
            out.append(balance)
        balance += contributions[t] if t < len(contributions) else 0.0
        balance *= 1 + r
    return np.array(out)


def simple_interest(contributions, r, comm):
    """Faulty: interest is earned on the net money paid in, never on earlier interest."""
    due = dict(comm)
    principal, interest, out = 0.0, 0.0, []
    for t in range(max(due) + 1):
        principal += contributions[t] if t < len(contributions) else 0.0
        if t in due:
            principal -= due[t]
            out.append(principal + interest)
        interest += r * principal
    return np.array(out)


def forgets_payments(contributions, r, comm):
    """Faulty: each balance subtracts only its own commitment, as if earlier ones had never been paid."""
    due = dict(comm)
    balance, out = 0.0, []
    for t in range(max(due) + 1):
        balance += contributions[t] if t < len(contributions) else 0.0
        if t in due:
            out.append(balance - due[t])
        balance *= 1 + r
    return np.array(out)


PLAN = np.array([0.0, 177_514.79, 200_000.0, 200_000.0, 0.0, 192_307.69, 200_000.0, 103_127.38, 200_000.0, 200_000.0])


@check(
    "stream_value: the income, against numerical integration",
    concept="calc.numerical_integration",
    feedback="Integrate amount e^(growth s) e^(-ln(1 + r) s) from 0 to years. The integrand is a single exponential, so "
    "the integral has a closed form; `quad` should agree with it to many digits.",
)
def stream(s):
    for args in ((40_000.0, 0.025, 15, 0.04), (40_000.0, 0.025, 15, 0.03), (25_000.0, 0.0, 20, 0.05), (10_000.0, 0.06, 8, 0.02)):
        expect.close(s.call("stream_value", *args), ref_stream(*args), kind="numerical", what=f"stream_value{args}")


@check(
    "commitments: the three promises in date order",
    concept="calc.exp_log",
    feedback="A list of (time, amount) tuples: (3, 600000), (6, 400000) and (10, the income's value at its start). The "
    "income's value depends on r through its discount rate, ln(1 + r).",
)
def promises(s):
    for r in (0.04, 0.03):
        got = s.call("commitments", r)
        want = ref_commitments(r)
        expect.true(isinstance(got, list) and len(got) == 3, f"`commitments({r})` should be a list of three (time, amount) tuples, but it is {short(got)}.")
        for (t, a), (wt, wa) in zip(got, want):
            expect.equal(t, wt, what=f"the date of a commitment in commitments({r})")
            expect.close(a, wa, kind="numerical", what=f"the amount due at t = {wt} in commitments({r})")


@check(
    "funding_constraints: A and b in today's money",
    concept="fin.compounding",
    feedback="Row j of A holds (1 + r)^(-t) for every contribution date t up to commitment j's date, and zero after it; "
    "b[j] is the present value at r of commitments 1 to j together.",
)
def constraints(s):
    comm = ref_commitments(0.04)
    got = s.call("funding_constraints", 0.04, comm, 10)
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`funding_constraints` should return (A, b), but it returned {short(got)}.")
    A, b = (np.asarray(x, dtype=float) for x in got)
    wa, wb = ref_constraints(0.04, comm, 10)
    expect.true(A.shape == (3, 10) and b.shape == (3,), f"A should have shape (3, 10) and b shape (3,), but they are {A.shape} and {b.shape}.")
    for index in np.ndindex(3, 10):
        expect.close(float(A[index]), float(wa[index]), kind="closed_form", tol=1e-12, what=f"A{list(index)}")
    for j in range(3):
        expect.close(float(b[j]), float(wb[j]), kind="numerical", what=f"b[{j}]")


@check(
    "fund_balances: the briefing's timing",
    concept="fin.compounding",
    feedback="Year by year: add that date's contribution, then pay any commitment due and record the balance, then grow "
    "the balance by 1 + r. Balances are recorded just after each payment, in date order.",
)
def balances(s):
    comm = ref_commitments(0.04)
    for plan in (PLAN, np.full(10, 150_000.0)):
        got = s.call("fund_balances", plan.copy(), 0.04, comm)
        want = correct(plan, 0.04, comm)
        expect.true(isinstance(got, np.ndarray) and got.shape == (3,), f"`fund_balances` should return an array of three balances, but it returned {short(got)}.")
        for j in range(3):
            expect.close(float(got[j]), float(want[j]), kind="numerical", tol=1e-6, what=f"fund_balances(plan, 0.04, commitments)[{j}]")


@check(
    "The constraints and the balances agree",
    category="numerical",
    concept="calc.exp_log",
    feedback="Row j of A @ c - b is the balance after commitment j, discounted from its date to today. If (A @ c - b)[j] "
    "times (1 + r)^tau_j differs from your balance j, one of the two functions breaks the briefing's rules.",
)
def agree(s):
    comm = ref_commitments(0.04)
    A, b = (np.asarray(x, dtype=float) for x in s.call("funding_constraints", 0.04, comm, 10))
    bal = s.call("fund_balances", PLAN.copy(), 0.04, comm)
    for j, (date, _) in enumerate(comm):
        expect.close(float((A @ PLAN - b)[j] * 1.04**date), float(bal[j]), kind="numerical", tol=1e-6,
                     what=f"(A @ c - b)[{j}] x 1.04^{date} against fund_balances(c, ...)[{j}]")


@check(
    "Your tests pass on a correct fund_balances",
    concept="se.unit_tests",
    feedback="Each `test_` function should call `fund_balances` on a small case and assert a value you worked out by hand. "
    "A test that fails on correct code asserts something the briefing does not say.",
)
def tests_sound(s):
    results = s.run_tests({"fund_balances": correct})
    expect.true(len(results) >= 3, f"I found {len(results)} test function(s); the brief asks for at least three.")
    failed = [(name, message) for name, ok, message in results if not ok]
    if failed:
        raise CheckFailed(f"`{failed[0][0]}` fails on a correct fund_balances ({failed[0][1][:300]}).")


def caught(s, faulty):
    sound = {name for name, ok, _ in s.run_tests({"fund_balances": correct}) if ok}
    return bool(sound) and any(name in sound and not ok for name, ok, _ in s.run_tests({"fund_balances": faulty}))


@check(
    "Your tests catch a payment made before the day's contribution",
    concept="se.unit_tests",
    feedback="Write a case where a contribution and a commitment fall on the same date, and the answer depends on which "
    "comes first. The briefing says the contribution arrives first.",
)
def catch_timing(s):
    expect.true(caught(s, pays_first), "Your tests all pass on a version that pays the commitment before the same day's contribution.")


@check(
    "Your tests catch simple interest",
    concept="se.unit_tests",
    feedback="Leave money in for at least two years at a rate you can compound by hand (10% turns 100 into 121, not 120). "
    "Only then does interest on interest show.",
)
def catch_simple(s):
    expect.true(caught(s, simple_interest), "Your tests all pass on a version that earns simple interest.")


@check(
    "Your tests catch a fund that forgets earlier payments",
    concept="se.unit_tests",
    feedback="Use two commitments and check the second balance: it must be lower by the first payment (and its lost growth).",
)
def catch_forgets(s):
    expect.true(caught(s, forgets_payments), "Your tests all pass on a version whose balances forget the commitments already paid.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="calc.limits",
    feedback="A hidden case has an income growing exactly as fast as the discount rate, so the exponent is zero. The "
    "closed form then divides zero by zero; its limit, which the integral gives directly, is the amount times the years.",
)
def no_discount(s):
    g = math.log1p(0.04)
    expect.close(s.call("stream_value", 30_000.0, g, 12, 0.04), 360_000.0, kind="numerical", what="stream_value(... growth equal to the discount rate ...)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.compounding",
    feedback="A hidden case has a commitment due today and one due after the last contribution date. Today's needs "
    "today's contribution alone; the late one can use every contribution.",
)
def odd_dates(s):
    comm = [(0, 100_000.0), (12, 500_000.0)]
    A, b = (np.asarray(x, dtype=float) for x in s.call("funding_constraints", 0.05, comm, 10))
    wa, wb = ref_constraints(0.05, comm, 10)
    expect.true(A.shape == wa.shape and np.allclose(A, wa, rtol=1e-12, atol=1e-15) and np.allclose(b, wb, rtol=1e-12),
                "The constraints for commitments due today and after the last contribution are wrong.")

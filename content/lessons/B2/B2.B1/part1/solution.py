# Part 1: the commitments. stream_value, commitments, funding_constraints, fund_balances, and at least three
# test_ functions for fund_balances, to the briefing.
import math

import numpy as np
from scipy.integrate import quad


def stream_value(amount, growth, years, r):
    """Value at its start of amount e^(growth s) a year for `years` years, discounted continuously at ln(1 + r).

    The integral of amount e^(-k s) from 0 to years, with k = ln(1 + r) - growth; its limit as k -> 0 is amount years."""
    k = math.log1p(r) - growth
    if abs(k) < 1e-12:
        return amount * years
    return amount * (1 - math.exp(-k * years)) / k


def commitments(r):
    """The O'Riordans' commitments, (time, amount) in date order: the income as its value at t = 10."""
    return [(3, 600_000.0), (6, 400_000.0), (10, stream_value(40_000.0, 0.025, 15, r))]


def funding_constraints(r, commitments, n_years):
    """(A, b): row j says the contributions up to commitment j, in today's money, cover commitments 1..j."""
    times = np.arange(n_years)
    A = np.zeros((len(commitments), n_years))
    b = np.zeros(len(commitments))
    owed = 0.0
    for j, (date, amount) in enumerate(commitments):
        A[j] = np.where(times <= date, (1 + r) ** -times.astype(float), 0.0)
        owed += amount * (1 + r) ** -date
        b[j] = owed
    return A, b


def fund_balances(contributions, r, commitments):
    """Balance just after each commitment is paid: contributions arrive first on a shared date; growth compounds."""
    due = dict(commitments)
    balance, out = 0.0, []
    for t in range(max(due) + 1):
        if t < len(contributions):
            balance += contributions[t]
        if t in due:
            balance -= due[t]
            out.append(balance)
        balance *= 1 + r
    return np.array(out)


def test_one_contribution_compounds():
    assert abs(fund_balances([100.0], 0.10, [(2, 50.0)])[0] - (121.0 - 50.0)) < 1e-9


def test_contribution_arrives_before_payment():
    assert abs(fund_balances([0.0, 0.0, 80.0], 0.05, [(2, 80.0)])[0]) < 1e-9


def test_balance_remembers_earlier_payments():
    got = fund_balances([100.0, 0.0], 0.0, [(0, 30.0), (1, 30.0)])
    assert abs(got[0] - 70.0) < 1e-9 and abs(got[1] - 40.0) < 1e-9


print(round(stream_value(40_000.0, 0.025, 15, 0.04), 2), quad(lambda s: 40_000 * math.exp((0.025 - math.log1p(0.04)) * s), 0, 15)[0])
A, b = funding_constraints(0.04, commitments(0.04), 10)
print(A.round(4), b.round(2), sep="\n")

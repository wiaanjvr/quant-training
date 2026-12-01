# Part 2: the plan. The reference code for Part 1 is below; write plan_cost, cheapest_plan and kkt_prices under
# it, to the brief.
import math

import numpy as np
from scipy.integrate import quad
from scipy.optimize import minimize

YEARS = 10           # contributions at t = 0, ..., 9
CAP = 200_000.0      # EUR a year
R, D = 0.04, 0.06    # the fund's return and the family's own rate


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

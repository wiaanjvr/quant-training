# Part 3: the answer. The reference code for Parts 1 and 2 is below; write least_cost, cost_sensitivity,
# commitment_prices and FINDINGS under it, to the brief.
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


# ---- Part 2: the plan ----

def plan_cost(contributions, d):
    """Present value at the family's rate d of contributions at t = 0, 1, ...: what the plan costs them today."""
    contributions = np.asarray(contributions, dtype=float)
    return float((contributions * (1 + d) ** -np.arange(len(contributions), dtype=float)).sum())


def _polish(contributions, r, d, cap, tol=0.01):
    """Keep the solver's active set and solve its equations exactly: capped and empty years fixed, binding
    funding constraints met with equality by the remaining years."""
    A, b = funding_constraints(r, commitments(r), len(contributions))
    capped, empty = contributions >= cap - tol, contributions <= tol
    free = np.flatnonzero(~capped & ~empty)
    binding = np.flatnonzero(A @ contributions - b <= tol)
    exact = np.where(capped, cap, 0.0)
    if len(free) == len(binding) and len(free) > 0:
        rhs = b[binding] - A[np.ix_(binding, np.flatnonzero(capped))].sum(axis=1) * cap
        exact[free] = np.linalg.solve(A[np.ix_(binding, free)], rhs)
        return exact
    return contributions


def cheapest_plan(r, d, cap, years=YEARS):
    """The least-cost schedule that never overdraws the fund, within 0 <= c_t <= cap: SLSQP, then polished."""
    A, b = funding_constraints(r, commitments(r), years)
    if ((A @ np.full(years, cap)) < b).any():
        raise ValueError("even the largest contributions every year cannot fund the commitments")
    cost = (1 + d) ** -np.arange(years, dtype=float)
    result = minimize(lambda c: cost @ c, np.full(years, cap / 2), jac=lambda c: cost, method="SLSQP",
                      bounds=[(0.0, cap)] * years,
                      constraints=[{"type": "ineq", "fun": lambda c: A @ c - b, "jac": lambda c: A}],
                      options={"ftol": 1e-12, "maxiter": 1000})
    return _polish(result.x, r, d, cap)


def kkt_prices(contributions, r, d, cap, tol=0.01):
    """(funding, caps, floors) multipliers from the KKT conditions of the plan at `contributions`.

    Stationarity: (1 + d)^-t = sum over binding j with t <= tau_j of mu_j (1 + r)^-t, less nu_t (cap), plus eta_t (floor)."""
    contributions = np.asarray(contributions, dtype=float)
    A, b = funding_constraints(r, commitments(r), len(contributions))
    cost = (1 + d) ** -np.arange(len(contributions), dtype=float)
    capped, empty = contributions >= cap - tol, contributions <= tol
    free = ~capped & ~empty
    binding = A @ contributions - b <= tol
    funding = np.zeros(len(b))
    if binding.any() and free.any():
        funding[binding] = np.linalg.lstsq(A[binding][:, free].T, cost[free], rcond=None)[0]
    pull = A.T @ funding                                 # the funding constraints' pull on each year
    caps = np.where(capped, pull - cost, 0.0)
    floors = np.where(empty, cost - pull, 0.0)
    if (funding < -1e-9).any() or (caps < -1e-9).any() or (floors < -1e-9).any():
        raise ValueError("the KKT conditions fail: this plan is not the cheapest")
    return funding, caps, floors


# ---- Part 3: the answer ----

def least_cost(r, d, cap):
    """The cost today of the cheapest plan, re-solved for these assumptions."""
    return plan_cost(cheapest_plan(r, d, cap), d)


def cost_sensitivity(r, d, cap, h):
    """(dV/dr, d2V/dr2) of the least cost by central differences, re-solving the plan each time."""
    up, mid, down = least_cost(r + h, d, cap), least_cost(r, d, cap), least_cost(r - h, d, cap)
    return (up - down) / (2 * h), (up - 2 * mid + down) / h**2


def commitment_prices(r, d, cap):
    """Cost today of one more euro of each commitment, due on its own date: commitment j enters every funding
    constraint from j on, discounted to today, so its price is (1 + r)^-tau_j times the sum of those multipliers."""
    funding = kkt_prices(cheapest_plan(r, d, cap), r, d, cap)[0]
    dates = np.array([date for date, _ in commitments(r)], dtype=float)
    return np.array([(1 + r) ** -dates[j] * funding[j:].sum() for j in range(len(dates))])


COST = least_cost(R, D, CAP)
first, second = cost_sensitivity(R, D, CAP, 0.0001)
prices = commitment_prices(R, D, CAP)
caps = kkt_prices(cheapest_plan(R, D, CAP), R, D, CAP)[1]
names = ("house deposit", "pledge", "retirement income")

FINDINGS = {
    "cost": COST,
    "cost_per_point": 0.01 * first,
    "taylor_3pct": COST - 0.01 * first + 0.5 * 0.01**2 * second,
    "resolved_3pct": least_cost(0.03, D, CAP),
    "house_price": float(prices[0]),
    "pledge_price": float(prices[1]),
    "income_price": float(prices[2]),
    "dearest_commitment": names[int(np.argmax(prices))],
    "cap_to_raise": f"year {int(np.argmax(caps))}",
    "plan_is_global": True,
    "assumption_risk": (
        "The plan is cheapest only if the fund earns 4% a year. It leaves the fund at exactly zero after every "
        "commitment, so if returns fall short and the contributions are not raised, a promise is missed: the plan "
        "must be re-solved and topped up whenever the return assumption changes."
    ),
}

for key, value in FINDINGS.items():
    print(f"{key}: {value:,.4f}" if isinstance(value, float) else f"{key}: {value}")

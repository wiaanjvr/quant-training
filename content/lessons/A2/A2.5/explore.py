# Explore: change values, run, look at the output and the Variables panel.
# Nothing here is graded.

universe = [
    {"ticker": "FNM", "pe": 14.2},
    {"ticker": "GRB", "pe": 10.4},
    {"ticker": "CSM", "pe": 36.9},
    {"ticker": "KSC", "pe": 7.0},
    {"ticker": "RVD", "pe": 16.3},
]


def at_most_pe(limit):
    """Build a rule: True for a company whose P/E is at most `limit`."""

    def rule(company):
        return company["pe"] <= limit

    return rule


# Three screens built in a loop, with limits of 10, 15 and 20.
screens = []
for limit in [10, 15, 20]:
    screens.append(lambda company: company["pe"] <= limit)

for screen in screens:
    print([company["ticker"] for company in universe if screen(company)])


def make_tally():
    """Build a running total that remembers what it has been given so far."""
    total = 0.0

    def add(amount):
        nonlocal total
        total += amount
        return total

    return add


monthly_returns = [0.021, -0.034, 0.012, 0.045, -0.008, 0.017]
print("Sum of the monthly returns:", round(sum(monthly_returns), 4))
# Experiment 3 needs: from functools import reduce

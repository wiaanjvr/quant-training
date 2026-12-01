import math
import statistics

# Kingsbridge Growth Partners III, the Montague Settlement's stake, GBP, 2018 to 2025.
called = [2_500_000, 2_000_000, 2_000_000, 1_500_000, 1_000_000, 500_000, 0, 0]
distributions = [0, 0, 300_000, 1_100_000, 1_800_000, 2_600_000, 1_500_000, 3_200_000]
nav_2025 = 5_230_728

# Net cash flow each year (distributions less calls), each treated as at the year end.
net_cash = [d - c for c, d in zip(called, distributions)]
flows = net_cash[:-1] + [net_cash[-1] + nav_2025]   # the NAV as if sold at the end of 2025


def npv(rate, flows):
    """Net present value of year-end flows: flows[t] arrives at the end of year t."""
    return sum(flow / (1 + rate) ** t for t, flow in enumerate(flows))


print(f"NPV at 0%: GBP {npv(0.0, flows):,.0f}; at 10%: GBP {npv(0.10, flows):,.0f}")

# Eight quarters of true returns, and the appraisal model's alpha.
true = [-0.12, 0.05, 0.09, -0.04, 0.11, 0.02, 0.07, -0.03]
alpha = 0.2
previous = 0.03   # the reported return for the quarter before the first

def npv(rate, flows):
    """Net present value of year-end flows: flows[t] at the end of year t."""
    pass


def irr(flows, low=-0.99, high=10.0, tolerance=1e-10):
    """The rate at which npv is zero, by bisection; ValueError if the bracket holds no root."""
    pass


def multiples(called, distributed, nav):
    """paid_in, distributed, dpi, rvpi and tvpi."""
    pass


def hedge_fund_year(nav_start, gross_return, high_water_mark, management=0.02, performance=0.20):
    """(nav_end, fees, new_mark) for one year of 2 and 20 with a high-water mark."""
    pass


# Kingsbridge Growth Partners III: the Montague Settlement's net cash flows, GBP, 2018 to 2025,
# with the 2025 NAV added to the last year's flow as if the stake were sold then.
flows = [-2_500_000, -2_000_000, -1_700_000, -400_000, 800_000, 2_100_000, 1_500_000, 8_430_728]
print(irr(flows))
print(hedge_fund_year(1_000_000.0, 0.12, 1_000_000.0))

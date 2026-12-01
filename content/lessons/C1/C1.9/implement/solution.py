def npv(rate, flows):
    """Net present value of year-end flows: flows[t] at the end of year t."""
    return sum(flow / (1 + rate) ** t for t, flow in enumerate(flows))


def irr(flows, low=-0.99, high=10.0, tolerance=1e-10):
    """The rate at which npv is zero, by bisection; ValueError if the bracket holds no root."""
    npv_low, npv_high = npv(low, flows), npv(high, flows)
    if npv_low * npv_high > 0:
        raise ValueError("the NPV does not change sign between the bracket's ends: no IRR there")
    while high - low > tolerance:
        mid = (low + high) / 2
        npv_mid = npv(mid, flows)
        if (npv_mid > 0) == (npv_low > 0):
            low, npv_low = mid, npv_mid
        else:
            high = mid
    return (low + high) / 2


def multiples(called, distributed, nav):
    """paid_in, distributed, dpi, rvpi and tvpi."""
    paid_in, paid_out = sum(called), sum(distributed)
    return {"paid_in": paid_in, "distributed": paid_out, "dpi": paid_out / paid_in,
            "rvpi": nav / paid_in, "tvpi": (paid_out + nav) / paid_in}


def hedge_fund_year(nav_start, gross_return, high_water_mark, management=0.02, performance=0.20):
    """(nav_end, fees, new_mark) for one year of 2 and 20 with a high-water mark."""
    management_fee = management * nav_start
    value = nav_start * (1 + gross_return) - management_fee
    performance_fee = performance * max(value - high_water_mark, 0.0)
    nav_end = value - performance_fee
    return nav_end, management_fee + performance_fee, max(high_water_mark, nav_end)


# Kingsbridge Growth Partners III: the Montague Settlement's net cash flows, GBP, 2018 to 2025,
# with the 2025 NAV added to the last year's flow as if the stake were sold then.
flows = [-2_500_000, -2_000_000, -1_700_000, -400_000, 800_000, 2_100_000, 1_500_000, 8_430_728]
print(irr(flows))
print(hedge_fund_year(1_000_000.0, 0.12, 1_000_000.0))

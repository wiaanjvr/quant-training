navs = [("2025-12-31", 1.000), ("2026-03-31", 0.995), ("2026-06-30", 1.004), ("2026-09-30", 0.991), ("2026-12-31", 1.000)]
distributions = {"2026-03-31": 0.011, "2026-06-30": 0.011, "2026-09-30": 0.011, "2026-12-31": 0.011}


def fund_total_return(navs, distributions):
    """Total return with distributions reinvested on their ex-dates."""
    growth = 1.0
    for (_, yesterday), (today, nav) in zip(navs, navs[1:]):
        growth *= (nav + distributions.get(today, 0.0)) / yesterday
    return growth - 1


print(fund_total_return(navs, distributions))

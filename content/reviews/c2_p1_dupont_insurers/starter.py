def dupont(net_income_m, revenue_m, total_assets_m, total_equity_m):
    """Net margin, asset turnover, equity multiplier and ROE from year-end figures."""
    ...


def more_leveraged(first, second):
    """'first' or 'second': whichever decomposition has the larger equity multiplier."""
    ...


first = dupont(84.0, 600.0, 1500.0, 600.0)
second = dupont(126.0, 1050.0, 7000.0, 900.0)
print(first, second, more_leveraged(first, second))

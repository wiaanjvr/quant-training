def dupont(net_income_m, revenue_m, total_assets_m, total_equity_m):
    """Net margin, asset turnover, equity multiplier and ROE from year-end figures."""
    if min(revenue_m, total_assets_m, total_equity_m) <= 0:
        return {key: float("nan") for key in ["net_margin", "asset_turnover", "equity_multiplier", "roe"]}
    return {
        "net_margin": net_income_m / revenue_m,
        "asset_turnover": revenue_m / total_assets_m,
        "equity_multiplier": total_assets_m / total_equity_m,
        "roe": net_income_m / total_equity_m,
    }


def more_leveraged(first, second):
    """'first' or 'second': whichever decomposition has the larger equity multiplier."""
    return "first" if first["equity_multiplier"] > second["equity_multiplier"] else "second"


first = dupont(84.0, 600.0, 1500.0, 600.0)
second = dupont(126.0, 1050.0, 7000.0, 900.0)
print(first, second, more_leveraged(first, second))

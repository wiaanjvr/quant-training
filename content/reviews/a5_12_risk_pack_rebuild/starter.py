RISK_PACK = {
    "stg_prices": [], "stg_fx": [], "stg_positions": [],
    "returns_daily": ["stg_prices"],
    "vol_63d": ["returns_daily"],
    "var_95": ["returns_daily", "stg_positions", "stg_fx"],
    "liquidity": ["stg_prices", "stg_positions"],
    "risk_pack": ["vol_63d", "var_95", "liquidity"],
}


def rebuild_list(deps, changed):
    """The changed models and everything downstream of them, in a build order."""
    ...


print(rebuild_list(RISK_PACK, ["returns_daily"]))

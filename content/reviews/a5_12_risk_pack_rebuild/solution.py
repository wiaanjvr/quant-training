RISK_PACK = {
    "stg_prices": [], "stg_fx": [], "stg_positions": [],
    "returns_daily": ["stg_prices"],
    "vol_63d": ["returns_daily"],
    "var_95": ["returns_daily", "stg_positions", "stg_fx"],
    "liquidity": ["stg_prices", "stg_positions"],
    "risk_pack": ["vol_63d", "var_95", "liquidity"],
}


def rebuild_list(deps, changed):
    """The changed models and everything downstream of them, in a build order.

    Raises KeyError for a changed model that is not in deps.
    """
    children = {name: [] for name in deps}
    for name, refs in deps.items():
        for ref in refs:
            children[ref].append(name)
    for name in changed:
        if name not in deps:
            raise KeyError(name)
    to_build, to_visit = set(changed), list(changed)
    while to_visit:
        for child in children[to_visit.pop()]:
            if child not in to_build:
                to_build.add(child)
                to_visit.append(child)
    order = []
    while len(order) < len(to_build):
        ready = sorted(
            name for name in to_build
            if name not in order and all(ref in order for ref in deps[name] if ref in to_build)
        )
        order.append(ready[0])
    return order


print(rebuild_list(RISK_PACK, ["returns_daily"]))

def conflict_status(universe, mandate):
    """Return whether fully invested weights can satisfy exclusions and one common cap."""
    excluded = set(mandate.get("exclude", []))
    capacity = sum(ticker not in excluded for ticker in universe) * float(mandate.get("max_position", 1.0))
    return "feasible" if capacity >= 1.0 - 1e-12 else "infeasible"


print(conflict_status(["A", "B", "C", "D"], {"exclude": ["A", "B"], "max_position": .4}))

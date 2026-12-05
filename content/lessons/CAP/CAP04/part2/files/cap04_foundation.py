"""The CAP04 part 1 reference contract carried into part 2."""

import numpy as np
import pandas as pd


KNOWN_KEYS = {
    "base_currency", "max_position", "max_sector", "exclude", "beta",
    "max_currency", "max_turnover",
}


def build_constraints(universe, mandate):
    """Validated linear constraints in the universe's ticker order."""
    unknown = set(mandate) - KNOWN_KEYS
    if unknown or not universe.index.is_unique or not universe.index.name:
        raise ValueError("invalid mandate or universe")
    required = {"sector", "currency", "vendor_beta"}
    if not required <= set(universe.columns):
        raise ValueError(f"invalid universe: missing {sorted(required - set(universe.columns))}")
    for key in ("max_position", "max_sector"):
        if key in mandate and (not np.isfinite(mandate[key]) or mandate[key] <= 0):
            raise ValueError(f"invalid {key}")
    if "beta" in mandate and mandate["beta"][0] > mandate["beta"][1]:
        raise ValueError("invalid beta")
    tickers = list(universe.index)
    n = len(tickers)
    rows, limits, names = [], [], []
    if "max_sector" in mandate:
        for sector in sorted(set(universe["sector"])):
            rows.append((universe["sector"] == sector).to_numpy(float))
            limits.append(float(mandate["max_sector"]))
            names.append(f"max_sector:{sector}")
    if "beta" in mandate:
        beta = universe["vendor_beta"].to_numpy(float)
        rows += [-beta, beta]
        limits += [-float(mandate["beta"][0]), float(mandate["beta"][1])]
        names += ["beta_floor", "beta_ceiling"]
    for code in sorted(mandate.get("max_currency", {})):
        cap = mandate["max_currency"][code]
        if not np.isfinite(cap) or cap <= 0:
            raise ValueError("invalid max_currency")
        rows.append((universe["currency"] == code).to_numpy(float))
        limits.append(float(cap))
        names.append(f"max_currency:{code}")
    bounds = [
        (0.0, 0.0 if ticker in set(mandate.get("exclude", []))
         else float(mandate.get("max_position", 1.0)))
        for ticker in tickers
    ]
    return {
        "A_eq": np.ones((1, n)),
        "b_eq": np.ones(1),
        "A_ub": np.asarray(rows, float).reshape(len(rows), n),
        "b_ub": np.asarray(limits, float),
        "bounds": bounds,
        "names": names,
        "tickers": tickers,
    }

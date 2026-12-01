import pandas as pd

from aldermoor_model import BASE, PRICE, value_per_share

TOLERANCE = 1e-9


def check_inputs(base, scenarios, probabilities):
    """Raise ValueError for anything that would make the page wrong without a sign."""
    for name, overrides in scenarios.items():
        unknown = sorted(set(overrides) - set(base))
        if unknown:
            raise ValueError(f"scenario {name!r} names drivers the model does not have: {', '.join(unknown)}")
    if set(probabilities) != set(scenarios):
        raise ValueError("the probabilities must name exactly the scenarios")
    if any(p < 0 for p in probabilities.values()):
        raise ValueError("a probability cannot be negative")
    total = sum(probabilities.values())
    if abs(total - 1) > TOLERANCE:
        raise ValueError(f"the probabilities add up to {total}, not 1")


def scenario_summary(model, base, scenarios, probabilities, price):
    """Value, upside and odds for each coherent scenario, with the weighted value, the probability of loss
    and the worst scenario."""
    check_inputs(base, scenarios, probabilities)
    rows = {}
    for name, overrides in scenarios.items():
        try:
            value = model({**base, **overrides})
        except ValueError as error:
            raise ValueError(f"scenario {name!r} cannot be valued: {error}") from error
        rows[name] = {"value": value, "upside": value / price - 1, "probability": probabilities[name]}
    table = pd.DataFrame.from_dict(rows, orient="index")[["value", "upside", "probability"]]
    return {
        "table": table,
        "weighted_value": float((table["value"] * table["probability"]).sum()),
        "probability_of_loss": float(table.loc[table["value"] < price, "probability"].sum()),
        "worst": table["value"].idxmin(),
    }


SCENARIOS = {
    "bear": {"growth": 0.02, "ebitda_margin": 0.20, "capex_pct": 0.05, "wacc": 0.095, "terminal_growth": 0.02},
    "base": {},
    "bull": {"growth": 0.08, "ebitda_margin": 0.245, "wacc": 0.08, "terminal_growth": 0.035},
}
ODDS = {"bear": 0.25, "base": 0.5, "bull": 0.25}

summary = scenario_summary(value_per_share, BASE, SCENARIOS, ODDS, PRICE)
print(summary["table"].round(4))
print(f"Weighted value {summary['weighted_value']:.2f}; probability of loss {summary['probability_of_loss']:.2f}; "
      f"worst: {summary['worst']}")

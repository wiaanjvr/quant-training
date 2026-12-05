import math


def assess_e5_1(scenario):
    required = {"quality", "coverage", "source_verified", "human_signoff", "risk"}
    if not isinstance(scenario, dict) or not required.issubset(scenario):
        raise ValueError("scenario must contain all required fields")
    for name in ("quality", "coverage"):
        value = scenario[name]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(name + " must be a finite number")
        value = float(value)
        if not math.isfinite(value) or not 0.0 <= value <= 1.0:
            raise ValueError(name + " must be between zero and one")
    for name in ("source_verified", "human_signoff"):
        if not isinstance(scenario[name], bool):
            raise ValueError(name + " must be boolean")
    if scenario["risk"] not in ("low", "medium", "high"):
        raise ValueError("risk must be low, medium or high")
    ready = (scenario["quality"] >= 0.8 and scenario["coverage"] >= 0.8
             and scenario["source_verified"] and scenario["human_signoff"]
             and scenario["risk"] == "low")
    checks = {"quality":scenario["quality"] >= 0.8,"coverage":scenario["coverage"] >= 0.8,
              "source_verified":scenario["source_verified"],"human_signoff":scenario["human_signoff"],
              "low_risk":scenario["risk"] == "low"}
    evidence = ", ".join(name+"="+("pass" if passed else "fail") for name, passed in checks.items())
    limitations = ("The result is not evidence of future performance, investment suitability or autonomous advice. "
                   "It is based only on the supplied scenario and requires a named human owner.")
    return {"status":"ready" if ready else "blocked", "evidence":evidence,
            "limitations":limitations, "human_signoff_required":not ready}

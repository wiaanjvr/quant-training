import math


def e6_p1_part1(scenario):
    required = {"quality", "coverage", "source_verified", "human_signoff", "risk"}
    if not isinstance(scenario, dict) or not required.issubset(scenario):
        raise ValueError("scenario must contain all required fields")
    checked = dict(scenario)
    for name in ("quality", "coverage"):
        value = checked[name]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(name + " must be a finite number")
        value = float(value)
        if not math.isfinite(value) or not 0.0 <= value <= 1.0:
            raise ValueError(name + " must be between zero and one")
    for name in ("source_verified", "human_signoff"):
        if not isinstance(checked[name], bool):
            raise ValueError(name + " must be boolean")
    if checked["risk"] not in ("low", "medium", "high"):
        raise ValueError("risk must be low, medium or high")
    passed = {"quality":checked["quality"] >= 0.8,
              "coverage":checked["coverage"] >= 0.8,
              "source_verified":checked["source_verified"],
              "human_signoff":checked["human_signoff"],
              "low_risk":checked["risk"] == "low"}
    ready = all(passed.values())
    evidence = ", ".join(name+"="+("pass" if value else "fail") for name,value in passed.items())
    limitations = ("This result establishes only the supplied scenario; it is not evidence of future performance, "
                   "client suitability or an investment recommendation, and a named human remains accountable.")
    return {"status":"ready" if ready else "blocked", "evidence":evidence,
            "limitations":limitations, "human_signoff_required":not ready}

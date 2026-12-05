import math


def apply_e5_4(records, minimum_coverage=0.8):
    if not isinstance(records, list) or not records:
        raise ValueError("records must be a non-empty list")
    if isinstance(minimum_coverage, bool) or not isinstance(minimum_coverage, (int, float)):
        raise ValueError("minimum_coverage must be a number")
    minimum_coverage = float(minimum_coverage)
    if not math.isfinite(minimum_coverage) or not 0.0 <= minimum_coverage <= 1.0:
        raise ValueError("minimum_coverage must be between zero and one")
    eligible = 0
    blocked = 0
    high_risk = False
    for record in records:
        if not isinstance(record, dict) or not {"quality", "coverage", "risk"}.issubset(record):
            raise ValueError("each record needs quality, coverage and risk")
        for name in ("quality", "coverage"):
            value = record[name]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError("quality and coverage must be finite numbers")
            value = float(value)
            if not math.isfinite(value) or not 0.0 <= value <= 1.0:
                raise ValueError("quality and coverage must be between zero and one")
        if record["risk"] not in ("low", "medium", "high"):
            raise ValueError("risk must be low, medium or high")
        if record["risk"] == "high":
            high_risk = True
        if record["quality"] >= 0.8 and record["coverage"] >= minimum_coverage and record["risk"] != "high":
            eligible += 1
        else:
            blocked += 1
    status = "approved" if eligible >= 3 and not high_risk else "manual_review"
    limitations = "The supplied records do not establish future performance or suitability."
    return {"eligible_count":eligible, "blocked_count":blocked, "status":status,
            "limitations":limitations}

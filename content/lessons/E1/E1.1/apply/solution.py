def classify_ai_mechanism(mechanism):
    if mechanism not in {"rules", "learned", "generative", "deep_learning"}:
        raise ValueError("unknown mechanism")
    families = {
        "rules": ("artificial_intelligence", False, False),
        "learned": ("machine_learning", True, False),
        "deep_learning": ("deep_learning", True, False),
        "generative": ("generative_model", True, True),
    }
    family, learned, generates = families[mechanism]
    return {"family": family, "learns_from_examples": learned, "generates_new_data": generates, "authority": "research_support"}

def inventory_ai_vendor(systems):
    if not isinstance(systems, list) or not systems:
        raise ValueError("systems must be a non-empty list")
    rows = []
    for row in systems:
        if not isinstance(row, dict) or not isinstance(row.get("name"), str) or not row["name"].strip():
            raise ValueError("each system needs a non-empty name")
        profile = classify_ai_mechanism(row.get("mechanism"))
        rows.append({"name": row["name"], **profile, "baseline": row.get("baseline", "current_process")})
    return {"systems": rows, "decision_rule": "compare measured task value with baseline; keep human authority"}

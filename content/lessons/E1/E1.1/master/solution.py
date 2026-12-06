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

def approve_ai_inventory(systems, required_baseline):
    inventory = inventory_ai_vendor(systems)
    if not isinstance(required_baseline, str) or not required_baseline:
        raise ValueError("required_baseline must be named")
    eligible = []
    for row in inventory["systems"]:
        if row["authority"] != "research_support":
            continue
        if row["baseline"] != "current_process" and row["baseline"] != required_baseline:
            continue
        eligible.append(row["name"])
    return {"eligible": eligible, "eligible_count": len(eligible), "human_owner": "authorised analyst",
            "limitations": "mechanism labels do not establish quality, safety or future performance"}

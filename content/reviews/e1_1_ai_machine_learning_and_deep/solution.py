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

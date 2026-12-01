def all_agree(lines, totals):
    """True when every total equals the sum of its lines to within half a penny."""
    return all(abs(reported - sum(lines[name] for name in names)) <= 0.005 for reported, names in totals.values())


def wrong_sign(lines, totals):
    """The one line whose sign, flipped, makes every total agree; None if there is no such single line."""
    if all_agree(lines, totals):
        return None
    candidates = [name for name in lines if lines[name] != 0 and all_agree({**lines, name: -lines[name]}, totals)]
    return candidates[0] if len(candidates) == 1 else None


lines = {"donations": 120_000.00, "investment income": 18_450.00, "grants paid": -95_000.00,
         "salaries": -21_300.00, "office": -4_150.00}
totals = {"receipts": (138_450.00, ["donations", "investment income"]),
          "payments": (-120_450.00, ["grants paid", "salaries", "office"]),
          "net cash flow": (18_000.00, ["donations", "investment income", "grants paid", "salaries", "office"])}
print(wrong_sign(lines, totals))

def wrong_sign(lines, totals):
    """The one line whose sign, flipped, makes every total agree; None if there is no such single line."""
    ...


lines = {"donations": 120_000.00, "investment income": 18_450.00, "grants paid": -95_000.00,
         "salaries": -21_300.00, "office": -4_150.00}
totals = {"receipts": (138_450.00, ["donations", "investment income"]),
          "payments": (-120_450.00, ["grants paid", "salaries", "office"]),
          "net cash flow": (18_000.00, ["donations", "investment income", "grants paid", "salaries", "office"])}
print(wrong_sign(lines, totals))

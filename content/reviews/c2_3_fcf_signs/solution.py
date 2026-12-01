import pandas as pd


def free_cash_flows(feed):
    """Operating cash, free cash flow and FCFE from a feed of unsigned amounts with directions."""
    signed = {line: (amount if direction == "in" else -amount)
              for line, amount, direction in zip(feed["line"], feed["amount"], feed["direction"])}
    operations = sum(signed.get(line, 0.0) for line in
                     ["net_income", "depreciation_amortisation", "impairment", "working_capital"])
    fcf = operations + signed.get("capital_expenditure", 0.0) + signed.get("capitalised_development", 0.0)
    return {"cash_from_operations": operations, "free_cash_flow": fcf, "fcfe": fcf + signed.get("net_borrowing", 0.0)}


feed = pd.DataFrame({
    "line": ["net_income", "depreciation_amortisation", "impairment", "working_capital",
             "capital_expenditure", "capitalised_development", "net_borrowing"],
    "amount": [41.20, 18.70, 0.00, 6.30, 22.40, 3.10, 9.00],
    "direction": ["in", "in", "in", "out", "out", "out", "out"],
})
print(free_cash_flows(feed))

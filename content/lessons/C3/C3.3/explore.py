# Explore: change the inputs, run, and read the output. Nothing here is graded.

# Blackwater Logistics (BKL) on 30 October 2026, ZAR millions.
price, shares = 82.56, 23.4896
equity_value = price * shares              # market value of equity
debt_value = 64.45 + 376.22                # short-term plus long-term borrowings, at book value
cost_of_equity = 0.15897                   # rand risk-free 0.09397 + beta 1.30 x premium 0.05
cost_of_debt = 0.10814                     # rand 10-year plus the A-rated spread, annual effective
tax_rate = 0.26494                         # FY2025 tax expense / pre-tax income

w_e = equity_value / (equity_value + debt_value)
w_d = debt_value / (equity_value + debt_value)
wacc = w_e * cost_of_equity + w_d * cost_of_debt * (1 - tax_rate)
print(f"Weights: equity {w_e:.3f}, debt {w_d:.3f}   WACC {wacc:.4f}")

growth = 0.05
print(f"A cash flow growing at 5% for ever is worth {1 / (wacc - growth):.1f} times next year's amount at the WACC,")
print(f"and {1 / (0.09 - growth):.1f} times at the habitual 9%.")

# A private company has no share price, so the equity weight depends on the value being computed.
# Start from a guess and recompute: value -> weights -> WACC -> value ...
fcff_next, private_debt = 64.0, 300.0      # ZAR millions
iterations = 1
guess_equity_weight = 0.5
for step in range(iterations):
    rate = guess_equity_weight * cost_of_equity + (1 - guess_equity_weight) * cost_of_debt * (1 - tax_rate)
    enterprise_value = fcff_next / (rate - growth)
    guess_equity_weight = (enterprise_value - private_debt) / enterprise_value
    print(f"step {step + 1}: WACC {rate:.5f}  value {enterprise_value:.2f}  implied equity weight {guess_equity_weight:.4f}")

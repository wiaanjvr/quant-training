# Explore: Carrick Freight Lines, from enterprise value to value per share.
# Figures from the research note, in ZAR millions; options in millions; prices in rand per share.
# Nothing here is graded.

enterprise_value = 4200.0       # the DCF's value of the whole business
borrowings = 1050.0
cash = 240.0
lease_liabilities = 310.0
non_controlling_interests = 95.0
associates = 60.0

shares_in_issue = 124.0         # at the balance-sheet date
weighted_average_shares = 121.5 # the year's average, used for EPS
share_price = 25.0
options = [
    {"number": 9.0, "strike": 12.0},
    {"number": 4.0, "strike": 22.0},
    {"number": 3.0, "strike": 31.0},
]

leases_in_fcff = False          # True if the DCF's FCFF already deducted lease payments

lease_claim = 0.0 if leases_in_fcff else lease_liabilities
equity_value = (enterprise_value - borrowings + cash - lease_claim
                - non_controlling_interests + associates)

in_the_money = [o for o in options if o["strike"] < share_price]
extra_shares = sum(o["number"] * (1 - o["strike"] / share_price) for o in in_the_money)
diluted_shares = shares_in_issue + extra_shares
value_per_share = equity_value / diluted_shares

print(f"Equity value:     ZAR {equity_value:,.1f}m")
print(f"Tranches in the money: {len(in_the_money)} of {len(options)}")
print(f"Diluted shares:   {diluted_shares:.2f}m")
print(f"Value per share:  ZAR {value_per_share:.2f} against a price of {share_price:.2f}")
print(f"Naive 'upside':   {enterprise_value / (shares_in_issue * share_price) - 1:.1%}  (EV against market cap: wrong)")

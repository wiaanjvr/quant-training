# Explore: change the terminal assumptions, run, and compare. Nothing here is graded.
# Blackwater Logistics, Eleanor's base case (ZAR millions).
pv_explicit = 364.20          # FY2026 to FY2030, discounted at the WACC
fcff_final = 125.96           # FY2030 free cash flow to the firm
ebitda_final = 304.95         # FY2030 EBITDA
nopat_final = 164.33          # FY2030 NOPAT
wacc, years = 0.144, 5

terminal_growth = 0.05
exit_multiple = 10.4          # BKL's EV/EBITDA today
ronic = 0.214                 # return on new capital implied by the base case

discount = (1 + wacc) ** years
methods = {
    "perpetuity growth": fcff_final * (1 + terminal_growth) / (wacc - terminal_growth),
    "exit multiple": exit_multiple * ebitda_final,
    "value driver": nopat_final * (1 + terminal_growth) * (1 - terminal_growth / ronic) / (wacc - terminal_growth),
}
for name, tv in methods.items():
    ev = pv_explicit + tv / discount
    implied_g = (wacc * tv - fcff_final) / (tv + fcff_final)
    print(f"{name:<18} TV {tv:8.1f}  EV {ev:8.1f}  terminal share {tv / discount / ev:.0%}  "
          f"implied growth {implied_g:.3f}  implied multiple {tv / ebitda_final:.1f}")

# Explore: change a driver, run, and watch the enterprise value. Nothing here is graded.
import numpy as np

# Blackwater Logistics, FY2025 base year (ZAR millions)
base_revenue, base_nwc = 1242.97, 148.76

# Eleanor's base-case drivers for FY2026 to FY2030
growth = np.array([0.09, 0.08, 0.07, 0.06, 0.05])
ebitda_margin, da_pct, capex_pct, nwc_pct, tax_rate = 0.175, 0.0467, 0.063, 0.12, 0.265
wacc, terminal_growth = 0.144, 0.05

revenue = base_revenue * np.cumprod(1 + growth)
ebit = (ebitda_margin - da_pct) * revenue
nwc = nwc_pct * revenue
change_nwc = np.diff(np.concatenate([[base_nwc], nwc]))
fcff = ebit * (1 - tax_rate) + da_pct * revenue - capex_pct * revenue - change_nwc

years = np.arange(1, 6)
timing = years.astype(float)                 # years from today at which each cash flow arrives
pv_explicit = (fcff / (1 + wacc) ** timing).sum()
terminal_value = fcff[-1] * (1 + terminal_growth) / (wacc - terminal_growth)
pv_terminal = terminal_value / (1 + wacc) ** timing[-1]
enterprise_value = pv_explicit + pv_terminal

for year, f in zip(range(2026, 2031), fcff):
    print(f"FY{year}  FCFF {f:8.2f}")
print(f"PV of FY2026-FY2030 {pv_explicit:9.2f}")
print(f"PV of the terminal  {pv_terminal:9.2f}  ({pv_terminal / enterprise_value:.0%} of the total)")
print(f"Enterprise value    {enterprise_value:9.2f}  ZAR million")

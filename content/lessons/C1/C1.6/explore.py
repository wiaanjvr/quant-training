# The firm's rates as fx_rates.csv stores them: US dollars per one unit of each currency.
start = {"USD": 1.0, "GBP": 1.176543, "EUR": 1.018246, "ZAR": 0.051890}  # 31 December 2024
end = {"USD": 1.0, "GBP": 1.233958, "EUR": 1.122777, "ZAR": 0.059643}    # 31 December 2025

# Three-month government yields on 31 December 2025 (simple interest, decimals).
usd_yield = 0.04246   # ACT/360
zar_yield = 0.07498   # ACT/365
days = 90             # 31 December 2025 to 31 March 2026

rand_rise = end["ZAR"] / start["ZAR"] - 1
print(f"The rand rose {rand_rise:.2%} against the dollar in 2025 (USD per ZAR).")

local_return = 0.08   # the van der Merwe dollar account, in dollars
spot_end = 1 / end["ZAR"]
print(f"Spot on 31 December 2025: USD/ZAR {spot_end:.4f}")

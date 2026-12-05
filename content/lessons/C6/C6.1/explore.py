# Explore: how fast does each volatility estimate notice the storm of 13 October 2025? Nothing here is graded.
import numpy as np
import pandas as pd

lam = 0.94        # EWMA decay factor
window = 63       # rolling window, in returns
dates = ["2025-10-10", "2025-10-13", "2025-10-24", "2026-01-30"]

levels = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
returns = levels.pct_change().iloc[1:]

full = returns.expanding(2).std() * np.sqrt(252)
rolling = returns.rolling(window).std() * np.sqrt(252)
ewma = np.sqrt(252 * returns.pow(2).ewm(alpha=1 - lam, adjust=False).mean())

table = pd.DataFrame({"full history": full, f"{window} days": rolling, f"EWMA {lam}": ewma}).loc[dates]
print("Annualised volatility, % (each known at that date's close)")
print((table * 100).round(2))

print("\nlag  returns  squared returns   (band +/- %.3f)" % (1.96 / np.sqrt(len(returns))))
for k in (1, 2, 3):
    print(f"{k:>3}  {returns.autocorr(k):7.3f}  {(returns ** 2).autocorr(k):15.3f}")

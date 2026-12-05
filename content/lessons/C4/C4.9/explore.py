# Explore: three factors, and how they have behaved. Nothing here is graded.
import numpy as np
import pandas as pd

factors = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")

for name in ["MKT_RF", "SMB", "HML", "MOM", "QUAL", "LOWVOL"]:
    r = factors[name].dropna()
    t = r.mean() / r.std() * np.sqrt(len(r))
    print(f"{name:7s} {len(r):3d} months from {r.index[0].date()}: {12 * r.mean():+.4f} a year, t = {t:+.2f}, "
          f"worst month {r.min():+.4f}")

print(factors[["SMB", "HML", "MOM", "QUAL", "LOWVOL"]].corr().round(2))

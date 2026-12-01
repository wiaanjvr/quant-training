# Explore: change the code, run, look at the output and the Variables panel.
# Nothing here is graded.
import pandas as pd

# Read the way the spreadsheet did: no index, so pandas numbers the rows 0, 1, 2, ...
london = pd.read_csv("amberley_london.csv")              # close in GBP, London business days
johannesburg = pd.read_csv("amberley_johannesburg.csv")  # close in ZAR, Johannesburg business days
rates = pd.read_csv("zar_per_gbp.csv")                   # rand per pound, every weekday

print(london.dtypes, "\n")
print("rows:", len(london), "in London,", len(johannesburg), "in Johannesburg\n")

# Side by side, each file's own date beside its close. pandas lines the columns up by index label,
# and here the labels are row numbers.
side_by_side = pd.DataFrame(
    {
        "london_date": london["date"],
        "london": london["close"],
        "johannesburg_date": johannesburg["date"],
        "johannesburg": johannesburg["close"],
    }
)
print(side_by_side.iloc[36:42])
print("\nmissing values:", side_by_side.isna().sum().sum())

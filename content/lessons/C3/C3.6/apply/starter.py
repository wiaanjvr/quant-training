# Blackwater across the bridge: write share_value and market_implied_ev to Tobias's specification.
# In your workspace: balance_sheet.csv and bkl_notes_fy2025.json.

import json

import pandas as pd

balance_sheet = pd.read_csv("balance_sheet.csv")
with open("bkl_notes_fy2025.json", encoding="utf-8") as handle:
    notes = json.load(handle)

print(notes["options"])

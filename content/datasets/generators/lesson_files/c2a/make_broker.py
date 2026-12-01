"""Build C2.2 apply's broker export of Mersey Grid's balance sheet from v1/finance."""
import csv, io
from ref import bs

LINES = ["cash_m", "receivables_m", "inventory_m", "other_current_assets_m", "total_current_assets_m",
         "property_plant_equipment_m", "intangible_assets_m", "other_non_current_assets_m", "total_assets_m",
         "payables_m", "short_term_debt_m", "other_current_liabilities_m", "total_current_liabilities_m",
         "long_term_debt_m", "other_non_current_liabilities_m", "total_liabilities_m",
         "share_capital_m", "retained_earnings_m", "total_equity_m"]
msg = bs[(bs.ticker == "MSG") & (bs.fiscal_year >= 2021)].set_index("fiscal_year")
years = list(msg.index)
out = io.StringIO()
w = csv.writer(out, lineterminator="\n")
out.write("Mersey Grid Ltd. Consolidated balance sheet at 31 December. ZAR millions. Source: broker research export.\n")
w.writerow(["line"] + [f"FY{y}" for y in years])
label = {"long_term_debt_m": " Long_Term_Debt_m", "intangible_assets_m": "Intangible_assets_m "}
for line in LINES:
    vals = []
    for y in years:
        v = float(msg.loc[y, line])
        if line == "total_liabilities_m" and y == 2023:
            v = 39883.10   # transposed digits: the file says 39,883.01
        vals.append(f"{v:,.2f}")
    w.writerow([label.get(line, line)] + vals)
    if line == "total_current_liabilities_m":   # page break: the last line repeats at the top of the next page
        w.writerow([label.get(line, line)] + vals)
open("/Users/wiaanjvr/Documents/quant-training/content/lessons/C2/C2.2/apply/files/mersey_grid_broker.csv", "w").write(out.getvalue())
print(out.getvalue())
print(msg.loc[2023, "total_liabilities_m"])

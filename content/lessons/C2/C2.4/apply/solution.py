import matplotlib.pyplot as plt
import pandas as pd


def bank_dupont(banks, year):
    """Net margin, asset turnover, ROA, equity multiplier, ROE and the asset loss that wipes out equity."""
    rows = banks[banks["fiscal_year"] == year].set_index("ticker").sort_index()
    table = pd.DataFrame(index=rows.index)
    table["net_margin"] = rows["net_income_m"] / rows["revenue_m"]
    table["asset_turnover"] = rows["revenue_m"] / rows["total_assets_m"]
    table["roa"] = table["net_margin"] * table["asset_turnover"]
    table["equity_multiplier"] = rows["total_assets_m"] / rows["total_equity_m"]
    table["roe"] = table["roa"] * table["equity_multiplier"]
    table["loss_to_wipe_out"] = 1 / table["equity_multiplier"]          # equity / assets
    return table


def equity_lost(banks, year, asset_loss):
    """Share of each bank's equity destroyed by a fall of asset_loss in the value of its assets, at most 1."""
    multiplier = bank_dupont(banks, year)["equity_multiplier"]
    return (asset_loss * multiplier).clip(upper=1.0)


def leverage_chart(table):
    """Return on assets and equity multiplier, side by side, bars from zero."""
    fig, (left, right) = plt.subplots(1, 2, figsize=(9, 4))
    left.bar(table.index, table["roa"])
    left.set_title("Return on assets")
    left.set_ylabel("Net income / total assets")
    left.set_ylim(bottom=0)
    right.bar(table.index, table["equity_multiplier"])
    right.set_title("Equity multiplier")
    right.set_ylabel("Total assets / total equity")
    right.set_ylim(bottom=0)
    return fig


banks = pd.read_csv("two_banks.csv")
table = bank_dupont(banks, 2025)
print(table.round(4).to_string())
print("Share of equity lost if assets fall 3%:", equity_lost(banks, 2025, 0.03).round(2).to_dict())
leverage_chart(table)

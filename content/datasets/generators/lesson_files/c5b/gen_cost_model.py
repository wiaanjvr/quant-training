"""The firm's cost table (c5_definitions.md section 9), from v1/environments/liquidity_crisis: per ticker the median quoted
spread and daily volume over that history's bull and calm days ("normal") and over its bear days ("crisis"). Writes
cost_model.csv into every C5.7 and C5.P1 folder that ships it, and prints the summary the lessons quote."""
from c5b_common import LESSONS, cost_model, one_way_cost

TARGETS = ["C5.7/files", "C5.7/implement/files", "C5.7/apply/files", "C5.7/master/files",
           "C5.P1/part2/files", "C5.P1/part3/files"]

if __name__ == "__main__":
    cm = cost_model()
    print(cm.describe())
    ratio = (cm.crisis_spread_bps / cm.spread_bps)
    print("crisis / normal spread: median", ratio.median(), "volume ratio median", (cm.crisis_volume / cm.volume).median())
    usd = cm[cm.currency == "USD"]
    print("USD one-way cost bps: min", one_way_cost(usd.spread_bps).min() * 1e4, "max", one_way_cost(usd.spread_bps).max() * 1e4)
    for t in TARGETS:
        folder = LESSONS / t
        folder.mkdir(parents=True, exist_ok=True)
        cm.to_csv(folder / "cost_model.csv")
    print("written to", len(TARGETS), "folders")

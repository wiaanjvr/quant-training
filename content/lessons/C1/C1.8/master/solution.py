import csv


def load_gold(path):
    """date -> gold price, USD per troy ounce, from commodities.csv."""
    with open(path, newline="", encoding="utf-8") as handle:
        return {row["date"]: float(row["price_usd"]) for row in csv.DictReader(handle) if row["commodity"] == "gold"}


def load_usd_per_gbp(path):
    """date -> US dollars per pound, from fx_rates.csv."""
    with open(path, newline="", encoding="utf-8") as handle:
        return {row["date"]: float(row["usd_per_unit"]) for row in csv.DictReader(handle) if row["currency"] == "GBP"}


def margin_account(gold, usd_per_gbp, start, end, contracts, initial=12_000.0, maintenance=10_800.0, size=100):
    """A futures margin account day by day: calls in USD and GBP, equity, profit and leverage."""
    days = [day for day in sorted(gold) if start <= day <= end]
    deposit = initial * abs(contracts)
    floor = maintenance * abs(contracts)
    equity = deposit
    calls = []
    for yesterday, today in zip(days, days[1:]):
        equity += (gold[today] - gold[yesterday]) * size * contracts
        if equity < floor:
            call = deposit - equity
            calls.append((today, call, call / usd_per_gbp[today]))
            equity += call
    pnl = (gold[days[-1]] - gold[days[0]]) * size * contracts
    notional = gold[days[0]] * size * abs(contracts)
    return {
        "calls": calls,
        "called_usd": sum(usd for _, usd, _ in calls),
        "called_gbp": sum(gbp for _, _, gbp in calls),
        "equity": equity,
        "pnl": pnl,
        "notional": notional,
        "leverage": notional / deposit,
        "gold_return": gold[days[-1]] / gold[days[0]] - 1,
        "loss_on_deposit": pnl / deposit,
    }


gold = load_gold("commodities.csv")
usd_per_gbp = load_usd_per_gbp("fx_rates.csv")
account = margin_account(gold, usd_per_gbp, "2025-09-08", "2026-01-02", 3)
for day, usd, gbp in account["calls"]:
    print(f"{day}: margin call USD {usd:,.2f} (GBP {gbp:,.2f})")
print(f"Leverage {account['leverage']:.1f}, gold {account['gold_return']:+.1%}, "
      f"profit and loss {account['loss_on_deposit']:+.0%} of the deposit")

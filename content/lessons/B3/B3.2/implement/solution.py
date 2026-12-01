import pandas as pd

index_level = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
funds = pd.read_csv("fund_prices.csv", parse_dates=["date"])
sgbe_nav = funds[funds["fund_id"] == "SGBE"].set_index("date")["nav"]


def daily_falls(levels):
    """Boolean Series by date: True where the simple daily return is below zero. The first date is dropped."""
    return levels.pct_change().iloc[1:] < 0


def conditional(event, given):
    """P(event | given) as a frequency over the days in the two Series.

    Conditioning makes `given` the sample space: the share of its days on which `event` also happened.
    """
    n_given = given.sum()
    if n_given == 0:
        raise ValueError("cannot condition on an event that never happened")
    return float((event & given).sum() / n_given)


def independence_gap(a, b):
    """P(a and b) - P(a) P(b): zero when the events are independent."""
    return float((a & b).mean() - a.mean() * b.mean())


def lift(event, given):
    """P(event | given) / P(event): 1 for independence, above 1 when the events come together."""
    return conditional(event, given) / float(event.mean())


equity_fell = daily_falls(index_level)
bond_fell = daily_falls(sgbe_nav)
print(f"P(bond fell)                = {bond_fell.mean():.3f} over {len(bond_fell)} days")
print(f"P(bond fell | equity fell)  = {conditional(bond_fell, equity_fell):.3f} over {equity_fell.sum()} days")
print(f"P(equity fell | bond fell)  = {conditional(equity_fell, bond_fell):.3f} over {bond_fell.sum()} days")
print(f"Gap from independence       = {independence_gap(bond_fell, equity_fell):.4f}")
print(f"Lift                        = {lift(bond_fell, equity_fell):.2f}")

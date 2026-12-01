# Sixty-four bonds in one column: risk_table, shock_table, needs_repricing and WORST_FIRST_ORDER.
import pandas as pd

from bond_tools import bond_yield, schedule


def price(y, times, flows, m):
    return float((flows * (1 + y / m) ** (-m * times)).sum())


def slope(y, times, flows, m):
    """P'(y), from the chain rule."""
    return float((-times * flows * (1 + y / m) ** (-m * times - 1)).sum())


def curvature(y, times, flows, m):
    """P''(y), from the chain rule applied twice."""
    return float((times * (times + 1 / m) * flows * (1 + y / m) ** (-m * times - 2)).sum())


def _bonds(bonds):
    """Each bond's id, schedule, frequency and yield at its dirty price."""
    for bond in bonds.itertuples():
        frequency = int(bond.coupons_per_year)
        times, flows, accrued = schedule(bond.coupon_rate, frequency, bond.maturity_date, bond.price_date)
        yield_ = bond_yield(bond.clean_price + accrued, times, flows, frequency)
        yield bond.bond_id, times, flows, frequency, yield_


def risk_table(bonds):
    """Yield, dirty price, modified duration and convexity of every bond."""
    rows = []
    for bond_id, times, flows, frequency, y in _bonds(bonds):
        value = price(y, times, flows, frequency)
        rows.append({"bond_id": bond_id, "yield": y, "dirty_price": value,
                     "modified_duration": -slope(y, times, flows, frequency) / value,
                     "convexity": curvature(y, times, flows, frequency) / value})
    return pd.DataFrame(rows).set_index("bond_id")


def shock_table(bonds, shock):
    """Proportional price change of every bond under a parallel shock: Taylor to first and second order, and repriced."""
    rows = []
    for bond_id, times, flows, frequency, y in _bonds(bonds):
        value = price(y, times, flows, frequency)
        duration = -slope(y, times, flows, frequency) / value
        convexity = curvature(y, times, flows, frequency) / value
        first = -duration * shock
        rows.append({"bond_id": bond_id, "first_order": first, "second_order": first + 0.5 * convexity * shock**2,
                     "repriced": price(y + shock, times, flows, frequency) / value - 1})
    return pd.DataFrame(rows).set_index("bond_id")


def needs_repricing(bonds, shock, tolerance):
    """Bonds whose second-order estimate misses the repriced change by more than `tolerance`, sorted."""
    table = shock_table(bonds, shock)
    gap = (table["second_order"] - table["repriced"]).abs()
    return sorted(gap.index[gap > tolerance])


bonds = pd.read_csv("bonds.csv")
print(risk_table(bonds).round(4).head(8))
at_200 = shock_table(bonds, 0.02)
WORST_FIRST_ORDER = (at_200["first_order"] - at_200["repriced"]).abs().idxmax()
print("Needs repricing at +100bp:", needs_repricing(bonds, 0.01, 0.001))
print("Needs repricing at +200bp:", needs_repricing(bonds, 0.02, 0.001))
print("Worst first-order estimate at +200bp:", WORST_FIRST_ORDER)

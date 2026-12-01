import csv


def npv(rate, flows):
    """Net present value of year-end flows: flows[t] at the end of year t."""
    return sum(flow / (1 + rate) ** t for t, flow in enumerate(flows))


def irr(flows, low=-0.99, high=10.0, tolerance=1e-10):
    """The rate at which npv is zero, by bisection; ValueError if the bracket holds no root."""
    npv_low, npv_high = npv(low, flows), npv(high, flows)
    if npv_low * npv_high > 0:
        raise ValueError("the NPV does not change sign between the bracket's ends: no IRR there")
    while high - low > tolerance:
        mid = (low + high) / 2
        npv_mid = npv(mid, flows)
        if (npv_mid > 0) == (npv_low > 0):
            low, npv_low = mid, npv_mid
        else:
            high = mid
    return (low + high) / 2


def load_statement(path):
    """Rows in file order: year (int), called, distributed and nav (floats)."""
    with open(path, newline="", encoding="utf-8") as handle:
        return [
            {"year": int(row["year"]), "called": float(row["called"]),
             "distributed": float(row["distributed"]), "nav": float(row["nav"])}
            for row in csv.DictReader(handle)
        ]


def j_curve(statement):
    """One dict per year: year, cumulative, dpi, tvpi and irr (None for the first year)."""
    net = [row["distributed"] - row["called"] for row in statement]
    rows = []
    running = paid_in = paid_out = 0.0
    for k, row in enumerate(statement):
        running += net[k]
        paid_in += row["called"]
        paid_out += row["distributed"]
        rate = None if k == 0 else irr(net[:k] + [net[k] + row["nav"]])
        rows.append({
            "year": row["year"],
            "cumulative": running,
            "dpi": paid_out / paid_in,
            "tvpi": (paid_out + row["nav"]) / paid_in,
            "irr": rate,
        })
    return rows


def summary(statement, commitment):
    """Totals, unfunded commitment, multiples, IRR, trough and break-even year."""
    curve = j_curve(statement)
    paid_in = sum(row["called"] for row in statement)
    trough = min(curve, key=lambda row: row["cumulative"])
    breakeven = next((row["year"] for row in curve if row["cumulative"] >= 0), None)
    return {
        "paid_in": paid_in,
        "distributed": sum(row["distributed"] for row in statement),
        "nav": statement[-1]["nav"],
        "unfunded": commitment - paid_in,
        "dpi": curve[-1]["dpi"],
        "tvpi": curve[-1]["tvpi"],
        "irr": curve[-1]["irr"],
        "trough_year": trough["year"],
        "trough": trough["cumulative"],
        "breakeven_year": breakeven,
    }


statement = load_statement("kingsbridge_annual.csv")
for row in j_curve(statement):
    rate = "n/a" if row["irr"] is None else f"{row['irr']:+.1%}"
    print(row["year"], f"cumulative GBP {row['cumulative']:,.0f}", f"TVPI {row['tvpi']:.2f}", f"IRR {rate}")
print(summary(statement, 10_000_000))

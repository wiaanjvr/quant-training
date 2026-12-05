def bond_book(bonds, pd_table, recovery=0.40):
    """DV01 and one-year expected loss of a bond list, in euros."""
    value = bonds["face"] * bonds["dirty"] / 100 * bonds["eur_per_unit"]
    pd_1y = bonds["rating"].map(pd_table)
    return {"dv01": float((bonds["duration"] * value * 1e-4).sum()),
            "expected_loss": float((pd_1y * (value - recovery * bonds["face"] * bonds["eur_per_unit"])).sum())}

def lot_order(lots, current_price):
    """Order a holding's lots by the firm's positive-gain tax and acquisition date."""
    return [row[0] for row in sorted(lots, key=lambda row: (max(0.0, current_price - row[2]), row[0]))]


print(lot_order([("2021", 10, 40.0), ("2023", 5, 120.0), ("2022", 8, 80.0)], 100.0))

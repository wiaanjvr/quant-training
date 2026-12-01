"""Readers for the firm's market data files (v1), as the earlier modules built them."""
import csv


def closes(path, on):
    """{ticker: close} on the date `on`, from prices.csv (date,ticker,close,volume)."""
    with open(path, newline="", encoding="utf-8") as handle:
        return {row["ticker"]: float(row["close"]) for row in csv.DictReader(handle) if row["date"] == on}


def fx(path, on):
    """{currency: US dollars per unit} on the date `on`, from fx_rates.csv, with "USD": 1.0 added."""
    with open(path, newline="", encoding="utf-8") as handle:
        rates = {row["currency"]: float(row["usd_per_unit"]) for row in csv.DictReader(handle) if row["date"] == on}
    if not rates:
        raise ValueError(f"no exchange rates in {path} for {on}")
    rates["USD"] = 1.0
    return rates


def funds(funds_path, prices_path, on):
    """{fund_id: {"structure", "currency", "ongoing_charge", "nav", "market_price"}} on the date `on`.

    market_price is None for open-ended funds, which deal only at NAV."""
    with open(funds_path, newline="", encoding="utf-8") as handle:
        out = {
            row["fund_id"]: {"structure": row["structure"], "currency": row["currency"],
                             "ongoing_charge": float(row["ongoing_charge"]), "nav": None, "market_price": None}
            for row in csv.DictReader(handle)
        }
    with open(prices_path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["date"] == on and row["fund_id"] in out:
                out[row["fund_id"]]["nav"] = float(row["nav"])
                out[row["fund_id"]]["market_price"] = float(row["market_price"]) if row["market_price"] else None
    return out


def bonds(path):
    """{bond_id: row} from bonds.csv, with coupon_rate and clean_price as floats and coupons_per_year an int."""
    out = {}
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            row["coupon_rate"] = float(row["coupon_rate"])
            row["coupons_per_year"] = int(row["coupons_per_year"])
            row["clean_price"] = float(row["clean_price"])
            out[row["bond_id"]] = row
    return out


def average_daily_volume(path, ticker, end, days=20):
    """Mean daily volume of ticker over the last `days` trading days up to and including `end` (C1.3)."""
    with open(path, newline="", encoding="utf-8") as handle:
        volumes = [int(row["volume"]) for row in csv.DictReader(handle) if row["ticker"] == ticker and row["date"] <= end]
    window = volumes[-days:]
    return sum(window) / len(window)

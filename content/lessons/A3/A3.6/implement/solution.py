import pandas as pd

STATEMENT = "custodian_positions_2026-10-31.csv"
RENAME = {
    "Account": "account",
    "Ticker": "ticker",
    "Security Name": "name",
    "Currency": "currency",
    "Quantity": "quantity",
    "Average Cost": "average_cost",
    "Price": "price",
    "Market Value": "market_value",
    "Price Date": "price_date",
}


def load_positions(path):
    """Return (positions, control_total): the statement cleaned, and the TOTAL line's quantity as an int."""
    raw = pd.read_csv(path, skiprows=2, thousands=",")    # 'n/a' is already in pandas' list of missing markers
    is_total = raw["Account"] == "TOTAL"
    control_total = int(raw.loc[is_total, "Quantity"].iloc[0])

    positions = raw[~is_total].rename(columns=RENAME)      # by name, so a moved column cannot be mislabelled
    positions["ticker"] = positions["ticker"].str.strip().str.upper()
    positions["price_date"] = pd.to_datetime(positions["price_date"], format="%d/%m/%Y")
    positions["quantity"] = positions["quantity"].astype("int64")
    positions = positions.drop_duplicates()     # after cleaning, so that 'bmh' and 'BMH' would match too
    return positions.reset_index(drop=True), control_total


def firm_closes(prices, date):
    """The firm's closing prices on `date` as a Series indexed by ticker."""
    on_date = prices[pd.to_datetime(prices["date"]) == pd.Timestamp(date)]
    return on_date.set_index("ticker")["close"]


def fill_prices(positions, closes):
    """A new table with missing prices taken from `closes`, market values recomputed, and price_source."""
    result = positions.copy()
    was_missing = result["price"].isna()                 # decide before filling, or the evidence is gone
    result["price"] = result["price"].fillna(result["ticker"].map(closes))
    filled = was_missing & result["price"].notna()
    result.loc[filled, "market_value"] = result.loc[filled, "quantity"] * result.loc[filled, "price"]
    result["price_source"] = "custodian"
    result.loc[filled, "price_source"] = "firm"
    result.loc[result["price"].isna(), "price_source"] = "missing"
    return result


def check_positions(positions, control_total):
    """The statement's data contract: one assert with a message per rule."""
    assert not positions.duplicated(["account", "ticker"]).any(), "an account holds the same ticker twice"
    total = positions["quantity"].sum()
    assert total == control_total, f"quantities add up to {total:,}, but the control total is {control_total:,}"
    assert (positions["quantity"] > 0).all(), "a quantity is zero or negative"
    assert positions["ticker"].str.fullmatch("[A-Z]{3,4}").all(), "a ticker is not three or four capital letters"
    assert positions["price"].notna().all(), f"{positions['price'].isna().sum()} positions have no price"


# Try your functions here. Run executes this file; Submit assesses the functions.
positions, control_total = load_positions(STATEMENT)
print(len(positions), "positions; control total", f"{control_total:,}")
print(positions[positions["price"].isna()][["account", "ticker", "quantity"]])
closes = firm_closes(pd.read_csv("prices.csv"), "2026-10-30")
priced = fill_prices(positions, closes)
print(priced["price_source"].value_counts())
check_positions(priced, control_total)
print("Contract holds.")

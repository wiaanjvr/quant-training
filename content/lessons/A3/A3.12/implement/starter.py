import json

import polars as pl


def fee_schedule(manifest_path):
    """The manifest's fee schedule as a DataFrame: segment, account_type, bps."""
    # Replace the line below.
    return pl.DataFrame({"segment": [], "account_type": [], "bps": []})


def fee_rows(transactions):
    """The FEE rows with the cash held just before each one (lazy)."""
    return transactions


def holdings_value(transactions, fees, prices):
    """Market value of each account's shares at the close on each of its fee dates (lazy)."""
    return fees


def fee_run(transactions, prices, accounts, clients, schedule):
    """Every quarterly fee recomputed from the ledger, beside the fee actually charged."""
    return pl.DataFrame()


# Scratch area: the run, and the reconciliation.
transactions = pl.scan_parquet("transactions.parquet")
prices = pl.scan_parquet("prices.parquet")
accounts = pl.read_csv("accounts.csv", try_parse_dates=True)
clients = pl.read_csv("clients.csv", try_parse_dates=True)
schedule = fee_schedule("manifest.json")

run = fee_run(transactions, prices, accounts, clients, schedule)
print(run.head())

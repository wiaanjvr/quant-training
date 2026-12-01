import polars as pl


def revenue_by_adviser(transactions, accounts, clients, fx_rates):
    """Fee revenue per calendar quarter and adviser, in US dollars, rounded to the cent.

    Raises ValueError if a fee in a currency other than USD has no exchange rate for its date.
    """
    rates = fx_rates.lazy().select(pl.col("date").str.to_date(), pl.col("currency").cast(pl.String), "usd_per_unit")
    fees = (
        transactions.lazy()
        .filter(pl.col("type").cast(pl.String) == "FEE")
        .select(
            pl.col("account_id").cast(pl.String),
            "date",
            pl.col("currency").cast(pl.String),
            (-pl.col("amount")).alias("fee"),
        )
        .join(accounts.lazy().select("account_id", "client_id"), on="account_id")
        .join(clients.lazy().select("client_id", "adviser"), on="client_id")
        .join(rates, on=["date", "currency"], how="left")
        .with_columns(
            pl.when(pl.col("currency") == "USD").then(pl.lit(1.0)).otherwise(pl.col("usd_per_unit")).alias("usd_per_unit")
        )
        .collect()
    )
    missing = fees.filter(pl.col("usd_per_unit").is_null())
    if missing.height:
        first = missing.row(0, named=True)
        raise ValueError(f"no {first['currency']} rate on {first['date']} for {missing.height} fee(s)")
    return (
        fees.with_columns(pl.format("{}Q{}", pl.col("date").dt.year(), pl.col("date").dt.quarter()).alias("quarter"))
        .group_by("quarter", "adviser")
        .agg(
            pl.col("account_id").n_unique().cast(pl.Int64).alias("accounts"),
            (pl.col("fee") * pl.col("usd_per_unit")).sum().round(2).alias("fees_usd"),
        )
        .sort("quarter", "adviser")
    )


# Scratch area.
transactions = pl.scan_parquet("transactions.parquet")
accounts = pl.read_csv("accounts.csv")
clients = pl.read_csv("clients.csv")
fx_rates = pl.read_csv("fx_rates.csv")
revenue = revenue_by_adviser(transactions, accounts, clients, fx_rates)
print(revenue.filter(pl.col("quarter") == "2026Q3"))
print("Total fee revenue, USD:", round(revenue["fees_usd"].sum(), 2))

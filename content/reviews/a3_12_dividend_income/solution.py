import polars as pl


def dividend_income(transactions):
    """Dividends received per calendar year and currency, with the number of companies that paid."""
    return (
        transactions.filter(pl.col("type") == "DIVIDEND")
        .with_columns(pl.col("date").dt.year().cast(pl.Int64).alias("year"))
        .group_by("year", "currency")
        .agg(
            pl.col("amount").sum().round(2).alias("income"),
            pl.col("ticker").n_unique().cast(pl.Int64).alias("payers"),
        )
        .sort("year", "currency")
    )

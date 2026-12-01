import datetime as dt
from pathlib import Path

import polars as pl
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.csv as pacsv
import pyarrow.parquet as pq

SCHEMA = pa.schema([("date", pa.date32()), ("ticker", pa.string()), ("close", pa.float64()), ("volume", pa.int64())])


def load_prices(csv_path):
    """The vendor's CSV as an Arrow table with an explicit schema: nothing is left to type inference."""
    options = pacsv.ConvertOptions(column_types={field.name: field.type for field in SCHEMA})
    table = pacsv.read_csv(csv_path, convert_options=options)
    return table.select(SCHEMA.names).cast(SCHEMA)


def write_lake(table, root):
    """Write one zstd Parquet file per year under root/year=YYYY/, sorted, with one row group per month.

    The file name is fixed, so a second run replaces each file instead of adding another beside it.
    """
    table = table.select(SCHEMA.names).sort_by([("date", "ascending"), ("ticker", "ascending")])
    years = pc.year(table["date"])
    months = pc.strftime(table["date"], format="%Y-%m")
    for year in sorted(set(years.to_pylist())):
        in_year = pc.equal(years, year)
        rows = table.filter(in_year)
        row_months = months.filter(in_year)
        folder = Path(root) / f"year={year}"
        folder.mkdir(parents=True, exist_ok=True)
        with pq.ParquetWriter(folder / "prices.parquet", SCHEMA, compression="zstd") as writer:
            for month in sorted(set(row_months.to_pylist())):
                writer.write_table(rows.filter(pc.equal(row_months, month)))  # one call, one row group


def read_window(root, start, end, columns):
    """Prices dated start..end inclusive, only the named columns, sorted by date then ticker.

    The filter on the partition column `year` lets the reader skip whole files; the filter on `date` then
    skips row groups by their statistics, and rows within the groups it reads.
    """
    filters = [
        ("year", ">=", start.year),
        ("year", "<=", end.year),
        ("date", ">=", start),
        ("date", "<=", end),
    ]
    needed = list(dict.fromkeys(["date", "ticker", *columns]))
    try:
        table = pq.read_table(root, columns=needed, filters=filters, partitioning="hive")
    except FileNotFoundError:
        table = SCHEMA.empty_table().select(needed)
    table = table.sort_by([("date", "ascending"), ("ticker", "ascending")])
    return table.select(list(columns))


def to_polars(table):
    """The same data as a Polars DataFrame. Polars is built on Arrow, so numeric buffers are shared, not copied."""
    return pl.from_arrow(table)


if __name__ == "__main__":
    prices = load_prices("prices.csv")
    print(prices.schema)
    write_lake(prices, "lake")
    for path in sorted(Path("lake").rglob("*.parquet")):
        meta = pq.read_metadata(path)
        print(path, meta.num_rows, "rows,", meta.num_row_groups, "row groups,", path.stat().st_size, "bytes")
    march = read_window("lake", dt.date(2025, 3, 1), dt.date(2025, 3, 31), ["date", "ticker", "close"])
    print(march.num_rows, "prices in March 2025")
    print(to_polars(march).head())

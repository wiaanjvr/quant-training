import pyarrow.parquet as pq


def columns_bytes(path, columns):
    """Compressed bytes a reader fetches to read `columns` of every row of the Parquet file at `path`."""
    ...

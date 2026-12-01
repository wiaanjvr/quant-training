import pyarrow.parquet as pq


def columns_bytes(path, columns):
    """Compressed bytes a reader fetches to read `columns` of every row of the Parquet file at `path`.

    Raises KeyError for a name that is not a column of the file.
    """
    meta = pq.read_metadata(path)
    wanted = set(columns)
    for name in wanted:
        if name not in meta.schema.names:
            raise KeyError(name)
    total = 0
    for i in range(meta.num_row_groups):
        group = meta.row_group(i)
        for j in range(group.num_columns):
            if group.column(j).path_in_schema in wanted:
                total += group.column(j).total_compressed_size
    return total


if __name__ == "__main__":
    print(columns_bytes("transactions.parquet", ["account_id", "date", "type", "amount"]))

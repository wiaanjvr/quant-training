import os
import tempfile

import pyarrow.parquet as pq

from qcheck import check, expect

# transactions.parquet has one row group; these are its compressed column chunks.
CHUNKS = {
    "transaction_id": 13651, "account_id": 5218, "date": 4567, "type": 1712, "ticker": 4366,
    "quantity": 9774, "price": 16311, "amount": 36798, "currency": 1407,
}


def several_groups():
    """The ledger rewritten with row groups of 1,000 rows, in a fresh folder."""
    path = os.path.join(os.path.relpath(tempfile.mkdtemp(dir=".")), "ledger.parquet")
    pq.write_table(pq.read_table("transactions.parquet"), path, row_group_size=1000, compression="zstd")
    meta = pq.read_metadata(path)
    want = sum(
        meta.row_group(i).column(j).total_compressed_size
        for i in range(meta.num_row_groups)
        for j in range(meta.num_columns)
        if meta.row_group(i).column(j).path_in_schema in ("date", "amount")
    )
    return path, want


@check("Camille's four columns cost the sum of their chunks", concept="sql.parquet",
       feedback="Add `total_compressed_size` of the named columns' chunks; the file size counts columns the query never reads.")
def camille(s):
    columns = ["account_id", "date", "type", "amount"]
    s.expect_call("columns_bytes", "transactions.parquet", columns, returns=sum(CHUNKS[c] for c in columns))


@check("One column alone, and every column", concept="sql.parquet")
def single_and_all(s):
    s.expect_call("columns_bytes", "transactions.parquet", ["price"], returns=CHUNKS["price"])
    s.expect_call("columns_bytes", "transactions.parquet", list(CHUNKS), returns=sum(CHUNKS.values()))


@check("A repeated name is read once", category="edge", concept="sql.parquet")
def repeated(s):
    s.expect_call("columns_bytes", "transactions.parquet", ["amount", "amount", "date"], returns=CHUNKS["amount"] + CHUNKS["date"])


@check("Every row group is counted", category="edge", concept="sql.parquet",
       feedback="A file can have many row groups, each with its own chunk of every column. Loop over all of them, "
       "not only `row_group(0)`.")
def all_groups(s):
    path, want = several_groups()
    s.expect_call("columns_bytes", path, ["date", "amount"], returns=want)


@check("An unknown column raises KeyError naming it", category="edge", concept="sql.parquet")
def unknown(s):
    error = expect.raises(KeyError, s.fn("columns_bytes"), "transactions.parquet", ["amount", "fee_rate"],
                          what="columns_bytes('transactions.parquet', ['amount', 'fee_rate'])")
    expect.true("fee_rate" in str(error), "The KeyError should name the missing column, `fee_rate`.")

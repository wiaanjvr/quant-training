import os

from qcheck import check, expect

DATE_AND_CLOSE = 3323 + 133497


@check("two columns read, and their bytes measured from the footer")
def e1(s):
    closes = s.var("closes")
    expect.true(
        getattr(closes, "column_names", None) == ["date", "close"],
        "`closes` should be the table read with `columns=[\"date\", \"close\"]`",
    )
    needed = s.var("needed_bytes")
    expect.true(
        isinstance(needed, int) and needed == DATE_AND_CLOSE,
        "`needed_bytes` should add up `total_compressed_size` of the date and close chunks in `group`",
    )


@check("a file with monthly row groups was written and its statistics read")
def e2(s):
    expect.true(os.path.exists("monthly.parquet"), "write `monthly.parquet` with `row_group_size=1260`")
    small = s.var("small")
    expect.true(getattr(small, "num_row_groups", 0) >= 30, "`small` should be `pq.read_metadata(\"monthly.parquet\")`")


@check("compression and dictionary encoding switched off")
def e3(s):
    plain = s.var("plain_bytes")
    expect.true(
        isinstance(plain, int) and plain > 1_000_000,
        "`plain_bytes` should be the size of `plain.parquet`, written with `compression=\"none\", use_dictionary=False`",
    )


@check("numbers crossed without a copy; text could not")
def e4(s):
    expect.true(s.has("close_view"), "set `close_view` from `table[\"close\"].chunk(0).to_numpy(zero_copy_only=True)`")
    expect.true(
        s.error is not None and s.error.get("type") == "ArrowInvalid",
        "then ask for `table[\"ticker\"]` the same way, with `zero_copy_only=True`",
    )

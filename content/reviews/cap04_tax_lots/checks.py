from qcheck import check, expect


@check("A loss lot is sold before a gain lot", concept="opt.tax_aware",
       feedback="The firm's simplified rule gives a loss zero tax, never a negative credit. Positive gains sort afterwards.")
def loss_first(s):
    lots = [("2021-01-04", 10, 70.0), ("2023-02-09", 5, 130.0)]
    got = s.call("lot_order", lots, 100.0)
    expect.equal(got, ["2023-02-09", "2021-01-04"], what="tax lot order")


@check("Quantity does not change the per-share ordering", concept="fin.trading_costs",
       feedback="Sort by tax per share, then acquisition date. Quantity matters when enough shares must be sold, not here.")
def quantity(s):
    lots = [("2022-04-02", 1_000, 80.0), ("2024-03-15", 1, 90.0)]
    got = s.call("lot_order", lots, 100.0)
    expect.equal(got, ["2024-03-15", "2022-04-02"], what="quantity-independent tax order")


@check("Equal gains use acquisition date as a stable tie-break", category="edge", concept="opt.tax_aware",
       feedback="The caller can reconstruct a deterministic transaction order only if exact ties have a specified key.")
def tie(s):
    lots = [("2024-01-02", 10, 160.0), ("2020-05-01", 20, 120.0)]
    got = s.call("lot_order", lots, 100.0)
    expect.equal(got, ["2020-05-01", "2024-01-02"], what="two zero-tax lots ordered by date")


@check("The caller's list is unchanged", category="quality", concept="se.assertions",
       feedback="`sorted` returns a new list; `list.sort` would change the account records supplied by the caller.")
def no_mutation(s):
    lots = [("2021", 10, 50.0), ("2022", 10, 90.0)]
    s.expect_no_mutation("lot_order", lots, 100.0)

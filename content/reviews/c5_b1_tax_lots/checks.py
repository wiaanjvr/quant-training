import pandas as pd

from qcheck import check, expect


LOTS = pd.DataFrame(
    [
        ("ALD", "2022-01-10", 10.0, 50.0),
        ("ALD", "2023-02-10", 10.0, 70.0),
        ("ALD", "2024-03-10", 10.0, 90.0),
    ],
    columns=["ticker", "acquired", "quantity", "cost"],
)


@check("Highest-basis lots first", concept="opt.tax_aware",
       feedback="For the same share and proceeds, a higher basis creates less positive gain. Start with that lot and "
       "then use the next, allowing a fractional quantity.")
def cheapest_lots(s):
    got = s.call("sale_lots", LOTS, 100.0, 1500.0, 0.20)
    sales = got["sales"]
    expect.equal(list(sales["acquired"]), ["2024-03-10", "2023-02-10"], what="sale_lots(...)[sales].acquired")
    expect.seq_close(sales["quantity"].to_numpy(float), [10.0, 5.0], tol=1e-9, what="sale_lots(...) quantities")
    expect.close(got["tax"], 50.0, kind="money", what="sale_lots(...)[tax]")


@check("Loss lots earn no tax credit", category="edge", concept="opt.cost_aware_objective",
       feedback="The simplified rule takes max(price - cost, 0) lot by lot. A loss-lot's negative gain is zero, not a "
       "credit that can offset another lot.")
def losses(s):
    lots = pd.concat([LOTS.iloc[:0], pd.DataFrame(
        [("ALD", "2021-01-01", 10.0, 120.0)], columns=LOTS.columns
    )], ignore_index=True)
    got = s.call("sale_lots", lots, 100.0, 500.0, 0.25)
    expect.close(got["tax"], 0.0, kind="money", what="tax on a lot sold at a loss")


@check("Not enough shares is infeasible", hidden=True, concept="opt.tax_aware",
       feedback="Required quantity is value divided by price. If it exceeds every lot, report infeasibility rather than "
       "selling shares that are not in the book.")
def impossible(s):
    err = expect.raises(ValueError, s.fn("sale_lots"), LOTS, 100.0, 5000.0, 0.2,
                        what="sale_lots(... more than the book)")
    expect.true(str(err).lower().startswith("infeasible"), "The error should begin 'infeasible'.")

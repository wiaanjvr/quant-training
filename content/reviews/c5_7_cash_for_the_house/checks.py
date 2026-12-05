from scipy.optimize import linprog

from qcheck import check, expect

LOTS = [(3.10, 60000), (5.20, 40000), (4.10, 50000), (4.95, 30000)]


def reference(lots, price, amount, rate):
    """Independent: the least-tax sale as a linear programme over the shares sold from each lot."""
    c = [rate * max(0.0, price - cost) for cost, _ in lots]
    res = linprog(c, A_eq=[[1.0] * len(lots)], b_eq=[amount / price], bounds=[(0, q) for _, q in lots], method="highs")
    return float(res.fun)


@check("The house: GBP 600,000 at 4.80", concept="opt.tax_aware",
       feedback="Each lot's tax per share is fixed, so sell the lots with the smallest tax per share first: losses (none), "
       "then the highest cost.")
def house(s):
    expect.close(s.call("least_tax_sale", LOTS, 4.80, 600000, 0.20), reference(LOTS, 4.80, 600000, 0.20), tol=1e-6,
                 what="least_tax_sale(lots, 4.80, 600000, 0.20)")


@check("A small sale realises nothing", category="edge", concept="opt.tax_aware",
       feedback="A sale the loss lots can cover realises no gain, so no tax.")
def small(s):
    expect.close(s.call("least_tax_sale", LOTS, 4.80, 150000, 0.20), 0.0, tol=1e-9, what="least_tax_sale(lots, 4.80, 150000, 0.20)")


@check("Other prices and amounts", concept="opt.tax_aware",
       feedback="At a higher price every lot may carry a gain; the order is still highest cost first.")
def others(s):
    for price, amount in ((6.00, 900000), (4.00, 300000), (5.00, 820000)):
        expect.close(s.call("least_tax_sale", LOTS, price, amount, 0.20), reference(LOTS, price, amount, 0.20), tol=1e-6,
                     what=f"least_tax_sale(lots, {price}, {amount}, 0.20)")

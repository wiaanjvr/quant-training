import numpy as np

from qcheck import check, expect

PAYMENTS = [("2027-01-06", 16_000.00), ("2027-04-20", 16_000.00), ("2027-09-01", 16_500.00)]


def reference(payments, rate, today, basis):
    days = [int((np.datetime64(d) - np.datetime64(today)).astype(int)) for d, _ in payments]
    return float(sum(a / (1 + rate * n / basis) for (_, a), n in zip(payments, days)))


@check("Each payment is discounted over its own days", concept="fin.time_value",
       feedback="A payment due later needs less money today. Discount each amount over the days from today to its own due date, then add them up.")
def total(s):
    s.expect_call("fees_today", list(PAYMENTS), 0.032, "2026-12-01", returns=reference(PAYMENTS, 0.032, "2026-12-01", 365), tol=0.005)


@check("The basis is a default argument", category="edge", concept="fin.day_count",
       feedback="Divide the days by the basis you are given: 365 by default, 360 when asked.")
def basis(s):
    s.expect_call("fees_today", list(PAYMENTS), 0.032, "2026-12-01", basis=360, returns=reference(PAYMENTS, 0.032, "2026-12-01", 360), tol=0.005)


@check("A single payment due today needs exactly its amount", category="edge", concept="fin.time_value")
def today(s):
    s.expect_call("fees_today", [("2026-12-01", 5_000.00)], 0.032, "2026-12-01", returns=5_000.00, tol=0.005)

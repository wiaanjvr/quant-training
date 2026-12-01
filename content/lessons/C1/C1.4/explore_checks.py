from qcheck import check, expect

DAYS = 147
TAU = DAYS / 360
PRINCIPAL = 8_000_000.0


@check("the bill in money")
def e1(s):
    expect.close(s.var("bill_at_maturity"), PRINCIPAL / (1 - 0.0328 * TAU), tol=0.005, what="bill_at_maturity")


@check("the bill as a yield")
def e2(s):
    expect.close(s.var("bill_yield"), 0.0328 / (1 - 0.0328 * TAU), tol=1e-9, what="bill_yield")


@check("the same rate on ACT/365")
def e3(s):
    expect.close(s.var("deposit_365_interest"), PRINCIPAL * 0.0330 * DAYS / 365, tol=0.005, what="deposit_365_interest")


@check("an effective annual yield")
def e4(s):
    expect.close(s.var("effective_deposit"), (1 + 0.0330 * TAU) ** (365 / DAYS) - 1, tol=1e-9, what="effective_deposit")

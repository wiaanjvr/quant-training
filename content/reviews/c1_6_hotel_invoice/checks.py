from qcheck import check, expect

RATES = {"GBP": 1.233958, "EUR": 1.122777, "ZAR": 0.059643}


@check("The hotel invoice in euros", concept="fin.fx_quotes",
       feedback="The invoice is 18,400 x 1.233958 dollars; each euro buys 1.122777 dollars. Divide, do not multiply, by the account currency's rate.")
def invoice(s):
    dollars = 18_400 * 1.233958
    s.expect_call("pay_from", 18_400, "GBP", "EUR", dict(RATES), returns=dollars / 1.122777, tol=1e-6)


@check("A dollar invoice from a rand account, with no USD row", category="edge", concept="fin.fx_quotes",
       feedback="The dollar is always worth 1.0 dollar; one dollar costs 1 / 0.059643 rand.")
def dollar_invoice(s):
    s.expect_call("pay_from", 2_500, "USD", "ZAR", dict(RATES), returns=2_500 / 0.059643, tol=1e-6)


@check("Paying in the account's own currency", category="edge", concept="fin.fx_quotes")
def same(s):
    s.expect_call("pay_from", 9_999.5, "EUR", "EUR", dict(RATES), returns=9_999.5, tol=1e-9)


@check("A rand invoice from a dollar account, with USD in the table", concept="fin.fx_quotes")
def rand_invoice(s):
    s.expect_call("pay_from", 120_000, "ZAR", "USD", dict(RATES, USD=1.0), returns=120_000 * 0.059643, tol=1e-6)

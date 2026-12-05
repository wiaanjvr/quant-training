from qcheck import check, expect


@check("Another seed")
def e1(s):
    expect.true(int(s.var("seed")) != 20261212 and int(s.var("n")) == 200_000 and s.var("dist") == "normal",
                "Change seed to any other number, keeping n = 200_000 and dist = \"normal\", and run again.")


@check("Fewer scenarios")
def e2(s):
    expect.true(int(s.var("n")) == 20_000, "Set n = 20_000 and run again.")


@check("Fat tails and joint crashes")
def e3(s):
    expect.true(s.var("dist") == "t", 'Set dist = "t" and run again.')


@check("Shares drawn as if independent")
def e4(s):
    value = float(s.var("independent_var99"))
    expect.true(1_150_000 < value < 1_380_000, f"independent_var99 should be the shares' 1-month 99% VaR with each share drawn "
                f"independently (normal, its own variance, no Cholesky); it is {value:,.0f}.")

from qcheck import check, expect

FUNDS = [
    {"name": "Harlow Global Equity", "returns": [0.112, -0.064, 0.151, 0.087, 0.096], "closed": False},
    {"name": "Penmore Income", "returns": [0.041, 0.022, 0.048, 0.039, 0.051], "closed": False},
    {"name": "Ravel Emerging Markets", "returns": [0.183, -0.211, -0.152], "closed": True},
    {"name": "Stannard Smaller Companies", "returns": [0.142, -0.083, 0.121, 0.066, 0.104], "closed": False},
    {"name": "Brockhurst Technology", "returns": [0.264, -0.318], "closed": True},
    {"name": "Tellis Balanced", "returns": [0.071, -0.012, 0.083, 0.052, 0.061], "closed": False},
    {"name": "Wexley Absolute Return", "returns": [0.019, -0.041, -0.022, 0.004], "closed": True},
]
ALL = [r for f in FUNDS for r in f["returns"]]
OPEN = [r for f in FUNDS if not f["closed"] for r in f["returns"]]


@check("Every fund-year, closed funds included", concept="qr.survivorship_bias",
       feedback="Average every return of every fund that existed in the window, including the years of funds closed since.")
def every(s):
    expect.close(s.call("average_return", FUNDS), sum(ALL) / len(ALL), kind="closed_form", what="average_return(FUNDS)")


@check("The letter's number: open funds only", concept="qr.survivorship_bias",
       feedback="With as_of_start=False, keep only the funds still open.")
def survivors(s):
    expect.close(s.call("average_return", FUNDS, as_of_start=False), sum(OPEN) / len(OPEN), kind="closed_form",
                 what="average_return(FUNDS, as_of_start=False)")


@check("Fund-years, not fund averages", category="edge", concept="qr.survivorship_bias",
       feedback="A fund that lasted two years carries two fund-years, not the weight of a fund that lasted five: flatten "
       "the returns, then average.")
def weights(s):
    funds = [{"name": "A", "returns": [0.10], "closed": True}, {"name": "B", "returns": [0.0, 0.0, 0.0], "closed": False}]
    expect.close(s.call("average_return", funds), 0.025, kind="closed_form", what="average_return(two funds)")
    s.expect_no_mutation("average_return", FUNDS)

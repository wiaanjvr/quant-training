from qcheck import check, expect

CALLS, DIST, NAV = [1_200_000, 1_500_000, 800_000], [300_000, 600_000], 3_100_000


@check("The Rothwell stake as it stands and if sold", concept="fin.private_market_returns",
       feedback="All three divide by the capital paid in. Selling swaps the NAV for the price received, offer x NAV.")
def rothwell(s):
    got = s.call("stake_multiples", list(CALLS), list(DIST), NAV, offer=0.85)
    expect.close(got["dpi"], 900_000 / 3_500_000, kind="closed_form", what="dpi")
    expect.close(got["tvpi"], 4_000_000 / 3_500_000, kind="closed_form", what="tvpi")
    expect.close(got["tvpi_if_sold"], (900_000 + 0.85 * 3_100_000) / 3_500_000, kind="closed_form", what="tvpi_if_sold")


@check("An offer at NAV changes nothing", category="edge", concept="fin.illiquidity")
def at_nav(s):
    got = s.call("stake_multiples", list(CALLS), list(DIST), NAV)
    expect.close(got["tvpi_if_sold"], got["tvpi"], kind="closed_form", what="tvpi_if_sold with the default offer")


@check("A stake with no distributions yet", category="edge", concept="fin.private_market_returns")
def young(s):
    got = s.call("stake_multiples", [500_000, 500_000], [], 870_000, offer=0.7)
    expect.close(got["dpi"], 0.0, kind="closed_form", what="dpi")
    expect.close(got["tvpi_if_sold"], 0.7 * 870_000 / 1_000_000, kind="closed_form", what="tvpi_if_sold")

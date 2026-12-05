import math

import pandas as pd


def check_quote(spot, quote, years, rate, income=0.0, storage=0.0, consumption=False, cost=0.0):
    """Compare a forward or futures quote with the cost of carry, allowing a band of cost x spot for trading costs."""
    fair = spot * math.exp((rate + storage - income) * years)
    gap = quote - fair
    band = cost * spot
    if gap > band:
        action = "cash and carry"                  # sell the quote, buy the asset and carry it
    elif gap < -band and not consumption:
        action = "reverse cash and carry"          # buy the quote, sell or lend out the asset
    else:
        action = "none"                            # within costs, or a consumption good's convenience yield
    convenience = rate + storage - income - math.log(quote / spot) / years
    return {"fair": fair, "gap": gap, "action": action, "convenience_yield": convenience}


def sheet_review(quotes):
    """Every row of a dealer's sheet checked against the cost of carry, indexed by instrument."""
    rows = {}
    for row in quotes.itertuples():
        rows[row.instrument] = check_quote(row.spot, row.quote, row.years, row.rate, row.income, row.storage,
                                           consumption=row.asset == "consumption", cost=row.cost)
    table = pd.DataFrame.from_dict(rows, orient="index")
    table.index.name = "instrument"
    return table


quotes = pd.read_csv("dealer_quotes.csv")
review = sheet_review(quotes)
print(review.round(4))
FINDINGS = {
    "trades": int((review["action"] != "none").sum()),
    "eur_usd_edge": float(-review.loc["EUR/USD 1Y forward", "gap"]),
    "brent_dec_convenience": float(review.loc["Brent Dec 2027 future", "convenience_yield"]),
    "forward_is_forecast": False,
    "explanation": "Gold and the currencies can be bought, carried and sold short, so their quotes are pinned to the cost of "
                   "carry; Brent below full carry is a convenience yield, because nobody can lend out oil they need.",
}
print(FINDINGS)

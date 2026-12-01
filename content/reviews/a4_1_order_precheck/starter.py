# Naledi's pre-trade check, as it has run on the dealing desk since 2023.
def ok(o, r):
    if o["quantity"] > 0:
        if o["ticker"] not in r:
            if o["quantity"] * o["price"] <= 250000:
                return True
            else:
                if o["approved"] == True:
                    return True
                else:
                    return False
        else:
            return False
    else:
        return False


ORDER = {"ticker": "NGB", "quantity": 900, "price": 202.85, "approved": False}
print(ok(ORDER, {"HLD", "KSC"}))

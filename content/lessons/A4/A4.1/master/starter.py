# Weekly concentration exceptions, as Dev wrote them for Ingrid in 2022.
# It has run every Friday since. Nobody has dared to change it.
import math
import os


def rpt(h):
    # get total
    t = 0
    for x in h:
        if x["currency"] == "USD":
            t = t + x["value"]
        else:
            if x["currency"] == "GBP":
                t = t + x["value"] * 1.27
            else:
                if x["currency"] == "EUR":
                    t = t + x["value"] * 1.08
                else:
                    if x["currency"] == "ZAR":
                        t = t + x["value"] * 0.055
    out = []
    if t > 0:
        # loop over positions
        for x in h:
            v = 0
            if x["currency"] == "USD":
                v = x["value"]
            if x["currency"] == "GBP":
                v = x["value"] * 1.27
            if x["currency"] == "EUR":
                v = x["value"] * 1.08
            if x["currency"] == "ZAR":
                v = x["value"] * 0.055
            w = v / t
            if w > 0.1:
                if w > 0.2:
                    out.append(x["ticker"] + " BREACH " + str(round(w * 100, 1)) + "%")
                else:
                    out.append(x["ticker"] + " WARNING " + str(round(w * 100, 1)) + "%")
        # sectors
        s = {}
        for x in h:
            v = 0
            if x["currency"] == "USD":
                v = x["value"]
            if x["currency"] == "GBP":
                v = x["value"] * 1.27
            if x["currency"] == "EUR":
                v = x["value"] * 1.08
            if x["currency"] == "ZAR":
                v = x["value"] * 0.055
            if x["sector"] in s:
                s[x["sector"]] = s[x["sector"]] + v
            else:
                s[x["sector"]] = v
        for k in s:
            if s[k] / t > 0.3:
                out.append("SECTOR " + k + " " + str(round(s[k] / t * 100, 1)) + "%")
    return out


# Last Friday's holdings for the Okafor Family Trust: market value in each holding's own currency.
HOLDINGS = [
    {"ticker": "ALD", "sector": "Technology", "currency": "USD", "value": 1_250_000.00},
    {"ticker": "BWS", "sector": "Technology", "currency": "GBP", "value": 480_000.00},
    {"ticker": "NGB", "sector": "Consumer Staples", "currency": "USD", "value": 610_000.00},
    {"ticker": "DVR", "sector": "Industrials", "currency": "ZAR", "value": 9_500_000.00},
    {"ticker": "HLD", "sector": "Technology", "currency": "EUR", "value": 350_000.00},
    {"ticker": "MSG", "sector": "Utilities", "currency": "USD", "value": 1_400_000.00},
    {"ticker": "KSC", "sector": "Financials", "currency": "USD", "value": 300_000.00},
]

for line in rpt(HOLDINGS):
    print(line)

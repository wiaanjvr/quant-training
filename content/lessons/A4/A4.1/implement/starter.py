# The quality screen from Screener v0, exactly as Tobias reviewed it.
# It works. His notes say that nobody but its author can tell what it intends.
import math


def chk(d):
    # check company
    if d["pe"] != None:
        if d["pe"] > 0:
            if d["pe"] <= 15:
                if d["debt_to_equity"] <= 1.5:
                    if d["market_cap_m"] >= 500:
                        return True
                    else:
                        return False
                else:
                    return False
            else:
                return False
        else:
            return False
    else:
        return False


def chk_all(l):
    # loop over the companies
    r = []
    for i in range(len(l)):
        if chk(l[i]) == True:
            r.append(l[i]["ticker"])
    return r


# ---- Safety net ---------------------------------------------------------------------------
# What this code did before anyone tidied it, recorded from a run of the original.
# Run after every step. If an assert fails, the last thing you changed is the cause.
RECORDED = [
    ({"ticker": "NGB", "pe": 12.7, "debt_to_equity": 0.49, "market_cap_m": 8432.8}, True),
    ({"ticker": "ALD", "pe": 18.0, "debt_to_equity": 0.39, "market_cap_m": 4392.4}, False),
    ({"ticker": "HLD", "pe": None, "debt_to_equity": 0.46, "market_cap_m": 4419.9}, False),
    ({"ticker": "KSC", "pe": 7.0, "debt_to_equity": 1.63, "market_cap_m": 534.6}, False),
    ({"ticker": "TMH", "pe": 9.7, "debt_to_equity": 0.31, "market_cap_m": 412.0}, False),
    ({"ticker": "HXR", "pe": -2.8, "debt_to_equity": 0.66, "market_cap_m": 1603.3}, False),
    ({"ticker": "BRE", "pe": 15.0, "debt_to_equity": 1.5, "market_cap_m": 500.0}, True),
    ({"ticker": "MSG", "pe": 12.0, "debt_to_equity": 1.4, "market_cap_m": 5200.0}, True),
]

for company, expected in RECORDED:
    assert chk(company) == expected, f"behaviour changed for {company['ticker']}"
assert chk_all([company for company, expected in RECORDED]) == ["NGB", "BRE", "MSG"], "the shortlist changed"
print("Behaviour unchanged on", len(RECORDED), "recorded companies")

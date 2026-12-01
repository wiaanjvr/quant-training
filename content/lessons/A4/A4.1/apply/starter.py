# Quarterly management fees, as Dev has run them since 2021.
# Three service levels, three copies of the same sum. It works.
import math


def fee_disc(v):
    # discretionary
    f = v * 0.01 / 4
    if f < 250:
        f = 250
    return round(f, 2)


def fee_adv(v):
    # advisory
    f = v * 0.0065 / 4
    if f < 250:
        f = 250
    return round(f, 2)


def fee_exec(v):
    # execution only
    f = v * 0.0025 / 4
    if f < 100:
        f = 100
    return round(f, 2)


def fees(accts):
    out = {}
    for a in accts:
        if a["service"] == "discretionary":
            out[a["account"]] = fee_disc(a["value"])
        elif a["service"] == "advisory":
            out[a["account"]] = fee_adv(a["value"])
        elif a["service"] == "execution":
            out[a["account"]] = fee_exec(a["value"])
    return out


ACCOUNTS = [
    {"account": "OKA-001", "service": "discretionary", "value": 2_400_000.00},
    {"account": "OKA-002", "service": "execution", "value": 310_000.00},
    {"account": "HAR-001", "service": "advisory", "value": 1_234_567.89},
    {"account": "LIN-004", "service": "discretionary", "value": 62_000.00},
    {"account": "NAI-002", "service": "custody", "value": 900_000.00},
]

print(fees(ACCOUNTS))

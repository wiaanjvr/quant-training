import math

from qcheck import CheckFailed, check, expect, short

LETTER = (6.40, 42.5, 18.0, 96.0, 41.0, 38.2, 17.9)


def result_of(s, *args):
    out = s.call("bid_multiples", *args)
    if not isinstance(out, dict) or set(out) != {"ev_ebitda", "pe"}:
        raise CheckFailed(f"`bid_multiples(...)` should return a dict with the keys 'ev_ebitda' and 'pe'; it returned {short(out)}.")
    return out


@check("The letter's offer: EV/EBITDA with net debt", concept="val.ev_ebitda",
       feedback="Enterprise value is the offer's equity value plus short-term and long-term debt minus cash; "
       "divide it by EBITDA.")
def letter_ev(s):
    out = result_of(s, *LETTER)
    expect.close(out["ev_ebitda"], (6.40 * 42.5 + 18.0 + 96.0 - 41.0) / 38.2, rel=1e-9, what="bid_multiples(...)['ev_ebitda']")


@check("The letter's offer: P/E on the equity value", concept="val.pe",
       feedback="Net income belongs to shareholders, so it pairs with the equity value (offer x shares), not "
       "with the enterprise value.")
def letter_pe(s):
    out = result_of(s, *LETTER)
    expect.close(out["pe"], 6.40 * 42.5 / 17.9, rel=1e-9, what="bid_multiples(...)['pe']")


@check("A net-cash company: EV below the equity value", concept="val.ev_ebitda",
       feedback="When cash exceeds debt, net debt is negative and the business costs less than its shares.")
def net_cash(s):
    out = result_of(s, 3.0, 100.0, 0.0, 10.0, 60.0, 25.0, 12.0)
    expect.close(out["ev_ebitda"], (300.0 + 10.0 - 60.0) / 25.0, rel=1e-9, what="bid_multiples(3.0, 100.0, 0.0, 10.0, 60.0, 25.0, 12.0)['ev_ebitda']")


@check("Losses and negative EBITDA give NaN, not a negative multiple", category="edge", concept="val.pe",
       feedback="A multiple over a zero or negative denominator means nothing. Return float('nan') for it.")
def undefined(s):
    out = result_of(s, 2.0, 50.0, 5.0, 20.0, 3.0, -4.0, -9.0)
    expect.true(math.isnan(out["ev_ebitda"]) and math.isnan(out["pe"]),
                f"With negative EBITDA and a loss, both multiples should be NaN; they are {out}.")
    out = result_of(s, 2.0, 50.0, 5.0, 20.0, 3.0, 0.0, 10.0)
    expect.true(math.isnan(out["ev_ebitda"]), "With EBITDA of exactly zero, `ev_ebitda` should be NaN, not an error.")
    expect.close(out["pe"], 10.0, rel=1e-9, what="bid_multiples(2.0, 50.0, 5.0, 20.0, 3.0, 0.0, 10.0)['pe']")

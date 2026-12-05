import numpy as np
import pandas as pd

from qcheck import check, expect, short

NAV = pd.read_csv("ferrand_nav.csv", parse_dates=["date"]).set_index("date")["nav"]
FLOWS = pd.read_csv("rothwell_flows.csv", parse_dates=["date"]).set_index("date")["amount"]
KEYS = ("advertised", "geometric", "client", "drag", "timing")
FIELDS = {"advertised": "number", "geometric": "number", "client": "number", "drag": "number", "timing": "number",
          "headline": ("arithmetic average", "compound annual return"), "explanation": "text"}


def reference(nav, flows):
    """Independent reference: year ends by scanning dates, units by a loop, the MWR by bisection."""
    dates, values = list(nav.index), list(nav.to_numpy(dtype=float))
    year_end = {}
    for d, v in zip(dates, values):
        year_end[d.year] = v                      # the last NAV seen in each year
    ends = [year_end[y] for y in sorted(year_end)]
    annual = [b / a - 1 for a, b in zip(ends[:-1], ends[1:])]
    advertised = sum(annual) / len(annual)
    geometric = (values[-1] / values[0]) ** (365 / (dates[-1] - dates[0]).days) - 1
    units, cash, times = 0.0, [], []
    for d, amount in flows.items():
        units += amount / float(nav.loc[d])
        cash.append(-float(amount))
        times.append((d - dates[0]).days / 365)
    cash.append(units * values[-1])
    times.append((dates[-1] - dates[0]).days / 365)
    cash, times = np.array(cash), np.array(times)

    def npv(m):
        return float(np.sum(cash / (1 + m) ** times))

    low, high = -0.9, 3.0
    for _ in range(200):
        mid = (low + high) / 2
        if (npv(low) > 0) == (npv(mid) > 0):
            low = mid
        else:
            high = mid
    client = (low + high) / 2
    return {"advertised": advertised, "geometric": geometric, "client": client,
            "drag": advertised - geometric, "timing": geometric - client}


def synthetic(years, annual_vol, seed, start="2021-12-31"):
    """A business-day NAV from one year end to a later one, fat-tailed daily moves."""
    rng = np.random.default_rng(seed)
    end = pd.Timestamp(f"{pd.Timestamp(start).year + years}-12-31")
    days = pd.bdate_range(start, end)
    moves = rng.standard_t(5, len(days) - 1) / np.sqrt(5 / 3) * annual_vol / np.sqrt(252) + 0.0003
    return pd.Series(100 * np.exp(np.r_[0.0, np.cumsum(moves)]), index=days)


def gap(s, nav, flows, label):
    got = s.call("explain_gap", nav, flows)
    expect.true(isinstance(got, dict) and set(KEYS) <= set(got),
                f"`explain_gap({label})` should return a dict with {', '.join(repr(k) for k in KEYS)}, but it returned "
                f"{short(got)}.")
    return got


def agrees(got, ref, label, keys=KEYS):
    for key in keys:
        expect.close(got[key], ref[key], tol=1e-6, what=f"explain_gap({label})['{key}']")


@check("The Rothwells and Ferrand", concept="port.arithmetic_geometric",
       feedback="advertised averages the calendar-year returns (year-end NAV to year-end NAV). geometric compounds the "
       "first NAV to the last over calendar days / 365. client is the ACT/365 rate that sets the family's flows and "
       "final value to zero present value.")
def rothwells(s):
    agrees(gap(s, NAV, FLOWS, "ferrand_nav, rothwell_flows"), reference(NAV, FLOWS), "ferrand_nav, rothwell_flows")


@check("FINDINGS reports the Rothwells' figures and the right headline", concept="port.arithmetic_geometric",
       feedback="FINDINGS should carry your function's figures for Ferrand and the Rothwells. A fund's return per year "
       "is what one unit compounded to; the arithmetic average describes a typical year, not growth.")
def findings(s):
    found = s.findings(FIELDS)
    ref = reference(NAV, FLOWS)
    for key in KEYS:
        expect.close(found[key], ref[key], tol=1e-6, what=f'FINDINGS["{key}"]')
    expect.true(found["headline"] == "compound annual return",
                'FINDINGS["headline"]: which of the two figures did a buy-and-hold investor actually earn each year?')


@check("Drag and timing add up to the whole gap", category="numerical", concept="port.twr",
       feedback="By definition, drag + timing = advertised - client. If yours do not add up, one of them is measured "
       "on a different basis from the others.")
def identity(s):
    nav = synthetic(4, 0.22, 20261205)
    flows = pd.Series([400_000.0, 250_000.0], index=[nav.index[0], nav.index[300]])
    got = gap(s, nav, flows, "four_year_nav, two_purchases")
    expect.close(got["drag"] + got["timing"], got["advertised"] - got["client"], kind="closed_form",
                 what="drag + timing")
    agrees(got, reference(nav, flows), "four_year_nav, two_purchases")


@check("A three-year fund that starts on a Friday year end", category="edge", concept="port.arithmetic_geometric",
       feedback="A year's return runs from the last NAV of the previous year, whatever day of the week it fell on, to "
       "the last NAV of the year. The compound return uses calendar days, including leap days.")
def friday_start(s):
    nav = synthetic(3, 0.15, 20261206, start="2023-12-29")
    flows = pd.Series([1_000_000.0], index=[nav.index[0]])
    agrees(gap(s, nav, flows, "three_year_nav, one_purchase"), reference(nav, flows), "three_year_nav, one_purchase")


@check("Inputs are left unchanged", category="quality", concept="port.twr",
       feedback="Compute into new objects; never write into the NAV or flow Series you were given.")
def no_mutation(s):
    s.expect_no_mutation("explain_gap", NAV.copy(), FLOWS.copy())


@check("Hidden check", hidden=True, category="edge", concept="port.arithmetic_geometric",
       feedback="A hidden fund grows by the same amount every day and its client invests once, at the start. There is "
       "nothing to average away and no timing, so drag and timing must both come out at zero (to within rounding). "
       "If one does not, the fund's figures and the client's are on different time bases.")
def no_gap(s):
    days = pd.bdate_range("2021-12-31", "2025-12-31")
    nav = pd.Series(100 * 1.0003 ** np.arange(len(days)), index=days)
    got = gap(s, nav, pd.Series([2_000_000.0], index=[days[0]]), "steady_nav, one_purchase")
    expect.true(abs(got["timing"]) < 1e-6,
                f"A client who invests once at the start earns exactly what one unit earns, but timing is {got['timing']:.6f}.")
    expect.true(abs(got["drag"]) < 2e-4,
                f"A fund that grows at the same rate every day has (almost) identical years, but drag is {got['drag']:.6f}.")


@check("Hidden check", hidden=True, category="correctness", concept="port.twr",
       feedback="A hidden client buys after the fund's falls. Their money then earns more than one unit did, so timing "
       "is negative: the client beat the fund. Check that you value what the client holds at the end and count each "
       "purchase at the NAV of its own date.")
def contrarian(s):
    nav = synthetic(5, 0.25, 20261207)
    troughs = [nav.loc[str(y)].idxmin() for y in (2022, 2024)]
    flows = pd.Series([500_000.0, 800_000.0, 800_000.0], index=[nav.index[0]] + troughs)
    got = gap(s, nav, flows, "hidden_nav, purchases_after_falls")
    ref = reference(nav, flows)
    agrees(got, ref, "hidden fund and client")
    expect.true(got["timing"] < 0, "A client who bought at the lows should have a negative timing figure.")


@check("Hidden check", hidden=True, category="edge", concept="port.twr",
       feedback="A hidden client sells part of the holding along the way. A sale removes units at that day's NAV and "
       "returns money to the client, which counts as a positive cash flow from their side.")
def partial_sale(s):
    nav = synthetic(4, 0.18, 20261208)
    flows = pd.Series([1_500_000.0, -400_000.0, 300_000.0], index=[nav.index[0], nav.index[420], nav.index[700]])
    agrees(gap(s, nav, flows, "hidden_nav, flows_with_a_sale"), reference(nav, flows), "hidden fund and client")

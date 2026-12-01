import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short

HOLDINGS = pd.DataFrame(
    {
        "account_id": ["ACC9001", "ACC9001", "ACC9001", "ACC9002"],
        "ticker": ["ALD", "KSC", "OKG", "ALD"],
        "quantity": [100, 200, 50, 999],
        "average_cost": [40.0, 50.0, 80.0, 10.0],
        "market_value": [6000.0, 12000.0, 2000.0, 5000.0],
    }
)
SECURITIES = pd.DataFrame(
    {
        "ticker": ["ALD", "KSC", "OKG"],
        "name": ["Aldermoor Systems", "Kestrel Capital", "Oakhaven Grocers"],
        "sector": ["Technology", "Financials", "Consumer Staples"],
        "currency": ["USD"] * 3,
        "listed": ["2001-01-01"] * 3,
        "beta": [1.0, 1.1, 0.3],
    }
)
EXPECTED = {
    "Aldermoor Systems": (30.0, 50.0),
    "Kestrel Capital": (60.0, 20.0),
    "Oakhaven Grocers": (10.0, -50.0),
}


def view(s, holdings, securities, account_id):
    fig = s.call("positions_view", holdings, securities, account_id)
    if not (hasattr(fig, "data") and hasattr(fig, "layout") and hasattr(fig, "to_json")):
        raise CheckFailed(f"`positions_view(...)` should return a Plotly figure, but it returned {short(fig)}.")
    return fig


def points(fig):
    out = []
    for trace in fig.data:
        xs, ys = getattr(trace, "x", None), getattr(trace, "y", None)
        if xs is None or ys is None:
            continue
        xs, ys = list(xs), list(ys)
        labels = [set() for _ in xs]
        for attribute in ("hovertext", "text"):
            value = getattr(trace, attribute, None)
            if value is not None and not isinstance(value, str) and len(value) == len(xs):
                for i, item in enumerate(value):
                    labels[i].add(str(item))
        customdata = getattr(trace, "customdata", None)
        if customdata is not None and len(customdata) == len(xs):
            for i, row in enumerate(customdata):
                labels[i].update(str(item) for item in np.atleast_1d(row))
        out.extend(zip(xs, ys, labels))
    return out


@check(
    "One point per position, at its weight and gain in percent, named on hover",
    concept="ds.plotly_interactive",
    feedback="Filter to the account, bring in the names with a merge on `ticker`, and plot weight (market value over "
    "the account's total, times 100) against gain (market value over quantity times average cost, minus one, times "
    "100). `hover_name=\"name\"` puts the company in the hover box.",
)
def plotted(s):
    fig = view(s, HOLDINGS, SECURITIES, "ACC9001")
    seen = {}
    for x, y, labels in points(fig):
        names = [name for name in EXPECTED if name in labels]
        expect.true(names, f"The point at ({float(x):.1f}, {float(y):.1f}) has no company name in its hover box.")
        weight, gain = EXPECTED[names[0]]
        expect.close(float(x), weight, tol=1e-6, what=f"the weight of {names[0]}, in percent")
        expect.close(float(y), gain, tol=1e-6, what=f"the gain since purchase of {names[0]}, in percent")
        seen[names[0]] = seen.get(names[0], 0) + 1
    expect.equal(sorted(seen), sorted(EXPECTED), what="the companies on the chart")
    expect.true(all(n == 1 for n in seen.values()), "Each position should be one point.")


@check(
    "Only the requested account's positions appear",
    category="edge",
    concept="ds.plotly_interactive",
    feedback="Filter `holdings` to `account_id` before computing weights: another account's positions would change "
    "the total and add points that do not belong to this family.",
)
def one_account(s):
    fig = view(s, HOLDINGS, SECURITIES, "ACC9002")
    found = points(fig)
    expect.equal(len(found), 1, what="the number of points for an account with one position")
    expect.close(float(found[0][0]), 100.0, tol=1e-6, what="the weight of the only position")


@check(
    "Axis titles with units, and a title naming the account",
    category="quality",
    concept="ds.plotly_interactive",
    feedback="`fig.update_layout(xaxis_title=\"Weight in account (%)\", yaxis_title=\"Gain since purchase (%)\")` and "
    "a `title=` that includes the account id.",
)
def titled(s):
    fig = view(s, HOLDINGS, SECURITIES, "ACC9001")
    expect.equal((fig.layout.xaxis.title.text or "").strip(), "Weight in account (%)", what="the x-axis title")
    expect.equal((fig.layout.yaxis.title.text or "").strip(), "Gain since purchase (%)", what="the y-axis title")
    expect.true("ACC9001" in (fig.layout.title.text or ""), f"The title should name the account; it reads {fig.layout.title.text!r}.")

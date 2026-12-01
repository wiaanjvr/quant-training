import math

import pandas as pd

from qcheck import check, expect, short

DATA = pd.read_csv("comps_input.csv")
COLUMNS = ["peers_used", "peer_median", "target_multiple", "premium", "implied_price"]
ROWS = ["ev_ebitda", "pe", "pb"]
NAN = float("nan")


def figures(ticker):
    r = DATA[DATA.ticker == ticker].iloc[0]
    cap = r.price * r.shares_m
    net_debt = r.total_debt_m - r.cash_m
    return {
        "row": r, "net_debt": net_debt,
        "ev_ebitda": (cap + net_debt) / r.ebitda_m if r.ebitda_m > 0 and r.sector != "Financials" else NAN,
        "pe": cap / r.net_income_m if r.net_income_m > 0 else NAN,
        "pb": cap / r.total_equity_m if r.total_equity_m > 0 else NAN,
    }


def median(values):
    v = sorted(values)
    n = len(v)
    return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2


def reference(target, peers):
    me = figures(target)
    r = me["row"]
    out = {}
    for m in ROWS:
        vals = [figures(p)[m] for p in peers if p != target]
        vals = [v for v in vals if not math.isnan(v)]
        med = median(vals) if len(vals) >= 3 else NAN
        own = me[m]
        if math.isnan(own) or math.isnan(med):
            price = NAN
        elif m == "ev_ebitda":
            price = (med * r.ebitda_m - me["net_debt"]) / r.shares_m
        elif m == "pe":
            price = med * r.net_income_m / r.shares_m
        else:
            price = med * r.total_equity_m / r.shares_m
        out[m] = {"peers_used": len(vals), "peer_median": med, "target_multiple": own,
                  "premium": own / med - 1 if not (math.isnan(own) or math.isnan(med)) else NAN, "implied_price": price}
    return out


def sheet_of(s, target, peers):
    what = f'comps_sheet(data, "{target}", {peers})'
    sheet = s.call("comps_sheet", DATA.copy(), target, list(peers))
    expect.is_type(sheet, pd.DataFrame, what=what)
    expect.true(list(sheet.index) == ROWS, f"`{what}` should be indexed {ROWS} in that order, but its index is {short(list(sheet.index))}.")
    expect.true(list(sheet.columns) == COLUMNS, f"`{what}` should have the columns {', '.join(COLUMNS)}, but it has {short(list(sheet.columns))}.")
    return sheet, what


def agree(sheet, ref, what, rows=ROWS, columns=COLUMNS):
    for m in rows:
        for c in columns:
            got, want = sheet.loc[m, c], ref[m][c]
            label = f'{what}.loc["{m}", "{c}"]'
            if isinstance(want, float) and math.isnan(want):
                expect.true(pd.isna(got), f"`{label}` should be NaN, but it is {short(got)}.")
            elif c == "peers_used":
                expect.true(not isinstance(got, bool) and float(got) == want and float(got).is_integer(),
                            f"`{label}` should be {want}, but it is {short(got)}.")
            else:
                expect.close(got, float(want), rel=1e-9, what=label)


STAPLES = ["NGB", "OKG", "RVD", "SLH", "YRP"]


@check("Juniper's sheet: three rows, five columns, counts as integers", concept="val.relative_valuation",
       feedback="Index the sheet by the three multiples in the order given and build exactly the five columns.")
def shape(s):
    sheet, what = sheet_of(s, "JNF", STAPLES)
    for m in ROWS:
        value = sheet.loc[m, "peers_used"]
        expect.true(float(value).is_integer() and not isinstance(value, bool),
                    f"`{what}.loc[\"{m}\", \"peers_used\"]` should be a whole number, but it is {short(value)}.")


@check("Juniper against its five sector peers", concept="val.relative_valuation",
       feedback="Medians over the peers' meaningful values, Juniper's own multiples, the premium as a decimal, and "
       "prices per share on `shares_m`. The EV/EBITDA price takes net debt off the implied enterprise value; if "
       "yours is about 69.03, it does not.")
def juniper(s):
    sheet, what = sheet_of(s, "JNF", STAPLES)
    agree(sheet, reference("JNF", STAPLES), what)


@check("A loss-making target has no P/E price, but keeps its other rows", category="edge", concept="val.pe",
       feedback="When the target's own net income is not positive its P/E is NaN, and a multiple of a loss is not "
       "a price: `target_multiple`, `premium` and `implied_price` are NaN in that row. Its EV/EBITDA and P/B rows "
       "are unaffected.")
def loss_maker(s):
    peers = ["ARDM", "BMH", "CRA", "HRL", "TMH"]
    sheet, what = sheet_of(s, "LDR", peers)
    agree(sheet, reference("LDR", peers), what)


@check("A company on its own peer list is left out", category="edge", concept="val.peer_selection",
       feedback="Remove the target from `peers` before counting or taking medians. A company compared with itself "
       "pulls the median towards its own multiple and makes any premium look smaller.")
def own_peer(s):
    peers = ["JNF", "NGB", "OKG", "RVD", "SLH", "YRP"]
    sheet, what = sheet_of(s, "JNF", peers)
    agree(sheet, reference("JNF", STAPLES), what)


@check("A ticker not in the data raises ValueError", category="edge", concept="val.peer_selection",
       feedback="Check every ticker in `peers` against the data first, and raise `ValueError` naming any that "
       "are missing, rather than letting `.loc` raise `KeyError` or silently dropping it.")
def unknown(s):
    error = expect.raises(ValueError, s.fn("comps_sheet"), DATA.copy(), "JNF", ["NGB", "OKG", "XYZ"],
                          what='comps_sheet(data, "JNF", ["NGB", "OKG", "XYZ"])')
    expect.true("XYZ" in str(error), f"The ValueError should name the missing ticker XYZ; its message is {short(str(error))}.")


@check("The data is not modified", category="quality", concept="val.relative_valuation",
       feedback="Build the multiples in a new DataFrame; do not add columns to `data` or index it in place.")
def no_mutation(s):
    s.expect_no_mutation("comps_sheet", DATA.copy(), "JNF", list(STAPLES))


@check("Hidden check", hidden=True, category="edge", concept="ds.robust_summaries",
       feedback="A hidden case has a peer list where fewer than three peers have a meaningful value for one of "
       "the multiples. The median must then be NaN, and with it the premium and the implied price, while "
       "`peers_used` still reports how many there were.")
def too_few(s):
    peers = ["BWS", "HLD", "QLN", "ELB"]
    sheet, what = sheet_of(s, "ALD", peers)
    agree(sheet, reference("ALD", peers), "the sheet")


@check("Hidden check", hidden=True, category="edge", concept="val.ev_ebitda",
       feedback="A hidden case values a bank against other Financials. EV/EBITDA is not meaningful for any of "
       "them, so that row has no peers used, no median and no price, while P/E and P/B work as usual.")
def bank(s):
    peers = ["GRB", "IRA", "MMU", "PNF", "THB"]
    sheet, what = sheet_of(s, "KSC", peers)
    agree(sheet, reference("KSC", peers), "the sheet")


@check("Hidden check", hidden=True, concept="val.relative_valuation",
       feedback="A hidden case uses another sector, with peers in several currencies and one loss-maker among "
       "them. Each company's multiple is computed from its own figures in its own currency; nothing is converted.")
def energy(s):
    peers = ["AVP", "BRE", "CDG", "HXR", "MDO"]
    sheet, what = sheet_of(s, "SLP", peers)
    agree(sheet, reference("SLP", peers), "the sheet")

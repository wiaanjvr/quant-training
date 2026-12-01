"""CAP02 part 4 checks. Assembled from the author's checks_common.py and checks_part4.py."""
# ---- research's reference: an independent loader and helpers shared by the CAP02 checks ----------------
# (assembled into every part's checks.py by assemble_checks.py; edit the copy in the author's scratch folder)
import csv
import hashlib
import json
import math
import os
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short

ROOT = Path(".").resolve()
STATEMENTS = ("income", "balance", "cash_flow")


def _rules():
    namespace = {}
    exec(compile(Path(ROOT / "research_rules.py").read_text(), "research_rules.py", "exec"), namespace)
    return namespace


RULES = _rules()
TEMPLATE, COSTS, IDENTITIES, DERIVED = RULES["TEMPLATE"], RULES["COSTS"], RULES["IDENTITIES"], RULES["DERIVED"]
TOL = RULES["TOLERANCE"]


def manifest():
    raw = (ROOT / "manifest.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA256:
        raise CheckFailed("`manifest.json` in the workspace has been changed. It is research's record of the test "
                          "delivery: leave it as delivered.")
    return json.loads(raw)


_CACHE = {}


def ref_chart(folder):
    chart = {}
    with open(Path(folder) / "chart_of_accounts.csv", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            chart[(row["statement"], row["label"])] = row["field"]
    for (statement, label), field in REF_EXTRA_LABELS.items():
        chart.setdefault((statement, label), field)
    return chart


REF_EXTRA_LABELS = {
    ("income", "Revenue from contracts with customers"): "revenue_m",
    ("balance", "Receivables from customers"): "receivables_m",
    ("balance", "Deferred tax, provisions and other liabilities"): "other_non_current_liabilities_m",
}


def ref_rows(ticker, folder="."):
    with open(Path(folder) / "filings" / f"{ticker}.csv", newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for number, row in enumerate(rows, start=2):
        row["line"] = f"filings/{ticker}.csv:{number}"
        row["fiscal_year"] = int(row["fiscal_year"])
        row["amount"] = float(row["amount"])
        row["year_published"] = int(row["report"][2:]) + 1
    return rows


def ref_load(ticker, folder=".", as_of=None, extra=True):
    """Research's own loader. Returns {statement: {(field, year): value}}, sources, issues (sets), years."""
    key = (ticker, str(Path(folder).resolve()), as_of, extra)
    if key in _CACHE:
        return _CACHE[key]
    chart = ref_chart(folder) if extra else {k: v for k, v in ref_chart(folder).items() if k not in REF_EXTRA_LABELS}
    cutoff = None if as_of is None else pd.Timestamp(as_of)
    rows = [r for r in ref_rows(ticker, folder)
            if cutoff is None or pd.Timestamp(r["year_published"], 3, 1) <= cutoff]
    unmapped = [r for r in rows if (r["statement"], r["label"]) not in chart]
    printed_costs = [r["amount"] for r in rows if r["statement"] == "income"
                     and chart.get((r["statement"], r["label"])) in COSTS and r["amount"] != 0]
    flip_costs = sum(a < 0 for a in printed_costs) > sum(a > 0 for a in printed_costs)
    # versions[(statement, field, year)][report_year] = [amount, lines]
    versions = {}
    presented = {}
    for r in rows:
        presented.setdefault((r["report"], r["statement"]), set()).add(r["fiscal_year"])
    for (report, statement), years in presented.items():
        for field in TEMPLATE[statement]:
            if (statement, field) in DERIVED:
                continue
            for year in years:
                versions.setdefault((statement, field, year), {})[report] = [0.0, []]
    for r in rows:
        field = chart.get((r["statement"], r["label"]))
        if not field:
            continue
        amount = -r["amount"] if (flip_costs and r["statement"] == "income" and field in COSTS) else r["amount"]
        slot = versions[(r["statement"], field, r["fiscal_year"])][r["report"]]
        slot[0] += amount
        slot[1].append(r["line"])
    values, sources, restated = {}, {}, set()
    for (statement, field, year), by_report in versions.items():
        ordered = sorted(by_report, key=lambda rep: int(rep[2:]))
        first, last = by_report[ordered[0]], by_report[ordered[-1]]
        values[(statement, field, year)] = round(last[0], 6)
        sources[(statement, field, year)] = sorted(last[1])
        if abs(first[0] - last[0]) > TOL:
            restated.add((statement, field, year))
    years = {st: sorted({y for (s, _, y) in values if s == st}) for st in STATEMENTS}

    def derive():
        for (statement, field), parts in DERIVED.items():
            for year in years[statement]:
                values[(statement, field, year)] = round(sum(values[(statement, f, year)] for _, f in parts), 6)
                sources[(statement, field, year)] = sorted({x for _, f in parts for x in sources[(statement, f, year)]})

    derive()

    def failing():
        bad = {}
        for name, terms in IDENTITIES.items():
            for year in years["income"]:
                total = 0.0
                for coefficient, statement, field, lag in terms:
                    value = values.get((statement, field, year - lag))
                    if value is None:
                        total = math.nan
                        break
                    total += coefficient * value
                if not abs(total) <= TOL:
                    bad[(name, year)] = total
        return bad

    corrected = {}
    while True:
        bad = failing()
        if not bad:
            break
        found = []
        for (name, year), difference in bad.items():
            for coefficient, statement, field, lag in IDENTITIES[name]:
                figure = (statement, field, year - lag)
                value = values.get(figure)
                if value is None or abs(value) <= TOL or figure in found:
                    continue
                values[figure] = -value
                after = failing()
                values[figure] = value
                readers = [(n, y) for n, terms in IDENTITIES.items() for y in years["income"]
                           for _, s2, f2, l2 in terms if (s2, f2, y - l2) == figure]
                if len(after) < len(bad) and not any(k in after for k in readers):
                    found.append(figure)
        if len(found) != 1:
            break
        figure = found[0]
        corrected[figure] = values[figure]
        values[figure] = -values[figure]
        derive()
    result = {"values": values, "sources": sources, "restated": restated, "unmapped": unmapped,
              "sign_errors": corrected, "identity": failing(), "years": years}
    _CACHE[key] = result
    return result


def ref_frame(ref, statement):
    years = ref["years"][statement]
    return pd.DataFrame({f: [ref["values"][(statement, f, y)] for y in years] for f in TEMPLATE[statement]},
                        index=pd.Index(years, name="fiscal_year"), dtype=float)


def digest_of(company):
    parts = []
    for statement in STATEMENTS:
        table = company[statement]
        for year in sorted(table.index):
            parts.append(f"{statement}|{int(year)}|" + ",".join(f"{round(float(table.loc[year, f]), 4) + 0.0:.4f}"
                                                                for f in TEMPLATE[statement]))
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


def companies_in(folder="."):
    return sorted(p.stem for p in (Path(folder) / "filings").glob("*.csv"))


def line_text(folder, reference):
    """The row a reference such as 'filings/BWS.csv:17' or 'prices.csv:9' points at, as a dict, or None."""
    name, _, number = str(reference).rpartition(":")
    path = Path(folder) / name
    if not name or not number.isdigit() or not path.exists():
        return None
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        for index, row in enumerate(reader, start=2):
            if index == int(number):
                return dict(zip(header, row))
    return None


def make_variant(name, edit):
    """Copy the workspace delivery to a new folder and let `edit(folder)` change it. Returns the folder."""
    target = ROOT / f"_check_{name}"
    if target.exists():
        shutil.rmtree(target)
    target.mkdir()
    shutil.copytree(ROOT / "filings", target / "filings")
    for item in ["chart_of_accounts.csv", "research_rules.py", "securities.csv", "prices.csv", "yield_curves.csv"]:
        if (ROOT / item).exists():
            shutil.copy(ROOT / item, target / item)
    edit(target)
    return target


def edit_filing(folder, ticker, change):
    """Apply change(rows, chart) to a company's filing rows (dicts with report, statement, label, fiscal_year,
    amount as text) and write it back."""
    path = Path(folder) / "filings" / f"{ticker}.csv"
    with open(path, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    rows = change(rows, ref_chart(folder))
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["report", "statement", "label", "fiscal_year", "amount"])
        writer.writeheader()
        writer.writerows(rows)


def add_to(rows, chart, statement, field, year, delta, report=None, label=None):
    """Add `delta` (in the template's sign) to a figure in every report that presents it (or one report),
    inserting a line with `label` where the company had left it out as nil."""
    report = report or f"FY{year}"
    costs_negative = None
    matched = False
    for row in rows:
        if row["statement"] == statement and chart.get((statement, row["label"])) == field \
                and int(row["fiscal_year"]) == year and row["report"] == report:
            sign = 1.0
            if statement == "income" and field in COSTS:
                printed = [float(r["amount"]) for r in rows if r["statement"] == "income"
                           and chart.get(("income", r["label"])) in COSTS and float(r["amount"]) != 0]
                costs_negative = sum(a < 0 for a in printed) > sum(a > 0 for a in printed)
                sign = -1.0 if costs_negative else 1.0
            row["amount"] = f"{float(row['amount']) + sign * delta:.2f}"
            matched = True
            break
    if not matched:
        if label is None:
            raise ValueError(f"no line for {field} {year} in {report}")
        position = max(i for i, r in enumerate(rows) if r["report"] == report and r["statement"] == statement)
        rows.insert(position + 1, {"report": report, "statement": statement, "label": label,
                                   "fiscal_year": str(year), "amount": f"{delta:.2f}"})
        others = [y for y in {int(r["fiscal_year"]) for r in rows if r["report"] == report and r["statement"] == statement}
                  if y != year]
        for other in others:
            rows.insert(position + 2, {"report": report, "statement": statement, "label": label,
                                       "fiscal_year": str(other), "amount": "0.00"})
    return rows


def player_load(s, ticker, folder=".", as_of=None):
    kwargs = {} if as_of is None else {"as_of": as_of}
    return s.call("load_company", ticker, str(folder), **kwargs)


def issue_rows(company, kind):
    table = company.get("issues")
    if not isinstance(table, pd.DataFrame):
        raise CheckFailed(f"`company['issues']` should be a DataFrame, but it is {short(table)}.")
    missing = [c for c in ["kind", "statement", "fiscal_year", "item", "as_filed", "as_used", "sources"] if c not in table.columns]
    if missing:
        raise CheckFailed(f"`company['issues']` is missing the column(s) {missing}.")
    return table[table["kind"] == kind]

MANIFEST_SHA256 = "40e30144385f6e93f8fdc4f821c2d0ac9ff26f84456acc764e9e810ae7294d1d"

# ---- part 4: the pack -------------------------------------------------------------------------------
import time

_SECURITIES = pd.read_csv(ROOT / "securities.csv").set_index("ticker")
PACK_KEYS = ["profile", "checked", "issues", "articulation", "ratios", "peers", "quality", "valuation", "figures", "chart"]
PEER_METRICS = ["pe", "underlying_pe", "pb", "ev_ebitda"]
VALUATION_NAMES = ["wacc", "enterprise_value", "equity_value", "base_case", "range_low", "range_high",
                   "ev_ebitda_price", "pe_price"]
HOUSE_LIMIT_S = 60.0
_STATE = {}


def _pack(s, ticker, folder="."):
    key = (ticker, str(folder))
    if key not in _STATE:
        pack = s.call("analysis_pack", ticker, str(folder))
        if not isinstance(pack, dict):
            raise CheckFailed(f"`analysis_pack({ticker!r})` should return a dict, but it returned {short(pack)}.")
        missing = [k for k in PACK_KEYS if k not in pack]
        if missing:
            raise CheckFailed(f"`analysis_pack({ticker!r})` has no {missing} key(s). The brief lists the keys of a pack.")
        _STATE[key] = pack
    return _STATE[key]


def _packs(s):
    if "packs" not in _STATE:
        start = time.perf_counter()
        packs = s.call("build_packs", ".")
        _STATE["seconds"] = time.perf_counter() - start
        if not isinstance(packs, dict):
            raise CheckFailed(f"`build_packs()` should return a dict of packs keyed by ticker; it returned {short(packs)}.")
        _STATE["packs"] = packs
    return _STATE["packs"]


def _figure(pack, section, name, year):
    table = pack["figures"]
    rows = table[(table["section"] == section) & (table["name"] == name) & (table["fiscal_year"].astype(int) == int(year))]
    if len(rows) != 1:
        raise CheckFailed(f"The pack's figures should have one row for {section} {name} FY{year}; it has {len(rows)}.")
    return rows.iloc[0]


def _lines(ticker, keys, folder="."):
    ref = ref_load(ticker, folder)
    return sorted({line for key in keys for line in ref["sources"].get(key, [])})


@check("Forty packs in under a minute", category="efficiency", concept="ds.benchmarking",
       feedback="Find where the time goes: what does every pack recompute that is the same for all forty? Load, read "
                "and build anything shared once.")
def runtime(s):
    packs = _packs(s)
    expect.equal(sorted(packs), companies_in(), what="sorted(build_packs())")
    seconds = _STATE["seconds"]
    expect.true(seconds < HOUSE_LIMIT_S, f"build_packs() took {seconds:.1f} seconds for forty companies; the limit is "
                                         f"{HOUSE_LIMIT_S:.0f}.")
    for ticker, pack in packs.items():
        missing = [k for k in PACK_KEYS if k not in pack]
        expect.true(not missing, f"build_packs()[{ticker!r}] has no {missing} key(s).")


@check("A pack has every section the brief lists", concept="ds.subplots",
       feedback="Profile, the checked flag, issues, articulation, ratios, the peer summary, the quality review, the "
                "valuation, the figures table and the chart.")
def pack_shape(s):
    pack = _pack(s, "BWS")
    expect.true(bool(pack["checked"]), "Brightwater's figures articulate once its filing is loaded: `checked` should be True.")
    peers = pack["peers"]
    expect.true(isinstance(peers, pd.DataFrame) and list(peers.index) == PEER_METRICS
                and list(peers.columns) == ["company", "sector_median", "difference"],
                f"pack['peers'] should be indexed by {PEER_METRICS} with the columns company, sector_median, difference.")
    figures = pack["figures"]
    expect.true(isinstance(figures, pd.DataFrame)
                and list(figures.columns) == ["section", "name", "fiscal_year", "value", "sources"],
                "pack['figures'] should be a DataFrame with the columns section, name, fiscal_year, value, sources.")
    expect.true(isinstance(pack["quality"], pd.DataFrame) and isinstance(pack["valuation"], dict),
                "pack['quality'] is the quality review (a DataFrame) and pack['valuation'] the valuation (a dict).")


@check("The pack's sections hold research's figures", category="numerical", concept="fin.peer_comparison",
       feedback="Build the pack with the functions of parts 1 to 3; the peer summary compares the company with the "
                "median of its sector, the company included, ignoring undefined values.")
def pack_sections(s):
    pack = _pack(s, "BWS")
    loaded = s.call("load_company", "BWS", ".")
    for column in pack["ratios"].columns:
        mine, theirs = pack["ratios"][column], s.call("ratios", loaded)[column]
        expect.true(np.allclose(mine.to_numpy(dtype=float), theirs.to_numpy(dtype=float), equal_nan=True, rtol=1e-9),
                    f"pack['ratios']['{column}'] differs from ratios(load_company('BWS')).")
    peers = s.call("peer_table", ".")
    sector = peers[peers["sector"] == "Technology"]
    for metric in PEER_METRICS:
        row = pack["peers"].loc[metric]
        expect.true(np.isclose(row["company"], peers.loc["BWS", metric], equal_nan=True),
                    f"pack['peers'].loc['{metric}', 'company'] should be Brightwater's {metric} from peer_table().")
        expect.true(np.isclose(row["sector_median"], sector[metric].astype(float).median(), equal_nan=True),
                    f"pack['peers'].loc['{metric}', 'sector_median'] should be the median over its sector, the company included.")
    valuation = pack["valuation"]
    fcff, wacc = list(valuation["forecast"]["fcff"]), valuation["capital"]["wacc"]
    g = valuation["drivers"]["terminal_growth"]
    value = sum(x / (1 + wacc) ** (t + 1) for t, x in enumerate(fcff)) + fcff[-1] * (1 + g) / (wacc - g) / (1 + wacc) ** len(fcff)
    expect.close(valuation["enterprise_value"], value, rel=1e-6, what="the pack's enterprise value from its own forecast")


@check("Every number the pack publishes is in its figures table", concept="se.assertions",
       feedback="Every defined ratio in every year, the company's four multiples, every quality measure and, when the "
                "company is valued, the valuation's figures: one row each, with the value the section shows.")
def figures_complete(s):
    for ticker in ["BWS", "HLD"]:
        pack = _pack(s, ticker)
        for column in pack["ratios"].columns:
            for year, value in pack["ratios"][column].items():
                if pd.notna(value):
                    expect.close(_figure(pack, "ratios", column, year)["value"], float(value), rel=1e-9,
                                 what=f"{ticker} figures: ratios {column} FY{year}")
        peer_year = int(pack["ratios"].index.max())
        for metric in PEER_METRICS:
            value = pack["peers"].loc[metric, "company"]
            if pd.notna(value):
                expect.close(_figure(pack, "peers", metric, peer_year)["value"], float(value), rel=1e-9,
                             what=f"{ticker} figures: peers {metric}")
        for item in pack["quality"].itertuples():
            expect.close(_figure(pack, "quality", item.problem, item.fiscal_year)["value"], float(item.measure), rel=1e-9,
                         what=f"{ticker} figures: quality {item.problem}")
        valuation = pack["valuation"]
        if valuation["meaningful"]:
            for name in VALUATION_NAMES:
                _figure(pack, "valuation", name, peer_year)
        else:
            expect.true(not (pack["figures"]["section"] == "valuation").any(),
                        f"{ticker} is not valued, so the pack should publish no valuation figures.")


@check("Every published figure traces to the lines it was computed from", concept="se.assertions",
       feedback="A ratio's sources are the filing lines of every figure in its definition, in the versions the template "
                "uses: the restating report's line for a restated year, the corrected line for a sign error. A multiple "
                "also cites the line of prices.csv it priced from.")
def traceable(s):
    for ticker in ["BWS", "QLN", "BMH"]:
        pack = _pack(s, ticker)
        for row in pack["figures"].itertuples():
            expect.true(isinstance(row.sources, list), f"{ticker}: each figure's sources should be a list of lines.")
            expect.true(len(row.sources) > 0 or row.value == 0,
                        f"{ticker}: {row.section} {row.name} FY{row.fiscal_year} is {row.value:.6g} but cites no source line.")
        for ref in sorted({x for sources in pack["figures"]["sources"] for x in sources})[:400]:
            expect.true(line_text(".", ref) is not None, f"{ticker}: the source {ref!r} does not point at a line of a file.")
    cases = [
        ("BWS", "net_margin", 2025, [("income", "net_income_m", 2025), ("income", "revenue_m", 2025)]),
        ("QLN", "revenue_growth", 2025, [("income", "revenue_m", 2025), ("income", "revenue_m", 2024)]),
        ("BMH", "fcf_margin", 2025, [("cash_flow", "free_cash_flow_m", 2025), ("income", "revenue_m", 2025)]),
    ]
    for ticker, name, year, keys in cases:
        mine = sorted(_figure(_pack(s, ticker), "ratios", name, year)["sources"])
        expected = _lines(ticker, keys)
        expect.true(mine == expected, f"{ticker} {name} FY{year} cites {mine}; it is computed from {expected}.")
    pe = _figure(_pack(s, "BWS"), "peers", "pe", 2025)
    expected = _lines("BWS", [("balance", "shares_year_end_m", 2025), ("income", "net_income_m", 2025)])
    market = [x for x in pe["sources"] if str(x).startswith("prices.csv:")]
    row = line_text(".", market[0]) if len(market) == 1 else None
    expect.true(row is not None and row["ticker"] == "BWS" and row["date"] == "2026-10-30",
                "BWS's P/E should cite the line of prices.csv with its close on the price date.")
    expect.true(sorted(x for x in pe["sources"] if not str(x).startswith("prices.csv:")) == expected,
                f"BWS's P/E should cite the lines of its year-end shares and net income: {expected}.")


@check("A valuation cites the market lines it used", hidden=True, category="edge", concept="val.currency_consistency",
       feedback="The WACC rests on a yield, a beta and a price: the valuation's figures cite the lines of "
                "yield_curves.csv, securities.csv and prices.csv, for the company's own currency and date.")
def traceable_market(s):
    for ticker in ["YRP", "FNM"]:
        pack = _pack(s, ticker)
        sources = _figure(pack, "valuation", "wacc", 2025)["sources"]
        rows = [line_text(".", x) for x in sources if str(x).split(":")[0] in ("prices.csv", "yield_curves.csv", "securities.csv")]
        currency = _SECURITIES.loc[ticker, "currency"]
        expect.true(any(r and r.get("tenor") == "10Y" and r.get("currency") == currency and r.get("date") == "2026-10-30" for r in rows),
                    f"{ticker}'s WACC should cite the 10-year yield of its own currency on the valuation date.")
        expect.true(any(r and r.get("beta") and r.get("ticker") == ticker for r in rows), f"{ticker}'s WACC should cite its beta.")
        expect.true(any(r and r.get("close") and r.get("ticker") == ticker for r in rows), f"{ticker}'s WACC should cite its price.")


@check("The chart: four titled panels, money in the company's currency", concept="ds.subplots",
       feedback="A two-by-two Figure, every panel titled, the currency named wherever money is drawn, and a valuation "
                "panel that shows the range against the price, or says why there is none.")
def chart(s):
    import matplotlib.figure
    from qcheck import chart_title
    for ticker in ["YRP", "HLD"]:
        figure = _pack(s, ticker)["chart"]
        expect.true(isinstance(figure, matplotlib.figure.Figure), f"pack['chart'] for {ticker} should be a matplotlib Figure.")
        panels = {}  # a twin axis shares its panel's position: one panel, not two
        for ax in figure.axes:
            panels.setdefault(tuple(np.round(ax.get_position().bounds, 4)), []).append(ax)
        expect.true(len(panels) == 4, f"{ticker}'s chart should have four panels; it has {len(panels)}.")
        titles = [" ".join(chart_title(ax) for ax in group).strip() for group in panels.values()]
        expect.true(all(titles), f"Every panel of {ticker}'s chart needs a title: {titles}.")
        text = " ".join(titles + [ax.get_xlabel() + " " + ax.get_ylabel() for ax in figure.axes])
        currency = _SECURITIES.loc[ticker, "currency"]
        expect.true(currency in text, f"{ticker}'s chart should name its currency ({currency}) where it draws money.")


@check("Every pack: checked figures, the right companies valued, sources throughout", hidden=True, category="edge",
       concept="val.multiple_pitfalls",
       feedback="All forty load cleanly once corrected; banks, insurers, companies without operating profit and those "
                "whose whole sensitivity table is at or below zero are not valued by DCF; no value per share goes below zero; "
                "every figure in every pack has a source.")
def every_pack(s):
    packs = _packs(s)
    for ticker, pack in packs.items():
        expect.true(bool(pack["checked"]), f"A pack in the delivery is not `checked`, although every company articulates once corrected.")
        ref = ref_load(ticker)
        y = max(ref["years"]["income"])
        u_ebitda = ref["values"][("income", "ebitda_m", y)] - ref["values"][("income", "other_operating_income_m", y)]
        should = _SECURITIES.loc[ticker, "sector"] != "Financials" and u_ebitda > 0
        valuation = pack["valuation"]
        grid = valuation.get("sensitivity")
        if should and not valuation["meaningful"] and isinstance(grid, pd.DataFrame):
            should = float(grid.to_numpy(dtype=float).max()) > 0   # declined: every share at or below zero
        expect.true(bool(valuation["meaningful"]) == should,
                    "A pack values a company the house does not value by DCF, or declines one it does.")
        if valuation["meaningful"]:
            expect.true(valuation["range"][0] >= 0 and valuation["base_case"] >= 0,
                        "A pack shows a value per share below zero; a share cannot be worth less than nothing.")
        expect.true(all(isinstance(r.sources, list) and (r.sources or r.value == 0) for r in pack["figures"].itertuples()),
                    "A pack has figures without sources.")


@check("A pack built on figures that do not articulate says so", hidden=True, category="edge", concept="se.assertions",
       feedback="When an identity still fails, the pack is not `checked` and its issues show the break, so that nobody "
                "reads its ratios without knowing.")
def surfaced(s):
    def change(folder):
        def transpose(rows, chart):
            for row in rows:
                if row["report"] == "FY2025" and row["statement"] == "balance" and row["fiscal_year"] == "2025" \
                        and chart.get(("balance", row["label"])) == "receivables_m":
                    row["amount"] = "517.69"
            return rows
        edit_filing(folder, "FNM", transpose)
    folder = make_variant("broken", change)
    pack = _pack(s, "FNM", folder)
    expect.true(not bool(pack["checked"]), "A pack built on figures with a broken identity should not be `checked`.")
    issues = pack["issues"]
    expect.true(((issues["kind"] == "identity") & (issues["item"] == "current_assets")).any(),
                "The pack's issues should show the identity that failed.")


def _faults(s):
    original = s.fn("analysis_pack")

    def wrap(corrupt):
        def faulty(*args, **kwargs):
            pack = dict(original(*args, **kwargs))
            corrupt(pack)
            return pack
        return faulty

    def net_cash(pack):
        table = pack["ratios"].copy()
        table["net_debt"] = table["net_debt"].abs()
        table["net_debt_to_ebitda"] = table["net_debt_to_ebitda"].abs()
        pack["ratios"] = table

    def negative_pe(pack):
        peers = pack["peers"].copy()
        if pd.isna(peers.loc["pe", "company"]) and pack["profile"]["sector"] != "Financials":
            peers.loc["pe", "company"] = -8.4
            peers.loc["pe", "difference"] = -8.4 - peers.loc["pe", "sector_median"]
        pack["peers"] = peers

    def silent_sign(pack):
        issues = pack["issues"]
        pack["issues"] = issues[issues["kind"] != "sign_error"].copy()

    def late_terminal(pack):
        valuation = dict(pack["valuation"])
        if valuation.get("meaningful"):
            ev, share, wacc = valuation["enterprise_value"], valuation["terminal_share"], valuation["capital"]["wacc"]
            terminal = share * ev
            new_ev = ev - terminal + terminal / (1 + wacc)
            shares = valuation["capital"]["equity_value"] / valuation["price"]   # year-end shares
            valuation["equity_value"] -= ev - new_ev
            valuation["enterprise_value"] = new_ev
            valuation["base_case"] = max(valuation["equity_value"] / shares, 0.0)
            valuation["terminal_share"] = terminal / (1 + wacc) / new_ev
        pack["valuation"] = valuation

    def lost_sources(pack):
        figures = pack["figures"].copy()
        figures["sources"] = [[] for _ in range(len(figures))]
        pack["figures"] = figures

    return {
        "reports a net-cash company's net debt as positive": wrap(net_cash),
        "gives a loss-maker a negative P/E": wrap(negative_pe),
        "drops sign errors from its issues": wrap(silent_sign),
        "discounts the terminal value a year too far": wrap(late_terminal),
        "loses the sources of its figures": wrap(lost_sources),
    }


@check("Your tests pass on the correct system", concept="se.unit_tests",
       feedback="A test that fails on correct code asserts something that is not true. Assert on figures you have "
                "worked out from the filings or from the definitions.")
def tests_sound(s):
    tests = s.tests()
    expect.true(len(tests) >= 2, f"Write at least two test functions; I found {len(tests)}.")
    s.expect_tests_pass()


@check("Your tests catch at least three of five faulty packs", concept="se.unit_tests",
       feedback="Choose awkward companies: one with net cash, one with losses, one with a sign error. Assert on what "
                "the pack publishes: values, undefined values, issues, the valuation's own arithmetic, the sources.")
def tests_catch(s):
    caught, missed = [], []
    for fault, faulty in _faults(s).items():
        try:
            s.expect_tests_catch("analysis_pack", faulty, fault)
            caught.append(fault)
        except CheckFailed as failure:
            if "None of your tests passes" in str(failure):
                raise
            missed.append(fault)
    expect.true(len(caught) >= 3, f"Your tests catch {len(caught)} of the five faults. They do not notice a pack that "
                                  + "; or one that ".join(missed) + ".")


@check("FINDINGS reproduce from your own packs", concept="se.reproducibility",
       feedback="Count from the packs build_packs returns: sign errors in their issues, restated_down problems in their "
                "reviews, problems raised, companies valued and verdicts. The note is checked for length only.")
def findings(s):
    tickers = tuple(companies_in())
    found = s.findings({"packs": "number", "seconds": "number", "sign_errors": "number", "restated_down": "number",
                        "problems": "number", "most_flagged": tickers, "valued": "number", "above_range": "number",
                        "note": "text"})
    packs = _packs(s)
    problems = {t: len(p["quality"]) for t, p in packs.items()}
    valued = [p for p in packs.values() if p["valuation"]["meaningful"]]
    expect.equal(int(found["packs"]), len(packs), what="FINDINGS['packs']")
    expect.true(0 < float(found["seconds"]) < HOUSE_LIMIT_S, "FINDINGS['seconds'] should be your measured time for build_packs, under a minute.")
    expect.equal(int(found["sign_errors"]), len(manifest()["sign_errors"]), what="FINDINGS['sign_errors'] (the delivery has this many)")
    expect.equal(int(found["sign_errors"]), int(sum((p["issues"]["kind"] == "sign_error").sum() for p in packs.values())),
                 what="FINDINGS['sign_errors'] against your packs")
    downs = sum(bool((p["quality"]["problem"] == "restated_down").any()) for p in packs.values())
    expect.equal(int(found["restated_down"]), downs, what="FINDINGS['restated_down'] against your packs")
    expect.equal(int(found["problems"]), sum(problems.values()), what="FINDINGS['problems'] against your packs")
    expect.true(problems[found["most_flagged"]] == max(problems.values()),
                f"FINDINGS['most_flagged'] is {found['most_flagged']}, with {problems[found['most_flagged']]} problems; "
                f"your packs raise {max(problems.values())} for another company.")
    expect.equal(int(found["valued"]), len(valued), what="FINDINGS['valued'] against your packs")
    expect.equal(int(found["above_range"]), sum(p["valuation"]["verdict"] == "above the range" for p in valued),
                 what="FINDINGS['above_range'] against your packs")

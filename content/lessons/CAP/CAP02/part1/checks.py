"""CAP02 part 1 checks. Assembled from the author's checks_common.py and checks_part1.py."""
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

# ---- part 1: the statement loader ---------------------------------------------------------------------

FIELDS_OK = "Each statement should be a DataFrame indexed by `fiscal_year` with exactly the template's columns."


def _company(s, ticker, folder=".", as_of=None):
    company = player_load(s, ticker, folder, as_of)
    if not isinstance(company, dict):
        raise CheckFailed(f"`load_company({ticker!r})` should return a dict, but it returned {short(company)}.")
    for key in ["profile", "income", "balance", "cash_flow", "sources", "issues", "articulation"]:
        if key not in company:
            raise CheckFailed(f"`load_company({ticker!r})` has no {key!r} key. The brief lists the keys it returns.")
    return company


def _first_difference(company, ref):
    for statement in STATEMENTS:
        mine = company[statement]
        expected = ref_frame(ref, statement)
        if list(mine.index) != list(expected.index):
            return f"`{statement}` covers the years {list(mine.index)}, not {list(expected.index)}"
        for year in expected.index:
            for field in TEMPLATE[statement]:
                a, b = mine.loc[year, field], expected.loc[year, field]
                try:
                    differs = not (abs(float(a) - float(b)) <= 0.005)
                except (TypeError, ValueError):
                    differs = True
                if differs:
                    return f"`{statement}` {field} for FY{year} is {short(a)}, but the filings give {b:.2f}"
    return None  # equal to the half-unit: a representation difference, not a wrong figure


@check("Brightwater loads into the firm's template", concept="ds.data_cleaning",
       feedback="Three DataFrames indexed by fiscal_year with exactly research_rules.TEMPLATE's columns, in order.")
def template_shape(s):
    company = _company(s, "BWS")
    expect.equal(company["profile"], {"ticker": "BWS", "name": "Brightwater Software", "sector": "Technology",
                                      "currency": "GBP"}, what="company['profile']")
    for statement in STATEMENTS:
        table = company[statement]
        expect.is_type(table, pd.DataFrame, what=f"company[{statement!r}]")
        expect.equal(list(table.columns), TEMPLATE[statement], what=f"list(company[{statement!r}].columns)")
        expected_years = list(range(2020 if statement == "balance" else 2021, 2026))
        expect.equal([int(y) for y in table.index], expected_years, what=f"list(company[{statement!r}].index)")
        expect.true(table.index.name == "fiscal_year", f"company[{statement!r}] should be indexed by `fiscal_year`.")
        expect.true(all(str(t).startswith("float") for t in table.dtypes),
                    f"every column of company[{statement!r}] should be a float.")
    expect.close(company["income"].loc[2025, "revenue_m"], 313.23, kind="money", what="BWS revenue FY2025")
    expect.close(company["income"].loc[2025, "operating_expenses_m"], 111.99, kind="money",
                 what="BWS operating_expenses_m FY2025 (Brightwater prints its costs as negatives)")
    expect.close(company["cash_flow"].loc[2025, "free_cash_flow_m"], 59.13, kind="money",
                 what="BWS free_cash_flow_m FY2025 (derived: CFO + capex + capitalised development)")


@check("All forty companies load to the figures their filings support", category="numerical",
       concept="ds.data_cleaning",
       feedback="Compare a company's figures with its filing line by line: labels the chart does not know, lines "
                "split in two, costs printed as negatives, nil lines left out and restated comparatives all "
                "change what the template should hold.")
def all_forty(s):
    digests = manifest()["truth_digest"]
    wrong = []
    for ticker in companies_in():
        company = _company(s, ticker)
        try:
            ok = digest_of(company) == digests[ticker]
        except Exception:  # noqa: BLE001 - a malformed table is reported below
            ok = False
        if not ok:
            reason = _first_difference(company, ref_load(ticker))
            if reason is not None:
                wrong.append((ticker, reason))
    if wrong:
        ticker, reason = wrong[0]
        others = ", ".join(t for t, _ in wrong[1:6])
        raise CheckFailed(f"{len(wrong)} of the forty companies do not load to their true figures. {ticker}: {reason}."
                          + (f" Also: {others}." if others else ""))


@check("The five figures printed with the wrong sign are corrected and reported", concept="se.assertions",
       feedback="A figure whose sign is wrong breaks every identity it appears in by twice its size. Correct it "
                "only when one figure explains every break, and say so in the issues.")
def sign_errors(s):
    for item in manifest()["sign_errors"]:
        company = _company(s, item["ticker"])
        rows = issue_rows(company, "sign_error")
        hit = rows[(rows["item"] == item["field"]) & (rows["fiscal_year"] == item["fiscal_year"])
                   & (rows["statement"] == item["statement"])]
        expect.true(len(hit) == 1, f"{item['ticker']}: there is no `sign_error` issue for {item['statement']} "
                                   f"{item['field']} FY{item['fiscal_year']}. Its filing prints that figure with the "
                                   "wrong sign, and the system must say so, not fix it quietly.")
        expect.close(company[item["statement"]].loc[item["fiscal_year"], item["field"]], item["true"], kind="money",
                     what=f"{item['ticker']} {item['field']} FY{item['fiscal_year']} after correction")
        expect.close(hit["as_used"].iloc[0], item["true"], kind="money", what=f"{item['ticker']} issue as_used")
        expect.close(hit["as_filed"].iloc[0], -item["true"], kind="money", what=f"{item['ticker']} issue as_filed")
        others = issue_rows(company, "sign_error")
        expect.true(len(others) == 1, f"{item['ticker']} reports {len(others)} sign errors; its filing has one.")
    clean = _company(s, "WRH")
    expect.true(issue_rows(clean, "sign_error").empty, "WRH's filing has no sign errors, but your loader reports some.")


@check("Restated figures are reported, and nothing else is", concept="fin.point_in_time_fundamentals",
       feedback="A restatement is a figure whose latest published version differs from its first. Remember that a "
                "report which leaves a line out says that figure is nil for the years it presents.")
def restatements(s):
    for item in manifest()["restatements"]:
        company = _company(s, item["ticker"])
        rows = issue_rows(company, "restatement")
        reported = {(r.statement, r.item, int(r.fiscal_year)) for r in rows.itertuples()}
        expected = {(f["statement"], f["field"], item["fiscal_year"]) for f in item["figures"]}
        missing = sorted(expected - reported)
        extra = sorted(reported - expected)
        expect.true(not missing, f"{item['ticker']}: these restated figures are not reported: {missing[:4]}.")
        expect.true(not extra, f"{item['ticker']}: these figures are reported as restated but were not: {extra[:4]}.")
        for f in item["figures"]:
            row = rows[(rows["statement"] == f["statement"]) & (rows["item"] == f["field"])].iloc[0]
            expect.close(row["as_filed"], f["original"], kind="money",
                         what=f"{item['ticker']} {f['field']} FY{item['fiscal_year']} as_filed (first published)")
            expect.close(row["as_used"], f["restated"], kind="money",
                         what=f"{item['ticker']} {f['field']} FY{item['fiscal_year']} as_used (latest)")
    for ticker in ["BWS", "TMH", "GRB"]:
        expect.true(issue_rows(_company(s, ticker), "restatement").empty,
                    f"{ticker} restated nothing, but your loader reports restatements for it.")


@check("Every figure names the filing lines it came from", concept="se.assertions",
       feedback="A source is 'filings/<ticker>.csv:<line>', counting the header as line 1, and it must be the line of "
                "the version the template uses. A figure printed on two lines has two sources.")
def sources(s):
    for ticker, statement, field, year in [("BWS", "income", "revenue_m", 2025), ("BMH", "income", "operating_expenses_m", 2023),
                                           ("QLN", "income", "revenue_m", 2024), ("SRR", "balance", "long_term_debt_m", 2022),
                                           ("BWS", "cash_flow", "free_cash_flow_m", 2025), ("KGN", "balance", "short_term_debt_m", 2023)]:
        company = _company(s, ticker)
        table = company["sources"]
        expect.true(isinstance(table, dict), "`company['sources']` should be a dict keyed by (statement, field, fiscal_year).")
        key = (statement, field, year)
        expect.true(key in table, f"{ticker}: `company['sources']` has no entry for {key}.")
        mine = sorted(str(x) for x in table[key])
        expected = ref_load(ticker)["sources"][key]
        if mine != expected:
            detail = [line_text(".", ref) for ref in mine[:3]]
            raise CheckFailed(f"{ticker} {key}: your sources are {mine}, which point at {detail}; the figure comes from "
                              f"{len(expected)} line(s) of the report that last published it.")


@check("An unknown ticker is refused", category="edge", concept="se.assertions",
       feedback="A ticker with no filing should raise ValueError, not return an empty company.")
def unknown(s):
    expect.raises(ValueError, s.fn("load_company"), "ZZZ", ".")


@check("Point in time: a past date sees only what had been published", hidden=True, category="edge",
       concept="fin.point_in_time_fundamentals",
       feedback="An annual report for FY t is published on 1 March of t + 1. On an earlier date, neither it nor the "
                "comparatives it restates exist yet; the analysis uses the versions known then.")
def point_in_time(s):
    company = _company(s, "QLN", ".", "2025-06-30")
    expect.equal([int(y) for y in company["income"].index], [2021, 2022, 2023, 2024], what="QLN years known on 2025-06-30")
    original = next(f for r in manifest()["restatements"] if r["ticker"] == "QLN"
                    for f in r["figures"] if f["field"] == "revenue_m")
    expect.close(company["income"].loc[2024, "revenue_m"], original["original"], kind="money",
                 what="QLN revenue FY2024 as known on 2025-06-30")
    expect.true(issue_rows(company, "restatement").empty, "On 2025-06-30 nothing about QLN had yet been restated.")
    early = _company(s, "CFA", ".", "2024-02-29")
    expect.equal([int(y) for y in early["income"].index], [2021, 2022], what="CFA years known on 2024-02-29")
    expect.equal([int(y) for y in early["balance"].index], [2020, 2021, 2022], what="CFA balance-sheet years on 2024-02-29")


@check("A label nobody has mapped is reported, never guessed or dropped", hidden=True, category="edge",
       concept="ds.data_cleaning",
       feedback="Report every line whose label is in neither the chart nor your own mapping, with its source, and let "
                "the identities show what its absence breaks.")
def unmapped(s):
    def change(folder):
        def relabel(rows, chart):
            for row in rows:
                if row["report"] == "FY2025" and row["statement"] == "balance" \
                        and chart.get(("balance", row["label"])) == "inventory_m":
                    row["label"] = "Stock of finished and unfinished goods"
            return rows
        edit_filing(folder, "STC", relabel)
    folder = make_variant("unmapped", change)
    company = _company(s, "STC", folder)
    rows = issue_rows(company, "unmapped")
    expect.true((rows["item"] == "Stock of finished and unfinished goods").sum() == 2,
                "STC's FY2025 report prints its inventories under a label nobody has mapped (on two lines, one per year); "
                f"I expected two `unmapped` issues for it, and found {short(list(rows['item']))}.")
    hit = rows[rows["item"] == "Stock of finished and unfinished goods"]
    expect.true(all(len(x) == 1 and line_text(folder, x[0]) and line_text(folder, x[0])["label"].startswith("Stock")
                    for x in hit["sources"]), "Each unmapped issue should name the line it was found on.")
    broken = issue_rows(company, "identity")
    expect.true(((broken["item"] == "current_assets") & (broken["fiscal_year"] == 2025)).any(),
                "Without its inventory line, STC's FY2025 current assets no longer add up, and the issues should say so.")


@check("A break that no single sign explains is reported and left as filed", hidden=True, category="edge",
       concept="se.assertions",
       feedback="When no one figure's sign explains a broken identity, report the identity (with the difference and the "
                "lines involved) and keep every figure as filed. Never recompute a figure to make an identity hold.")
def unexplained_break(s):
    def change(folder):
        def transpose(rows, chart):
            for row in rows:
                if row["report"] == "FY2025" and row["statement"] == "balance" and row["fiscal_year"] == "2025" \
                        and chart.get(("balance", row["label"])) == "receivables_m":
                    row["amount"] = "517.69"   # 571.69 with two digits swapped
            return rows
        edit_filing(folder, "FNM", transpose)
    folder = make_variant("transposed", change)
    company = _company(s, "FNM", folder)
    expect.close(company["balance"].loc[2025, "receivables_m"], 517.69, kind="money",
                 what="FNM receivables FY2025 (keep the figure as filed)")
    expect.true(issue_rows(company, "sign_error").empty, "No sign explains this break, but your loader claims a sign error.")
    broken = issue_rows(company, "identity")
    found = {(r.item, int(r.fiscal_year)) for r in broken.itertuples()}
    expect.true({("current_assets", 2025), ("working_capital", 2025)} <= found,
                f"FNM's FY2025 receivables no longer agree with its current assets or its working-capital movement; "
                f"the issues should report both identities for FY2025. They report {sorted(found)}.")
    row = broken[(broken["item"] == "current_assets") & (broken["fiscal_year"] == 2025)].iloc[0]
    expect.close(abs(row["as_filed"]), 54.0, kind="money", what="the size of the current_assets break (as_filed)")
    expect.true(any(line_text(folder, x) and line_text(folder, x)["amount"] == "517.69" for x in row["sources"]),
                "The identity issue's sources should include the lines of the figures it reads.")


@check("A sign error on a line that can be either sign is found from the identities", hidden=True, category="edge",
       concept="se.assertions",
       feedback="Some lines (net borrowing, share issues and buy-backs, working-capital movements) can be positive or "
                "negative, so only the identities reveal a wrong sign. Look for the one figure that explains every break.")
def variable_sign(s):
    def change(folder):
        def flip(rows, chart):
            for row in rows:
                if row["report"] == "FY2025" and row["fiscal_year"] == "2025" and row["statement"] == "cash_flow" \
                        and chart.get(("cash_flow", row["label"])) == "shares_issued_repurchased_m":
                    row["amount"] = f"{-float(row['amount']):.2f}"
            return rows
        edit_filing(folder, "FNM", flip)
    folder = make_variant("flipped", change)
    company = _company(s, "FNM", folder)
    rows = issue_rows(company, "sign_error")
    expect.true(len(rows) == 1 and rows["item"].iloc[0] == "shares_issued_repurchased_m",
                f"FNM's FY2025 buy-back is printed as an issue of shares; expected one sign error on "
                f"shares_issued_repurchased_m, found {short(list(rows['item']))}.")
    expect.close(company["cash_flow"].loc[2025, "shares_issued_repurchased_m"], -164.90, kind="money",
                 what="FNM shares_issued_repurchased_m FY2025 after correction")
    expect.true(issue_rows(company, "identity").empty, "Once the sign is corrected every identity holds.")

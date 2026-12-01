# Part 2: Analytics.
# Research's reference solution to part 1 is below. Write ratios, peer_table and quality_review to Tobias's
# specification; the briefing has research's definitions.

# ---- Part 1: the statement loader (research's reference solution) ----------------------------------------
# load_company turns a company's filings, as filed, into the firm's template: checked, corrected only where
# the evidence singles out one figure, and with every figure traceable to the lines it came from.
from pathlib import Path

import numpy as np
import pandas as pd

from research_rules import COSTS, DERIVED, IDENTITIES, TEMPLATE, TOLERANCE

STATEMENTS = ["income", "balance", "cash_flow"]

# Labels research's chart had not seen. Each was read against its company's filing before it was added.
EXTRA_LABELS = {
    ("income", "Revenue from contracts with customers"): "revenue_m",
    ("balance", "Receivables from customers"): "receivables_m",
    ("balance", "Deferred tax, provisions and other liabilities"): "other_non_current_liabilities_m",
}


def published(report):
    """An annual report for FY t is published on 1 March of t + 1."""
    return pd.Timestamp(int(report[2:]) + 1, 3, 1)


def chart_of_accounts(folder):
    """{(statement, label): field}, where an empty field means a line research does not use."""
    chart = pd.read_csv(Path(folder) / "chart_of_accounts.csv", keep_default_na=False)
    mapping = {(row.statement, row.label): row.field for row in chart.itertuples()}
    mapping.update(EXTRA_LABELS)
    return mapping


def read_filing(ticker, folder, as_of):
    """The filing's lines published by `as_of`, each with its field and its line reference."""
    name = f"filings/{ticker}.csv"
    lines = pd.read_csv(Path(folder) / name)
    lines["source"] = [f"{name}:{number}" for number in range(2, len(lines) + 2)]  # line 1 is the header
    lines["published"] = lines["report"].map(published)
    if as_of is not None:
        lines = lines[lines["published"] <= pd.Timestamp(as_of)]
    if lines.empty:
        raise ValueError(f"no accounts for {ticker} were published by {as_of}")
    chart = chart_of_accounts(folder)
    lines["field"] = [chart.get((s, label)) for s, label in zip(lines["statement"], lines["label"])]
    return lines


def presents_costs_negative(lines):
    """True when most of the company's printed cost lines are negative: its convention, not an error."""
    costs = lines[(lines["statement"] == "income") & lines["field"].isin(COSTS) & (lines["amount"] != 0)]
    return (costs["amount"] < 0).sum() > (costs["amount"] > 0).sum()


def versions(lines):
    """Every published version of every template figure: one row per report, statement, field and year.
    A line a report leaves out is nil for the years that report presents."""
    mapped = lines[lines["field"].notna() & (lines["field"] != "")]
    summed = (mapped.groupby(["report", "statement", "field", "fiscal_year"])
              .agg(amount=("amount", "sum"), source=("source", list)).reset_index())
    frames = []
    for (report, statement), presented in lines.groupby(["report", "statement"]):
        years = sorted(presented["fiscal_year"].unique())
        filed = [f for f in TEMPLATE[statement] if (statement, f) not in DERIVED]
        grid = pd.MultiIndex.from_product([[report], [statement], filed, years],
                                          names=["report", "statement", "field", "fiscal_year"])
        frames.append(pd.DataFrame(index=grid).reset_index())
    full = pd.concat(frames).merge(summed, how="left", on=["report", "statement", "field", "fiscal_year"])
    full["amount"] = full["amount"].fillna(0.0)
    full["source"] = [s if isinstance(s, list) else [] for s in full["source"]]
    full["published"] = full["report"].map(published)
    return full.sort_values(["statement", "field", "fiscal_year", "published"])


def identity_table(statements):
    """Every identity in every income-statement year: the sum of its terms (zero when it holds)."""
    rows = []
    for name, terms in IDENTITIES.items():
        for year in statements["income"].index:
            total = 0.0
            for coefficient, statement, field, lag in terms:
                table = statements[statement]
                value = table[field].get(year - lag, np.nan)
                total += coefficient * value
            rows.append({"identity": name, "fiscal_year": int(year), "difference": float(total)})
    table = pd.DataFrame(rows)
    table["holds"] = table["difference"].abs() <= TOLERANCE
    return table


def figures_in(name, year):
    """(statement, field, year) of every figure an identity reads in `year`."""
    return [(statement, field, year - lag) for _, statement, field, lag in IDENTITIES[name]]


def find_sign_errors(statements):
    """Figures whose sign, flipped, restores every identity they appear in. Returns the list of figures
    flipped, and changes `statements` in place."""
    flipped = []
    while True:
        table = identity_table(statements)
        broken = table[~table["holds"]]
        if broken.empty:
            return flipped
        candidates = set()
        for row in broken.itertuples():
            for statement, field, year in figures_in(row.identity, row.fiscal_year):
                value = statements[statement][field].get(year, np.nan)
                if pd.notna(value) and abs(value) > TOLERANCE:
                    candidates.add((statement, field, year))
        fixes = []
        failing = int((~table["holds"]).sum())
        for figure in sorted(candidates):
            statement, field, year = figure
            statements[statement].loc[year, field] *= -1
            after = identity_table(statements).set_index(["identity", "fiscal_year"])["holds"]
            statements[statement].loc[year, field] *= -1
            reads = [key for key in after.index if figure in figures_in(*key)]
            if all(after[key] for key in reads) and int((~after).sum()) < failing:
                fixes.append(figure)
        if len(fixes) != 1:
            return flipped  # nothing, or more than one figure, would explain the breaks: report, do not guess
        statement, field, year = fixes[0]
        statements[statement].loc[year, field] *= -1
        flipped.append(fixes[0])


def load_company(ticker, folder=".", as_of=None):
    """The company's statements in the firm's template, with the source lines of every figure and every
    problem found on the way: labels not mapped, restatements, sign errors and identities that fail."""
    folder = Path(folder)
    securities = pd.read_csv(folder / "securities.csv").set_index("ticker")
    if ticker not in securities.index or not (folder / "filings" / f"{ticker}.csv").exists():
        raise ValueError(f"unknown ticker {ticker!r}: no filing and security record for it")
    row = securities.loc[ticker]
    profile = {"ticker": ticker, "name": row["name"], "sector": row["sector"], "currency": row["currency"]}

    lines = read_filing(ticker, folder, as_of)
    issues = []
    for line in lines[lines["field"].isna()].itertuples():
        issues.append({"kind": "unmapped", "statement": line.statement, "fiscal_year": int(line.fiscal_year),
                       "item": line.label,
                       "as_filed": float(line.amount), "as_used": np.nan, "sources": [line.source]})
    if presents_costs_negative(lines):
        is_cost = (lines["statement"] == "income") & lines["field"].isin(COSTS)
        lines.loc[is_cost, "amount"] = -lines.loc[is_cost, "amount"]

    every = versions(lines)
    statements, sources = {}, {}
    for statement in STATEMENTS:
        own = every[every["statement"] == statement]
        latest = own.groupby(["field", "fiscal_year"]).tail(1)
        first = own.groupby(["field", "fiscal_year"]).head(1).set_index(["field", "fiscal_year"])
        for item in latest.itertuples():
            original = first.loc[(item.field, item.fiscal_year)]
            if abs(original["amount"] - item.amount) > TOLERANCE:
                issues.append({"kind": "restatement", "statement": statement, "fiscal_year": int(item.fiscal_year),
                               "item": item.field,
                               "as_filed": float(original["amount"]), "as_used": float(item.amount),
                               "sources": item.source})
            sources[(statement, item.field, int(item.fiscal_year))] = item.source
        table = latest.pivot(index="fiscal_year", columns="field", values="amount")
        for (st, field), parts in DERIVED.items():
            if st == statement:
                table[field] = sum(table[f] for _, f in parts).round(2)
                for year in table.index:
                    sources[(st, field, int(year))] = sorted(
                        {ref for _, f in parts for ref in sources[(st, f, int(year))]})
        table = table.reindex(columns=TEMPLATE[statement]).astype(float).sort_index()
        table.index = table.index.astype(int)
        table.index.name = "fiscal_year"
        statements[statement] = table

    printed = {key: statements[key[0]].loc[key[2], key[1]] for key in sources if key[0] in statements}
    for statement, field, year in find_sign_errors(statements):
        issues.append({"kind": "sign_error", "statement": statement, "fiscal_year": year, "item": field,
                       "as_filed": float(printed[(statement, field, year)]),
                       "as_used": float(statements[statement].loc[year, field]),
                       "sources": sources[(statement, field, year)]})
        for (st, derived), parts in DERIVED.items():
            if st == statement and field in [f for _, f in parts]:
                statements[st].loc[year, derived] = round(sum(statements[st].loc[year, f] for _, f in parts), 2)

    articulation = identity_table(statements)
    for row in articulation[~articulation["holds"]].itertuples():
        refs = sorted({ref for key in figures_in(row.identity, row.fiscal_year) for ref in sources.get(key, [])})
        issues.append({"kind": "identity", "statement": None, "fiscal_year": int(row.fiscal_year),
                       "item": row.identity,
                       "as_filed": float(row.difference), "as_used": np.nan, "sources": refs})
    issues = pd.DataFrame(issues, columns=["kind", "statement", "fiscal_year", "item", "as_filed", "as_used", "sources"])
    return {"profile": profile, **statements, "sources": sources, "issues": issues, "articulation": articulation}

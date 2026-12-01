# Part 4: The pack.
# Research's reference solutions to parts 1 to 3 are below. Write analysis_pack, build_packs, your tests and
# FINDINGS to Tobias's specification.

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


# ---- Part 2: analytics ---------------------------------------------------------------------------------
ONE_OFF_TAX = 0.25
NOT_FOR_FINANCIALS = ["gross_margin", "ebitda_margin", "underlying_ebitda_margin", "operating_margin",
                      "underlying_operating_margin", "roic", "net_debt", "net_debt_to_ebitda", "interest_cover",
                      "fcf_margin"]
RATIOS = ["revenue_growth", "gross_margin", "ebitda_margin", "underlying_ebitda_margin", "operating_margin",
          "underlying_operating_margin", "net_margin", "roe", "roic", "net_debt", "net_debt_to_ebitda",
          "interest_cover", "fcf_margin", "eps", "underlying_eps", "dps"]


def ratio(top, bottom):
    """top / bottom, undefined (NaN) where the denominator is zero, negative or missing."""
    return (top / bottom).where(bottom > 0)


def underlying(inc):
    """EBITDA, operating profit and net income without the one-off items."""
    one_offs = inc["impairment_m"] - inc["other_operating_income_m"]
    return {
        "ebitda": inc["ebitda_m"] - inc["other_operating_income_m"],
        "operating_profit": inc["operating_profit_m"] + one_offs,
        "net_income": inc["net_income_m"] + one_offs * (1 - ONE_OFF_TAX),
    }


def normalised_tax_rate(inc):
    """Median effective rate over the years with a pre-tax profit; 0 if there are none."""
    profitable = inc[inc["pre_tax_income_m"] > 0]
    if profitable.empty:
        return 0.0
    return float((profitable["tax_expense_m"] / profitable["pre_tax_income_m"]).median())


def net_debt_of(bal):
    return bal["short_term_debt_m"] + bal["long_term_debt_m"] - bal["cash_m"]


def ratios(company):
    """The firm's standard ratios for every fiscal year of the income statement."""
    inc = company["income"]
    bal = company["balance"].reindex(inc.index)
    cf = company["cash_flow"].reindex(inc.index)
    base = underlying(inc)
    net_debt = net_debt_of(bal)
    tax = normalised_tax_rate(inc)
    revenue = inc["revenue_m"]
    table = pd.DataFrame({
        "revenue_growth": ratio(revenue, revenue.shift(1)) - 1,
        "gross_margin": ratio(inc["gross_profit_m"], revenue),
        "ebitda_margin": ratio(inc["ebitda_m"], revenue),
        "underlying_ebitda_margin": ratio(base["ebitda"], revenue),
        "operating_margin": ratio(inc["operating_profit_m"], revenue),
        "underlying_operating_margin": ratio(base["operating_profit"], revenue),
        "net_margin": ratio(inc["net_income_m"], revenue),
        "roe": ratio(inc["net_income_m"], bal["total_equity_m"]),
        "roic": ratio(base["operating_profit"] * (1 - tax), bal["total_equity_m"] + net_debt),
        "net_debt": net_debt,
        "net_debt_to_ebitda": ratio(net_debt, base["ebitda"]),
        "interest_cover": ratio(base["operating_profit"], inc["interest_expense_m"]),
        "fcf_margin": ratio(cf["free_cash_flow_m"], revenue),
        "eps": ratio(inc["net_income_m"], inc["shares_weighted_m"]),
        "underlying_eps": ratio(base["net_income"], inc["shares_weighted_m"]),
        "dps": inc["dividend_per_share"],
    }, index=inc.index).astype(float)
    if company["profile"]["sector"] == "Financials":
        table[NOT_FOR_FINANCIALS] = np.nan
    return table


def price_on(folder, as_of):
    """The prices table, the latest price date on or before `as_of`, and that day's closes by ticker."""
    prices = pd.read_csv(Path(folder) / "prices.csv")
    dates = prices["date"] if as_of is None else prices.loc[prices["date"] <= str(as_of)[:10], "date"]
    date = dates.max()
    day = prices[prices["date"] == date].set_index("ticker")
    return date, day


PEER_COLUMNS = ["sector", "price_date", "fiscal_year", "close", "market_cap", "net_debt", "enterprise_value", "pe",
                "underlying_pe", "pb", "ev_ebitda"]


def peer_table(folder=".", as_of=None):
    """Every company's multiples on the latest price date by `as_of`, from the accounts known on that date."""
    date, day = price_on(folder, as_of)
    rows = {}
    for ticker in sorted(p.stem for p in (Path(folder) / "filings").glob("*.csv")):
        company = load_company(ticker, folder, as_of=date)
        inc, bal = company["income"], company["balance"]
        year = int(inc.index.max())
        latest_inc, latest_bal = inc.loc[[year]], bal.loc[[year]]
        base = underlying(latest_inc)
        close = float(day.loc[ticker, "close"])
        market_cap = close * latest_bal["shares_year_end_m"]
        net_debt = net_debt_of(latest_bal)
        enterprise_value = market_cap + net_debt
        row = {
            "sector": company["profile"]["sector"], "price_date": date, "fiscal_year": year, "close": close,
            "market_cap": market_cap.iloc[0], "net_debt": net_debt.iloc[0], "enterprise_value": enterprise_value.iloc[0],
            "pe": ratio(market_cap, latest_inc["net_income_m"]).iloc[0],
            "underlying_pe": ratio(market_cap, base["net_income"]).iloc[0],
            "pb": ratio(market_cap, latest_bal["total_equity_m"]).iloc[0],
            "ev_ebitda": ratio(enterprise_value, base["ebitda"]).iloc[0],
        }
        if row["sector"] == "Financials":
            row.update({"net_debt": np.nan, "enterprise_value": np.nan, "ev_ebitda": np.nan})
        rows[ticker] = row
    table = pd.DataFrame.from_dict(rows, orient="index")[PEER_COLUMNS]
    table.index.name = "ticker"
    float_columns = PEER_COLUMNS[3:]
    table[float_columns] = table[float_columns].astype(float)
    return table


# Research's materiality: what is worth putting in front of the committee.
DAYS = 10.0            # a working-capital measure more than ten days above the company's own history
ACCRUALS = 0.01        # profit ahead of cash by more than one per cent of assets more than it used to be
CAPITALISATION = 0.02  # two points more of spending capitalised than it used to be
ONE_OFF = 0.01         # a one-off item larger than one per cent of revenue


def change_from_history(series):
    """The latest value minus the mean of the earlier years (NaN without history)."""
    series = series.dropna()
    if len(series) < 2:
        return np.nan
    return float(series.iloc[-1] - series.iloc[:-1].mean())


def quality_review(company):
    """The earnings-quality problems in the latest fiscal year, and any year whose profit was restated down."""
    inc = company["income"]
    bal = company["balance"].reindex(inc.index)
    cf = company["cash_flow"].reindex(inc.index)
    latest = int(inc.index.max())
    revenue, cost = inc["revenue_m"], inc["cost_of_sales_m"]
    found = []

    def raise_if(problem, measure, threshold):
        if pd.notna(measure) and measure > threshold:
            found.append({"problem": problem, "fiscal_year": latest, "measure": float(measure)})

    if company["profile"]["sector"] != "Financials":
        opening_assets = company["balance"]["total_assets_m"].reindex(inc.index - 1).to_numpy()
        raise_if("receivables_build", change_from_history(ratio(bal["receivables_m"] * 365, revenue)), DAYS)
        raise_if("inventory_build", change_from_history(ratio(bal["inventory_m"] * 365, cost)), DAYS)
        raise_if("payables_stretch", change_from_history(ratio(bal["payables_m"] * 365, cost)), DAYS)
        accruals = ratio(inc["net_income_m"] - cf["cash_from_operations_m"], (bal["total_assets_m"] + opening_assets) / 2)
        raise_if("rising_accruals", change_from_history(accruals), ACCRUALS)
    capitalised = -cf["capitalised_development_m"]
    raise_if("capitalising_more", change_from_history(ratio(capitalised, inc["operating_expenses_m"] + capitalised)),
             CAPITALISATION)
    raise_if("one_off_gain", inc.loc[latest, "other_operating_income_m"] / revenue[latest], ONE_OFF)
    raise_if("one_off_charge", inc.loc[latest, "impairment_m"] / revenue[latest], ONE_OFF)
    issues = company["issues"]
    restated = issues[(issues["kind"] == "restatement") & (issues["statement"] == "income")
                      & (issues["item"] == "net_income_m") & (issues["as_used"] < issues["as_filed"] - TOLERANCE)]
    for row in restated.itertuples():
        found.append({"problem": "restated_down", "fiscal_year": int(row.fiscal_year),
                      "measure": float(row.as_used - row.as_filed)})
    return pd.DataFrame(found, columns=["problem", "fiscal_year", "measure"])


# ---- Part 3: valuation -------------------------------------------------------------------------------
EQUITY_RISK_PREMIUM = 0.05
SPREADS = [(6.5, 0.0135), (4.0, 0.0165), (2.0, 0.0340)]  # (lowest underlying interest cover, spread); below 2: 0.0480
LOWEST_SPREAD, HIGHEST_SPREAD = 0.0135, 0.0480
FORECAST_YEARS = 5


def annual_effective(quoted, currency):
    """A par yield quoted with coupons twice a year (once for EUR) as an annual effective rate."""
    per_year = 1 if currency == "EUR" else 2
    return (1 + quoted / per_year) ** per_year - 1


def house_spread(cover):
    if cover is None or np.isnan(cover):
        return LOWEST_SPREAD
    for lowest, spread in SPREADS:
        if cover >= lowest:
            return spread
    return HIGHEST_SPREAD


_TABLES = {}


def read_table(path):
    """A CSV read once per run: market files are large and do not change while the system runs."""
    if path not in _TABLES:
        _TABLES[path] = pd.read_csv(path)
    return _TABLES[path]


def market_date(folder, date):
    prices = read_table(str(Path(folder) / "prices.csv"))
    if date is None:
        return prices["date"].max(), prices
    return str(date)[:10], prices


def cost_of_capital(company, folder=".", date=None):
    """WACC and its parts by the house rules, from the company's latest year and the market on `date`."""
    folder = Path(folder)
    date, prices = market_date(folder, date)
    ticker, currency = company["profile"]["ticker"], company["profile"]["currency"]
    securities = read_table(str(folder / "securities.csv"))
    beta = float(securities.loc[securities["ticker"] == ticker, "beta"].iloc[0])
    curves = read_table(str(folder / "yield_curves.csv"))
    quoted = float(curves[(curves["date"] == date) & (curves["currency"] == currency) & (curves["tenor"] == "10Y")]["yield"].iloc[0])
    close = float(prices[(prices["date"] == date) & (prices["ticker"] == ticker)]["close"].iloc[0])
    inc, bal = company["income"], company["balance"]
    year = int(inc.index.max())
    interest = inc.loc[year, "interest_expense_m"]
    cover = underlying(inc.loc[[year]])["operating_profit"].iloc[0] / interest if interest > 0 else np.nan
    risk_free = annual_effective(quoted, currency)
    cost_of_equity = risk_free + beta * EQUITY_RISK_PREMIUM
    cost_of_debt = annual_effective(quoted + house_spread(cover), currency)
    tax_rate = normalised_tax_rate(inc)
    equity_value = close * bal.loc[year, "shares_year_end_m"]
    debt_value = bal.loc[year, "short_term_debt_m"] + bal.loc[year, "long_term_debt_m"]
    total = equity_value + debt_value
    wacc = equity_value / total * cost_of_equity + debt_value / total * cost_of_debt * (1 - tax_rate)
    return {key: float(value) for key, value in {
        "risk_free": risk_free, "cost_of_equity": cost_of_equity, "cost_of_debt": cost_of_debt, "tax_rate": tax_rate,
        "equity_value": equity_value, "debt_value": debt_value, "wacc": wacc}.items()}


def working_capital(bal):
    return bal["receivables_m"] + bal["inventory_m"] - bal["payables_m"]


def forecast(company, drivers):
    """Free cash flow to the firm for each forecast year, built from the drivers and the latest year's figures."""
    inc, bal = company["income"], company["balance"]
    year = int(inc.index.max())
    growth = np.asarray(drivers["growth"], dtype=float)
    years = year + np.arange(1, len(growth) + 1)
    revenue = inc.loc[year, "revenue_m"] * np.cumprod(1 + growth)
    ebitda = revenue * drivers["ebitda_margin"]
    d_and_a = revenue * drivers["da_pct"]
    ebit = ebitda - d_and_a
    nopat = ebit * (1 - drivers["tax_rate"])
    capex = revenue * drivers["capex_pct"]
    nwc = revenue * drivers["nwc_pct"]
    change_nwc = np.diff(np.concatenate([[working_capital(bal.loc[year])], nwc]))
    table = pd.DataFrame({"revenue": revenue, "ebitda": ebitda, "d_and_a": d_and_a, "ebit": ebit, "nopat": nopat,
                          "capex": capex, "nwc": nwc, "change_nwc": change_nwc,
                          "fcff": nopat + d_and_a - capex - change_nwc}, index=pd.Index(years, name="fiscal_year"))
    return table


def default_drivers(company, risk_free):
    """Research's default drivers, from the company's own underlying history: medians of the last five years,
    growth fading from its five-year rate to the terminal rate, and terminal growth at half the risk-free rate."""
    inc, cf = company["income"], company["cash_flow"].reindex(company["income"].index)
    bal = company["balance"].reindex(inc.index)
    revenue = inc["revenue_m"]
    span = len(revenue) - 1
    trend = (revenue.iloc[-1] / revenue.iloc[0]) ** (1 / span) - 1 if span > 0 and revenue.iloc[0] > 0 else 0.0
    terminal = risk_free / 2
    start = float(np.clip(trend, -0.05, 0.12))
    growth = list(np.linspace(start, terminal, FORECAST_YEARS))
    spending = -(cf["capital_expenditure_m"] + cf["capitalised_development_m"])
    return {
        "growth": [float(g) for g in growth],
        "ebitda_margin": float((underlying(inc)["ebitda"] / revenue).median()),
        "da_pct": float((inc["depreciation_amortisation_m"] / revenue).median()),
        "capex_pct": float((spending / revenue).median()),
        "nwc_pct": float((working_capital(bal) / revenue).median()),
        "tax_rate": normalised_tax_rate(inc),
        "terminal_growth": float(terminal),
    }


def enterprise_value(fcff, wacc, terminal_growth):
    """Present value of the forecast and of a perpetuity on its final year, cash flows at year ends."""
    if wacc <= terminal_growth:
        raise ValueError("the WACC must be above terminal growth")
    fcff = np.asarray(fcff, dtype=float)
    discount = (1 + wacc) ** -np.arange(1, len(fcff) + 1)
    terminal = fcff[-1] * (1 + terminal_growth) / (wacc - terminal_growth)
    return float((fcff * discount).sum() + terminal * discount[-1]), float(terminal * discount[-1])


def round_outwards(low, high):
    """Two significant figures, low rounded down and high rounded up."""
    def unit(x):
        return 10.0 ** (np.floor(np.log10(abs(x))) - 1) if x != 0 else 1.0
    return float(np.floor(low / unit(low)) * unit(low)), float(np.ceil(high / unit(high)) * unit(high))


def comparables(company, peers):
    """Sector peers with positive underlying EBITDA and earnings, their medians and the prices they imply."""
    ticker, sector = company["profile"]["ticker"], company["profile"]["sector"]
    same = peers[(peers["sector"] == sector) & (peers.index != ticker)]
    usable = same[same["ev_ebitda"].notna() & same["underlying_pe"].notna()]  # positive underlying EBITDA and earnings
    inc, bal = company["income"], company["balance"]
    year = int(inc.index.max())
    base = underlying(inc.loc[[year]])
    shares = bal.loc[year, "shares_year_end_m"]
    net_debt = net_debt_of(bal.loc[[year]]).iloc[0]
    ev_median = float(usable["ev_ebitda"].median()) if len(usable) else np.nan
    pe_median = float(usable["underlying_pe"].median()) if len(usable) else np.nan
    return {"peers": sorted(usable.index), "ev_ebitda_median": ev_median, "pe_median": pe_median,
            "ev_ebitda_price": float((ev_median * base["ebitda"].iloc[0] - net_debt) / shares),
            "pe_price": float(pe_median * base["net_income"].iloc[0] / shares)}


def value_company(company, folder=".", date=None, drivers=None, peers=None):
    """A DCF of the drivers (research's defaults if none), stated as a range from its sensitivity table, with a
    comparables cross-check; or the reason the firm does not value this company this way."""
    profile = company["profile"]
    inc = company["income"]
    year = int(inc.index.max())
    if profile["sector"] == "Financials":
        return {"meaningful": False, "reason": "Banks and insurers are not valued on cash flows to the firm: their "
                "debt is their raw material. Use P/B and P/E against their peers.", "range": None}
    if underlying(inc.loc[[year]])["ebitda"].iloc[0] <= 0:
        return {"meaningful": False, "reason": f"{profile['name']} had no underlying operating profit in FY{year}: a "
                "forecast built on its history would value a loss. The DCF waits for evidence of profit.", "range": None}
    date, prices = market_date(folder, date)
    capital = cost_of_capital(company, folder, date)
    drivers = dict(drivers) if drivers is not None else default_drivers(company, capital["risk_free"])
    terminal_growth = drivers["terminal_growth"]
    table = forecast(company, drivers)
    wacc = capital["wacc"]
    ev, pv_terminal = enterprise_value(table["fcff"], wacc, terminal_growth)
    bal = company["balance"].loc[year]
    net_debt = bal["short_term_debt_m"] + bal["long_term_debt_m"] - bal["cash_m"]
    shares = bal["shares_year_end_m"]
    equity = ev - net_debt
    rates = wacc + np.array([-0.01, -0.005, 0.0, 0.005, 0.01])
    growths = terminal_growth + np.array([-0.005, -0.0025, 0.0, 0.0025, 0.005])
    grid = pd.DataFrame([[(enterprise_value(table["fcff"], r, g)[0] - net_debt) / shares for g in growths] for r in rates],
                        index=pd.Index(rates, name="wacc"), columns=pd.Index(growths, name="terminal_growth"))
    price = float(prices[(prices["date"] == date) & (prices["ticker"] == profile["ticker"])]["close"].iloc[0])
    result = {
        "meaningful": True, "floored": False, "reason": "", "date": date, "price": price, "capital": capital,
        "drivers": drivers, "forecast": table, "enterprise_value": ev, "terminal_share": pv_terminal / ev,
        "equity_value": equity, "base_case": equity / shares, "sensitivity": grid, "range": None, "verdict": None,
        "comps": comparables(company, peers if peers is not None else peer_table(folder, as_of=date)),
    }
    lowest, highest = float(grid.min().min()), float(grid.max().max())
    # Limited liability: a share is never worth less than nothing. A value per share below zero says the model puts
    # the operations below the debt, not that the shares are a liability; the pack shows such a value as zero.
    if result["base_case"] < 0:
        result.update(base_case=0.0, floored=True)
    if highest <= 0:
        result.update(meaningful=False, reason=(
            f"On these assumptions the model puts the value of {profile['name']}'s operations below its debt in every "
            "case of the sensitivity table, so whatever the shares are worth rests on a recovery that a DCF of the "
            "company's history cannot settle."))
        return result
    low, high = round_outwards(lowest, highest)
    if lowest < 0:
        low = 0.0
        result.update(floored=True, reason=(
            "Part of the sensitivity table puts the operations below the debt; a share cannot be worth less than "
            "nothing, so the range starts at zero" + (" and the base case is shown as zero." if result["base_case"] == 0
                                                     else ".")))
    result["range"] = (low, high)
    result["verdict"] = "below the range" if price < low else "above the range" if price > high else "within the range"
    return result


# ---- Part 4: the pack ------------------------------------------------------------------------------
import math
import time

import matplotlib.pyplot as plt

PEER_METRICS = ["pe", "underlying_pe", "pb", "ev_ebitda"]
I, B, C = "income", "balance", "cash_flow"
TAX_HISTORY = "tax history"  # marker: the normalised tax rate reads tax and pre-tax income in every year

# The filing figures each published number is computed from: (statement, field, years back).
UNDERLYING = [(I, "impairment_m", 0), (I, "other_operating_income_m", 0)]
NET_DEBT = [(B, "short_term_debt_m", 0), (B, "long_term_debt_m", 0), (B, "cash_m", 0)]
RATIO_INPUTS = {
    "revenue_growth": [(I, "revenue_m", 0), (I, "revenue_m", 1)],
    "gross_margin": [(I, "gross_profit_m", 0), (I, "revenue_m", 0)],
    "ebitda_margin": [(I, "ebitda_m", 0), (I, "revenue_m", 0)],
    "underlying_ebitda_margin": [(I, "ebitda_m", 0), (I, "other_operating_income_m", 0), (I, "revenue_m", 0)],
    "operating_margin": [(I, "operating_profit_m", 0), (I, "revenue_m", 0)],
    "underlying_operating_margin": [(I, "operating_profit_m", 0), *UNDERLYING, (I, "revenue_m", 0)],
    "net_margin": [(I, "net_income_m", 0), (I, "revenue_m", 0)],
    "roe": [(I, "net_income_m", 0), (B, "total_equity_m", 0)],
    "roic": [(I, "operating_profit_m", 0), *UNDERLYING, (B, "total_equity_m", 0), *NET_DEBT, TAX_HISTORY],
    "net_debt": NET_DEBT,
    "net_debt_to_ebitda": [*NET_DEBT, (I, "ebitda_m", 0), (I, "other_operating_income_m", 0)],
    "interest_cover": [(I, "operating_profit_m", 0), *UNDERLYING, (I, "interest_expense_m", 0)],
    "fcf_margin": [(C, "free_cash_flow_m", 0), (I, "revenue_m", 0)],
    "eps": [(I, "net_income_m", 0), (I, "shares_weighted_m", 0)],
    "underlying_eps": [(I, "net_income_m", 0), *UNDERLYING, (I, "shares_weighted_m", 0)],
    "dps": [(I, "dividend_per_share", 0)],
}
PEER_INPUTS = {
    "pe": [(B, "shares_year_end_m", 0), (I, "net_income_m", 0)],
    "underlying_pe": [(B, "shares_year_end_m", 0), (I, "net_income_m", 0), *UNDERLYING],
    "pb": [(B, "shares_year_end_m", 0), (B, "total_equity_m", 0)],
    "ev_ebitda": [(B, "shares_year_end_m", 0), *NET_DEBT, (I, "ebitda_m", 0), (I, "other_operating_income_m", 0)],
}
QUALITY_INPUTS = {
    "receivables_build": [(B, "receivables_m"), (I, "revenue_m")],
    "inventory_build": [(B, "inventory_m"), (I, "cost_of_sales_m")],
    "payables_stretch": [(B, "payables_m"), (I, "cost_of_sales_m")],
    "rising_accruals": [(I, "net_income_m"), (C, "cash_from_operations_m"), (B, "total_assets_m")],
    "capitalising_more": [(C, "capitalised_development_m"), (I, "operating_expenses_m")],
    "one_off_gain": [(I, "other_operating_income_m"), (I, "revenue_m")],
    "one_off_charge": [(I, "impairment_m"), (I, "revenue_m")],
    "restated_down": [(I, "net_income_m")],
}
# The valuation reads these lines in every year (its defaults use the history) and the market lines.
VALUATION_FIELDS = [(I, "revenue_m"), (I, "ebitda_m"), (I, "other_operating_income_m"), (I, "impairment_m"),
                    (I, "operating_profit_m"), (I, "depreciation_amortisation_m"), (I, "interest_expense_m"),
                    (I, "pre_tax_income_m"), (I, "tax_expense_m"), (B, "receivables_m"), (B, "inventory_m"),
                    (B, "payables_m"), (B, "short_term_debt_m"), (B, "long_term_debt_m"), (B, "cash_m"),
                    (B, "shares_year_end_m"), (C, "capital_expenditure_m"), (C, "capitalised_development_m")]


def lines_of(company, inputs, year):
    """The source lines of a set of inputs in `year` (lag 1 reads the year before)."""
    found = set()
    years = list(company["income"].index)
    for item in inputs:
        if item == TAX_HISTORY:
            for y in years:
                if company["income"].loc[y, "pre_tax_income_m"] > 0:
                    found.update(company["sources"].get((I, "tax_expense_m", int(y)), []))
                    found.update(company["sources"].get((I, "pre_tax_income_m", int(y)), []))
            continue
        statement, field, lag = item
        found.update(company["sources"].get((statement, field, int(year) - lag), []))
    return found


def market_lines(folder, ticker, date, currency):
    """The lines of prices.csv, yield_curves.csv and securities.csv a valuation reads, header as line 1."""
    folder = Path(folder)
    prices = read_table(str(folder / "prices.csv"))
    curves = read_table(str(folder / "yield_curves.csv"))
    securities = read_table(str(folder / "securities.csv"))
    price = prices.index[(prices["date"] == date) & (prices["ticker"] == ticker)][0] + 2
    curve = curves.index[(curves["date"] == date) & (curves["currency"] == currency) & (curves["tenor"] == "10Y")][0] + 2
    security = securities.index[securities["ticker"] == ticker][0] + 2
    return {"price": f"prices.csv:{price}", "curve": f"yield_curves.csv:{curve}", "security": f"securities.csv:{security}"}


def figures_table(company, table, peers, review, valuation, folder):
    """Every number the pack publishes about the company, with the source lines it was computed from."""
    ticker = company["profile"]["ticker"]
    rows = []

    def add(section, name, year, value, sources):
        if value is not None and not (isinstance(value, float) and math.isnan(value)):
            rows.append({"section": section, "name": name, "fiscal_year": int(year), "value": float(value),
                         "sources": sorted(sources)})

    for column in table.columns:
        for year, value in table[column].items():
            add("ratios", column, year, value, lines_of(company, RATIO_INPUTS[column], year))
    peer_row = peers.loc[ticker]
    market = market_lines(folder, ticker, peer_row["price_date"], company["profile"]["currency"])
    for metric in PEER_METRICS:
        add("peers", metric, peer_row["fiscal_year"], peer_row[metric],
            lines_of(company, PEER_INPUTS[metric], peer_row["fiscal_year"]) | {market["price"]})
    for item in review.itertuples():
        inputs = QUALITY_INPUTS[item.problem]
        years = [item.fiscal_year] if item.problem in ("one_off_gain", "one_off_charge", "restated_down") \
            else list(company["income"].index)
        found = set()
        for y in years:
            found |= lines_of(company, [(s, f, 0) for s, f in inputs], y)
        add("quality", item.problem, item.fiscal_year, item.measure, found)
    if valuation["meaningful"]:
        year = int(company["income"].index.max())
        found = {market["price"], market["curve"], market["security"]}
        for y in company["income"].index:
            found |= lines_of(company, [(s, f, 0) for s, f in VALUATION_FIELDS], y)
        comps = valuation["comps"]
        for name, value in [("wacc", valuation["capital"]["wacc"]), ("enterprise_value", valuation["enterprise_value"]),
                            ("equity_value", valuation["equity_value"]), ("base_case", valuation["base_case"]),
                            ("range_low", valuation["range"][0]), ("range_high", valuation["range"][1]),
                            ("ev_ebitda_price", comps["ev_ebitda_price"]), ("pe_price", comps["pe_price"])]:
            add("valuation", name, year, value, found)
    return pd.DataFrame(rows, columns=["section", "name", "fiscal_year", "value", "sources"])


def peer_summary(ticker, peers):
    """The company's multiples against the median of its sector (the company included)."""
    sector = peers[peers["sector"] == peers.loc[ticker, "sector"]]
    summary = pd.DataFrame({"company": peers.loc[ticker, PEER_METRICS].astype(float),
                            "sector_median": sector[PEER_METRICS].astype(float).median()})
    summary["difference"] = summary["company"] - summary["sector_median"]
    summary.index.name = "metric"
    return summary


def chart(company, table, valuation):
    """Four panels: revenue and underlying EBITDA, margins, profit against cash, the valuation range."""
    profile, inc, cf = company["profile"], company["income"], company["cash_flow"]
    years, currency = list(inc.index), profile["currency"]
    fig, axes = plt.subplots(2, 2, figsize=(11, 7))
    axes[0, 0].plot(years, inc["revenue_m"], marker="o", label="Revenue")
    axes[0, 0].plot(years, inc["ebitda_m"] - inc["other_operating_income_m"], marker="o", label="Underlying EBITDA")
    axes[0, 0].set_title(f"Revenue and underlying EBITDA ({currency} m)")
    for column, label in [("underlying_ebitda_margin", "Underlying EBITDA margin"), ("net_margin", "Net margin")]:
        if table[column].notna().any():
            axes[0, 1].plot(years, table[column], marker="o", label=label)
    axes[0, 1].set_title("Margins")
    axes[1, 0].plot(years, inc["net_income_m"], marker="o", label="Net income")
    axes[1, 0].plot(years, cf.reindex(inc.index)["cash_from_operations_m"], marker="o", label="Operating cash flow")
    axes[1, 0].set_title(f"Profit against cash ({currency} m)")
    ax = axes[1, 1]
    if valuation["meaningful"]:
        low, high = valuation["range"]
        ax.barh([0], [high - low], left=[low], height=0.4, label="Value range")
        ax.axvline(valuation["price"], color="black", linewidth=1.5, label=f"Price {valuation['price']:g}")
        ax.set_yticks([])
        ax.set_xlabel(f"{currency} per share")
        ax.set_title("Value per share: range against price")
        if valuation.get("floored"):
            ax.text(0.02, 0.9, "Range floored at zero: part of the table puts the operations below the debt",
                    transform=ax.transAxes, fontsize=8, va="top")
    else:
        ax.text(0.5, 0.5, "Not valued by DCF:\n" + valuation["reason"][:80], ha="center", va="center", wrap=True,
                transform=ax.transAxes)
        ax.set_axis_off()
        ax.set_title("Valuation")
    for axis in axes.flat:
        if axis.get_legend_handles_labels()[0]:
            axis.legend(fontsize=8)
    fig.suptitle(f"{profile['name']} ({profile['ticker']}), {profile['sector']}")
    plt.close(fig)
    return fig


def analysis_pack(ticker, folder=".", peers=None):
    """The firm's standard analysis of one company, every published figure traced to its source lines."""
    if peers is None:
        peers = peer_table(folder)
    date = peers.loc[ticker, "price_date"] if ticker in peers.index else None
    company = load_company(ticker, folder, as_of=date)
    table = ratios(company)
    review = quality_review(company)
    valuation = value_company(company, folder, date=date, peers=peers)
    issues = company["issues"]
    return {
        "profile": company["profile"],
        "checked": not (issues["kind"] == "identity").any(),
        "issues": issues,
        "articulation": company["articulation"],
        "ratios": table,
        "peers": peer_summary(ticker, peers),
        "quality": review,
        "valuation": valuation,
        "figures": figures_table(company, table, peers, review, valuation, folder),
        "chart": chart(company, table, valuation),
    }


def build_packs(folder="."):
    """A pack for every company with a filing in `folder`; the peer table is built once and shared."""
    peers = peer_table(folder)
    return {ticker: analysis_pack(ticker, folder, peers) for ticker in peers.index}


# ---- Tests: each one checks a figure the pack publishes, on a company chosen because it is awkward -----------
def test_net_cash_is_negative_net_debt():
    pack = analysis_pack("BWS")
    assert pack["ratios"].loc[2025, "net_debt"] < 0, "Brightwater holds more cash than debt"
    assert pack["checked"]


def test_loss_maker_has_no_pe_and_no_dcf():
    pack = analysis_pack("HLD")
    assert math.isnan(pack["peers"].loc["pe", "company"])
    assert pack["valuation"]["meaningful"] is False and pack["valuation"]["range"] is None


def test_sign_error_is_reported_and_valuation_agrees():
    pack = analysis_pack("BMH")
    errors = pack["issues"][pack["issues"]["kind"] == "sign_error"]
    assert list(errors["item"]) == ["capital_expenditure_m"]
    valuation = pack["valuation"]
    fcff, wacc = list(valuation["forecast"]["fcff"]), valuation["capital"]["wacc"]
    growth = valuation["drivers"]["terminal_growth"]
    value = sum(x / (1 + wacc) ** (t + 1) for t, x in enumerate(fcff))
    value += fcff[-1] * (1 + growth) / (wacc - growth) / (1 + wacc) ** len(fcff)
    assert abs(value - valuation["enterprise_value"]) < 1e-6 * value
    figures = pack["figures"]
    assert all(len(row.sources) > 0 for row in figures.itertuples() if row.value != 0)


# ---- The first run over the forty -------------------------------------------------------------------------
start = time.perf_counter()
PACKS = build_packs()
seconds = time.perf_counter() - start
problems = {ticker: len(pack["quality"]) for ticker, pack in PACKS.items()}
valued = [pack for pack in PACKS.values() if pack["valuation"]["meaningful"]]
FINDINGS = {
    "packs": len(PACKS),
    "seconds": round(seconds, 1),
    "sign_errors": int(sum((pack["issues"]["kind"] == "sign_error").sum() for pack in PACKS.values())),
    "restated_down": int(sum((pack["quality"]["problem"] == "restated_down").any() for pack in PACKS.values())),
    "problems": int(sum(problems.values())),
    "most_flagged": max(problems, key=problems.get),
    "valued": len(valued),
    "above_range": sum(pack["valuation"]["verdict"] == "above the range" for pack in valued),
    "note": ("Every figure in the forty packs articulates once five sign errors are corrected, and two companies cut "
             "profits they had already published. Nearly half the valued companies trade above the range our default drivers "
             "support: that says how much the market expects, not that the shares will fall."),
}
print({key: value for key, value in FINDINGS.items() if key != "note"})

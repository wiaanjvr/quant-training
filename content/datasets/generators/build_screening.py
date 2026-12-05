"""Build the v1 screening dataset: about 2,000 companies with quarterly filings, for capstone CAP01.

    backend/sandbox/.venv/bin/python content/datasets/generators/build_screening.py

This generator never changes a byte of any other dataset. It reads ``v1/market/fx_rates.csv`` (whose
rates it reproduces exactly on every date that file covers) and the names in ``v1/universe.csv``,
``v1/market/clients.csv`` and ``v1/finance/funds.csv`` (so that no name or ticker clashes), and writes
a new folder, ``v1/screening/``:

    screening.db     the research database's raw layer, as Data Engineering loads it:
                       companies   2,000 companies, listed and delisted, with their listing dates
                       filings     every quarterly filing and every restatement, with its publication date
                       prices      month-end closes, plus the close on each listing day and last trading day
                       fx_rates    US dollars per unit of EUR, GBP and ZAR on every business day
    manifest.json    tables, columns, units, conventions, every planted defect with its location, hashes

How the numbers are made:

* Companies. Ten sectors, four listing currencies. A few (mostly miners and energy companies listed
  in London, Johannesburg or Frankfurt) report in US dollars while their shares trade in another
  currency. About 140 companies are delisted during the period (taken over, failed, or withdrawn) and
  about 120 list during it; the rest are listed throughout.
* Filings. Each company's quarters are simulated from 2021 Q1 to 2026 Q3: revenue with sector growth
  and seasonality, an EBITDA margin, depreciation, interest, tax, occasional impairments, capital
  expenditure, working capital, dividends, an equity account, debt, cash and a share count. Figures
  are flows for the quarter (revenue, EBITDA, net income, free cash flow, dividends paid) or balances
  at the quarter end (equity, debt, cash, shares), in millions of the reporting currency.
* Publication. Each filing is published some weeks after its quarter ends (longer for the fourth
  quarter, which carries the annual accounts). Some are late, a few arrive after the following
  quarter, a few quarters are never filed, and a company that lists publishes its recent history on
  its listing day. Only filings published on or before 2026-10-30 are in the database.
* Restatements. About 3% of filings are later corrected by a new filing for the same quarter with a
  later publication date; a few are corrected twice. The original row is never changed.
* Defects. Missing figures (NULL), losses, negative EBITDA, negative free cash flow, negative equity
  and zero revenue all occur; the manifest lists where.
* Prices. Market value follows the fundamentals (a sector multiple of revenue adjusted for margin, or
  of book value for Financials) with persistent market, sector and company-specific deviations.
* Exchange rates. Identical to ``v1/market/fx_rates.csv`` from 2023-11-01 to 2026-10-30. Before that,
  a seeded path in log space that runs into the first rate of that file.

The generator is seeded and deterministic: the same seed gives byte-identical files.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import sqlite3
from datetime import date, timedelta
from pathlib import Path

import numpy as np

SEED = 20261201
VERSION = "v1"
V1_DIR = Path(__file__).resolve().parent.parent / VERSION
OUT_DIR = V1_DIR / "screening"
DB_PATH = OUT_DIR / "screening.db"

FIRST_DAY = date(2021, 1, 1)
LAST_DAY = date(2026, 10, 30)  # the delivery: nothing published after this day is in the database
MARKET_FX_START = date(2023, 11, 1)
QUARTERS = [(year, q) for year in range(2021, 2027) for q in range(1, 5)][:23]  # 2021 Q1 .. 2026 Q3
CURRENCIES = ["USD", "GBP", "EUR", "ZAR"]

STREAMS = {"names": 1, "companies": 2, "fx": 3, "fundamentals": 4, "filing": 5, "restate": 6, "missing": 7, "prices": 8, "market": 9}


def stream(name: str, *extra: int) -> np.random.Generator:
    return np.random.default_rng([SEED, STREAMS[name], *extra])


# --------------------------------------------------------------------------------------
# Calendar
# --------------------------------------------------------------------------------------


def business_days(start: date, end: date) -> list[date]:
    days, day = [], start
    while day <= end:
        if day.weekday() < 5:
            days.append(day)
        day += timedelta(days=1)
    return days


def next_business_day(day: date) -> date:
    while day.weekday() >= 5:
        day += timedelta(days=1)
    return day


def previous_business_day(day: date) -> date:
    day -= timedelta(days=1)
    while day.weekday() >= 5:
        day -= timedelta(days=1)
    return day


def quarter_end(year: int, quarter: int) -> date:
    return {1: date(year, 3, 31), 2: date(year, 6, 30), 3: date(year, 9, 30), 4: date(year, 12, 31)}[quarter]


def month_ends(start: date, end: date) -> list[date]:
    out = []
    year, month = start.year, start.month
    while True:
        first_next = date(year + (month == 12), month % 12 + 1, 1)
        last = first_next - timedelta(days=1)
        while last.weekday() >= 5:
            last -= timedelta(days=1)
        if last > end:
            break
        if last >= start:
            out.append(last)
        year, month = first_next.year, first_next.month
    return out


BUSINESS_DAYS = business_days(FIRST_DAY, LAST_DAY)
MONTH_ENDS = month_ends(FIRST_DAY, LAST_DAY)


def r2(value: float) -> float:
    out = round(float(value) + 0.0, 2)
    return 0.0 if out == 0 else out


# --------------------------------------------------------------------------------------
# Exchange rates
# --------------------------------------------------------------------------------------

FX_START = {"EUR": 1.2216, "GBP": 1.3672, "ZAR": 0.06812}  # 2021-01-01
FX_DAILY_VOL = {"EUR": 0.0042, "GBP": 0.0049, "ZAR": 0.0092}


def build_fx() -> tuple[dict[tuple[date, str], float], list[tuple[str, str, float]]]:
    """US dollars per unit on every business day; v1/market values verbatim from 2023-11-01."""
    market: dict[tuple[str, str], str] = {}
    with open(V1_DIR / "market" / "fx_rates.csv", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            market[(row["date"], row["currency"])] = row["usd_per_unit"]
    early = [d for d in BUSINESS_DAYS if d < MARKET_FX_START]
    rates: dict[tuple[date, str], float] = {}
    rows: list[tuple[str, str, float]] = []
    for index, currency in enumerate(["EUR", "GBP", "ZAR"]):
        rng = stream("fx", index)
        target = float(market[(MARKET_FX_START.isoformat(), currency)])
        n = len(early)  # steps from FX_START to the market file's first day
        shocks = rng.standard_t(5, n) * FX_DAILY_VOL[currency] / math.sqrt(5 / 3)
        walk = np.concatenate([[0.0], np.cumsum(shocks)])  # n + 1 points, the last is the market's first day
        start, end = math.log(FX_START[currency]), math.log(target)
        bridge = walk - np.linspace(0.0, 1.0, n + 1) * walk[-1]  # a bridge: zero at both ends
        path = start + (end - start) * np.linspace(0.0, 1.0, n + 1) + bridge
        for day, value in zip(early, path[:-1]):
            rate = round(math.exp(value), 6)
            rates[(day, currency)] = rate
    for day in BUSINESS_DAYS:
        for currency in ["EUR", "GBP", "ZAR"]:
            if day >= MARKET_FX_START:
                rates[(day, currency)] = float(market[(day.isoformat(), currency)])
            rows.append((day.isoformat(), currency, rates[(day, currency)]))
    return rates, rows


def usd_per(rates: dict, day: date, currency: str) -> float:
    if currency == "USD":
        return 1.0
    while (day, currency) not in rates:
        day -= timedelta(days=1)
    return rates[(day, currency)]


# --------------------------------------------------------------------------------------
# Companies
# --------------------------------------------------------------------------------------

SECTORS = {
    # count, revenue growth (annual), EBITDA margin and its spread across companies, D&A and capex as
    # shares of revenue, net debt in years of EBITDA, cash as a share of annual revenue, share of
    # dividend payers and their payout, EV/sales at the sector margin, seasonality of revenue by quarter
    "Technology": dict(n=240, growth=0.10, margin=0.24, spread=0.10, da=0.05, capex=0.05, lev=0.6, cash=0.30, payers=0.35, payout=0.25, mult=4.2, season=(0.24, 0.25, 0.25, 0.26)),
    "Healthcare": dict(n=220, growth=0.07, margin=0.22, spread=0.09, da=0.05, capex=0.05, lev=1.2, cash=0.25, payers=0.55, payout=0.40, mult=3.2, season=(0.25, 0.25, 0.24, 0.26)),
    "Industrials": dict(n=260, growth=0.05, margin=0.15, spread=0.05, da=0.04, capex=0.045, lev=1.6, cash=0.10, payers=0.80, payout=0.40, mult=1.6, season=(0.23, 0.25, 0.25, 0.27)),
    "Consumer Discretionary": dict(n=220, growth=0.05, margin=0.13, spread=0.05, da=0.04, capex=0.04, lev=1.6, cash=0.10, payers=0.70, payout=0.35, mult=1.3, season=(0.22, 0.23, 0.24, 0.31)),
    "Consumer Staples": dict(n=160, growth=0.035, margin=0.16, spread=0.04, da=0.03, capex=0.03, lev=2.2, cash=0.07, payers=0.90, payout=0.60, mult=1.9, season=(0.24, 0.25, 0.25, 0.26)),
    "Energy": dict(n=150, growth=0.03, margin=0.26, spread=0.08, da=0.08, capex=0.10, lev=1.2, cash=0.08, payers=0.75, payout=0.45, mult=1.5, season=(0.26, 0.24, 0.24, 0.26)),
    "Materials": dict(n=170, growth=0.03, margin=0.21, spread=0.07, da=0.07, capex=0.08, lev=1.4, cash=0.08, payers=0.75, payout=0.45, mult=1.4, season=(0.25, 0.25, 0.25, 0.25)),
    "Utilities": dict(n=170, growth=0.03, margin=0.36, spread=0.06, da=0.10, capex=0.13, lev=4.2, cash=0.05, payers=0.95, payout=0.75, mult=3.1, season=(0.28, 0.22, 0.22, 0.28)),
    "Real Estate": dict(n=180, growth=0.03, margin=0.62, spread=0.08, da=0.02, capex=0.02, lev=7.0, cash=0.06, payers=0.90, payout=0.85, mult=13.0, season=(0.25, 0.25, 0.25, 0.25)),
    "Financials": dict(n=230, growth=0.04, margin=0.24, spread=0.06, da=0.01, capex=0.01, lev=0.0, cash=0.60, payers=0.85, payout=0.45, mult=1.1, season=(0.25, 0.25, 0.25, 0.25)),
}
LISTING_WEIGHTS = {"USD": 0.42, "GBP": 0.22, "EUR": 0.24, "ZAR": 0.12}
TYPICAL_PRICE = {"USD": 45.0, "GBP": 9.0, "EUR": 35.0, "ZAR": 160.0}
NOMINAL_USD = {"USD": 1.0, "GBP": 1.37, "EUR": 1.22, "ZAR": 0.068}  # early-2021 levels, for sizing only

STEMS = """
Abbotsley Acklam Aldbury Allerdale Alnwick Amblecote Ampleforth Appleby Arkholme Arncliffe Ashby Askern
Aylsham Bainbridge Bamburgh Bardsey Barrowden Baslow Bawtry Beckford Belford Benholm Bewcastle Bickleigh
Bilsdale Birchley Bishopton Blakeney Blandford Bletchley Bolsover Borrowdale Bosworth Bradwell Bramhope
Brancepeth Brantwood Bredon Brightling Broadway Brockhurst Bromyard Broughton Buckden Burford Burnsall
Buxted Caistor Camberley Carlton Castleton Cawood Chalfont Charnwood Chedworth Chillingham Clapham Clevedon
Clifford Coldstream Colmore Corbridge Cotehele Coverdale Cranbrook Crayke Cromarty Culworth Dalston Darley
Deddington Denholme Ditchling Dorrington Downham Drayton Dunstan Easby Edale Egremont Ellerby Elsworth
Embleton Eskdale Etal Evenley Ewelme Exton Falstone Faringdon Felbridge Finchale Flamborough Fordham
Foxton Frampton Fulbeck Gainford Garsdale Gisburn Glanford Glenridding Goathland Grantley Grasmere
Grinton Hadleigh Halsall Hambleton Harewood Hartington Hatherop Hawkshead Haydon Helmsley Henley Hexham
Hinton Holbeck Holme Hornby Hovingham Hutton Ilkley Ingleby Inverary Islip Kelmscott Kentmere Keswick
Kilburn Kingsdon Kirkby Knaresby Lambourn Langdale Lavenham Ledbury Leyburn Linton Litton Lockton Longridge
Lowick Ludlow Lydford Malham Malmsey Marston Masham Medbourne Melbury Middleham Milbourne Mortlake Muker
Nantwich Naseby Netherby Newbold Norbury Nunnington Oakley Ockham Orford Otterburn Oundle Painswick
Pateley Penrith Pickering Pinchbeck Polperro Prestbury Radstock Rainow Redmire Ribston Ripley Rothbury
Rufford Rydal Saltaire Sandby Saxton Sedbergh Selside Shapwick Sherburn Shipton Skelton Slaidburn
Snainton Southwold Staithes Stamford Stokesley Sudbury Sutton Swaledale Tadcaster Tarvin Thirsk Thornton
Tickhill Tisbury Torbay Trentham Tunstall Ulverston Upton Wakeford Walcott Wansford Warkworth Wedmore
Welbeck Wensley Westbury Whalley Whitby Wickham Wigton Winster Witton Woolley Wycombe Yealand
""".split()
SUFFIXES = {
    "Technology": ["Software", "Systems", "Digital", "Networks", "Analytics", "Semiconductors", "Data"],
    "Healthcare": ["Pharma", "Therapeutics", "Medical", "Diagnostics", "Biosciences", "Healthcare", "Labs"],
    "Industrials": ["Engineering", "Industries", "Logistics", "Machinery", "Aerospace", "Rail", "Building"],
    "Consumer Discretionary": ["Motors", "Leisure", "Retail", "Hotels", "Apparel", "Homeware", "Travel"],
    "Consumer Staples": ["Foods", "Dairy", "Brewing", "Grocers", "Provisions", "Household", "Bakeries"],
    "Energy": ["Petroleum", "Energy", "Oil", "Gas", "Drilling", "Offshore", "Fuels"],
    "Materials": ["Mining", "Metals", "Chemicals", "Paper", "Steel", "Minerals", "Cement"],
    "Utilities": ["Water", "Power", "Electric", "Grid", "Gas Networks", "Utilities", "Renewables"],
    "Real Estate": ["Estates", "Property", "Land", "Residential", "Offices", "REIT", "Developments"],
    "Financials": ["Bank", "Assurance", "Capital", "Mutual", "Financial", "Insurance", "Building Society"],
}


def forbidden_names() -> tuple[set[str], set[str]]:
    """Words and tickers already used by the v1 universe, funds and clients."""
    words, tickers = {"Vale", "Harrow"}, set()
    with open(V1_DIR / "universe.csv", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            tickers.add(row["ticker"])
            words.add(row["name"].split()[0])
    with open(V1_DIR / "finance" / "funds.csv", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            tickers.add(row["fund_id"])
            words.update(row["name"].split()[:1])
    with open(V1_DIR / "market" / "clients.csv", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            words.update(part for part in row["name"].replace("-", " ").split() if part[:1].isupper())
    return words, tickers


def make_ticker(name: str, taken: set[str], rng: np.random.Generator) -> str:
    stem, suffix = name.split()[0].upper(), name.split()[-1].upper()
    consonants = [c for c in stem[1:] if c not in "AEIOU"]
    candidates = [
        stem[0] + "".join(consonants[:2]) + suffix[0],
        stem[:3] + suffix[0],
        stem[:2] + suffix[:2],
        stem[0] + "".join(consonants[1:3]) + suffix[0],
        stem[0] + "".join(consonants[:3]),
    ]
    for candidate in candidates:
        if len(candidate) == 4 and candidate not in taken:  # four letters, unlike the v1 universe's three
            return candidate
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    while True:
        candidate = stem[0] + "".join(letters[i] for i in rng.integers(0, 26, 3))
        if candidate not in taken:
            return candidate


def build_companies(forbidden_words: set[str], forbidden_tickers: set[str]) -> list[dict]:
    clash = sorted(set(STEMS) & forbidden_words)
    assert not clash, f"stems clash with existing names: {clash}"
    rng = stream("companies")
    name_rng = stream("names")
    companies: list[dict] = []
    names: set[str] = set()
    tickers: set[str] = set(forbidden_tickers)
    for sector in sorted(SECTORS):
        params = SECTORS[sector]
        for _ in range(params["n"]):
            while True:
                name = f"{STEMS[name_rng.integers(len(STEMS))]} {SUFFIXES[sector][name_rng.integers(len(SUFFIXES[sector]))]}"
                if name not in names:
                    break
            names.add(name)
            ticker = make_ticker(name, tickers, name_rng)
            tickers.add(ticker)
            listing = str(rng.choice(CURRENCIES, p=[LISTING_WEIGHTS[c] for c in CURRENCIES]))
            reporting = listing
            if listing != "USD" and sector in ("Energy", "Materials") and rng.random() < 0.30:
                reporting = "USD"  # London-, Johannesburg- or Frankfurt-listed resource companies reporting in dollars
            elif listing != "USD" and sector == "Technology" and rng.random() < 0.06:
                reporting = "USD"
            companies.append(dict(ticker=ticker, name=name, sector=sector, listing_currency=listing, reporting_currency=reporting))

    # Listing history: most listed long ago; some list during the period; some are delisted during it.
    order = rng.permutation(len(companies))
    ipo = set(order[:122].tolist())
    days_2022_on = [d for d in BUSINESS_DAYS if d >= date(2022, 1, 10) and d <= date(2026, 6, 30)]
    for index, company in enumerate(companies):
        if index in ipo:
            company["listed_on"] = days_2022_on[int(rng.integers(len(days_2022_on)))]
        else:
            year = int(rng.integers(1962, 2021))
            company["listed_on"] = next_business_day(date(year, 1, 1) + timedelta(days=int(rng.integers(0, 365))))
        company["delisted_on"] = None
        company["fate"] = None
    candidates = [i for i in order[122:].tolist()] + [i for i in order[:122].tolist() if companies[i]["listed_on"] < date(2023, 6, 1)][:6]
    delisted = candidates[:136] + candidates[-6:]
    fates = rng.choice(["acquired", "failed", "withdrawn"], size=len(delisted), p=[0.55, 0.30, 0.15])
    for index, fate in zip(delisted, fates):
        company = companies[index]
        earliest = max(date(2022, 3, 1), company["listed_on"] + timedelta(days=400))
        window = [d for d in BUSINESS_DAYS if earliest <= d <= date(2026, 9, 30)]
        company["delisted_on"] = window[int(rng.integers(len(window)))]
        company["fate"] = str(fate)

    # The firm's identifier follows the order of listing, so it is not the ticker order.
    companies.sort(key=lambda c: (c["listed_on"], c["ticker"]))
    for company_id, company in enumerate(companies, start=1):
        company["company_id"] = company_id
    return companies


# --------------------------------------------------------------------------------------
# Quarterly fundamentals (the truth, before publication)
# --------------------------------------------------------------------------------------

MACRO = np.array([0.01, 0.02, 0.02, 0.015, 0.01, 0.0, -0.01, -0.015, -0.02, -0.01, 0.0, 0.005,
                  0.01, 0.01, 0.015, 0.01, 0.005, 0.0, 0.005, 0.01, 0.01, 0.015, 0.01])  # quarterly demand cycle
COMMODITY = np.array([0.04, 0.06, 0.08, 0.10, 0.14, 0.10, 0.02, -0.04, -0.05, -0.04, -0.02, 0.0,
                      0.01, -0.01, -0.02, -0.03, -0.02, 0.0, 0.01, 0.0, -0.01, 0.0, 0.01])


def simulate(company: dict, index: int) -> dict:
    """23 quarters of true figures for one company, in millions of its reporting currency."""
    rng = stream("fundamentals", index)
    p = SECTORS[company["sector"]]
    financial = company["sector"] == "Financials"
    n = len(QUARTERS)
    annual_usd = float(np.clip(math.exp(rng.normal(math.log(900.0), 1.25)), 25.0, 90000.0))
    annual = annual_usd / NOMINAL_USD[company["reporting_currency"]]
    growth = p["growth"] + rng.normal(0.0, 0.05)
    margin = p["margin"] + rng.normal(0.0, p["spread"])
    story = None
    roll = rng.random()
    if company["sector"] == "Healthcare" and roll < 0.06:
        story = "pre_revenue"
    elif company["sector"] in ("Technology", "Healthcare") and roll < 0.12:
        story = "cash_burner"
    elif company["sector"] in ("Consumer Discretionary", "Consumer Staples", "Industrials") and roll < 0.025:
        story = "negative_equity"
    if company.get("fate") == "failed":
        story = "failing"
    if story == "cash_burner":
        margin = rng.uniform(-0.45, -0.05)
        growth = rng.uniform(0.15, 0.40)
    commodity_beta = {"Energy": 1.0, "Materials": 0.8}.get(company["sector"], 0.0)
    cyc = {"Consumer Discretionary": 1.6, "Industrials": 1.3, "Materials": 1.0, "Technology": 0.8}.get(company["sector"], 0.4)

    level = math.log(annual / 4.0)
    revenue, ebitda, net_income, fcf, dividends, equity, debt, cash, shares = ([0.0] * n for _ in range(9))
    payer = rng.random() < p["payers"] and story not in ("pre_revenue", "cash_burner")
    book_to_sales = {"Real Estate": 6.0, "Utilities": 1.6, "Financials": 2.2}.get(company["sector"], 0.55) * math.exp(rng.normal(0, 0.3))
    eq = annual * book_to_sales
    if story == "negative_equity":
        eq = -annual * rng.uniform(0.05, 0.35)
    base_ebitda = max(margin, 0.05) * annual
    dt = (p["lev"] * base_ebitda + (annual * rng.uniform(1.5, 5.0) if financial else 0.0)) * math.exp(rng.normal(0, 0.35))
    if story == "negative_equity":
        dt = max(dt, 3.5 * base_ebitda)
    sh = annual_usd * p["mult"] * 0.7 / TYPICAL_PRICE[company["listing_currency"]] / NOMINAL_USD[company["listing_currency"]] * math.exp(rng.normal(0, 0.5))
    sh = max(sh, 2.0)
    impairment_quarters = set(np.nonzero(rng.random(n) < 0.012)[0].tolist())
    failing_from = n
    if story == "failing" and company["delisted_on"]:
        last_q = max(i for i, (y, q) in enumerate(QUARTERS) if quarter_end(y, q) < company["delisted_on"]) if quarter_end(*QUARTERS[0]) < company["delisted_on"] else 0
        failing_from = max(0, last_q - int(rng.integers(4, 8)))
    payout_ratio = p["payout"] * math.exp(rng.normal(0, 0.2))
    ttm_ni: list[float] = []
    for i, (year, q) in enumerate(QUARTERS):
        shock = rng.normal(0.0, 0.03)
        level += growth / 4.0 + shock + 0.6 * cyc * (MACRO[i] - (MACRO[i - 1] if i else 0.0)) + commodity_beta * (COMMODITY[i] - (COMMODITY[i - 1] if i else 0.0))
        if i >= failing_from:
            level -= rng.uniform(0.05, 0.15)
        season = p["season"][q - 1] * 4.0
        rev = math.exp(level) * season
        if story == "pre_revenue":
            rev = 0.0 if i < 10 + int(index % 7) else math.exp(level) * 0.05 * (i - 9)
        m = margin + rng.normal(0.0, 0.02) + commodity_beta * COMMODITY[i] * 0.8
        if i >= failing_from:
            m = min(m, 0.0) - rng.uniform(0.05, 0.3) * (i - failing_from + 1) / 3
        burn = annual * rng.uniform(0.08, 0.15) if story == "pre_revenue" else 0.0
        e = m * rev - burn
        da = p["da"] * max(rev, annual / 8) * math.exp(rng.normal(0, 0.08))
        interest = (0.012 if company["reporting_currency"] != "ZAR" else 0.02) * dt
        impairment = rng.uniform(0.2, 1.2) * annual / 4 if i in impairment_quarters else 0.0
        if i >= failing_from and rng.random() < 0.4:
            impairment += rng.uniform(0.1, 0.5) * annual / 4
        if financial:
            pretax = m * rev - impairment
        else:
            pretax = e - da - interest - impairment
        tax = 0.25 * max(pretax, 0.0)
        ni = pretax - tax
        capex = p["capex"] * max(rev, annual / 8) * math.exp(rng.normal(0, 0.15))
        nwc = 0.10 * (rev - (revenue[i - 4] if i >= 4 else rev)) + rng.normal(0, 0.02) * max(rev, annual / 8)
        if financial:
            f = ni * rng.uniform(0.6, 1.25) + rng.normal(0, 0.05) * rev
        else:
            f = e - capex - tax - interest - nwc
        ttm_ni.append(ni)
        recent = sum(ttm_ni[-4:]) / len(ttm_ni[-4:])
        div = max(payout_ratio * recent, 0.0) if payer and i < failing_from else 0.0
        issuance = 0.0
        if story in ("pre_revenue", "cash_burner", "failing") and rng.random() < 0.18:
            issuance = annual * rng.uniform(0.2, 0.6)
            sh *= 1.0 + rng.uniform(0.08, 0.30)
        elif rng.random() < 0.02:
            issuance = annual * rng.uniform(0.05, 0.2)
            sh *= 1.0 + rng.uniform(0.03, 0.10)
        else:
            sh *= 1.0 + rng.normal(-0.002 if payer else 0.002, 0.003)
        eq = eq + ni - div + issuance
        dt = max(dt * math.exp(rng.normal(0.0, 0.035)), 0.0)
        if i >= failing_from:
            dt *= 1.04
        c = max(p["cash"] * max(rev, annual / 8) * 4 * math.exp(rng.normal(0, 0.2)), 0.5)
        if story in ("pre_revenue", "cash_burner"):
            c = max(c, annual * rng.uniform(0.5, 1.5))
        revenue[i], ebitda[i], net_income[i], fcf[i], dividends[i] = rev, e, ni, f, div
        equity[i], debt[i], cash[i], shares[i] = eq, dt, c, sh
    return dict(
        story=story,
        revenue=[r2(v) for v in revenue],
        ebitda=[None if financial else r2(v) for v in ebitda],
        net_income=[r2(v) for v in net_income],
        free_cash_flow=[r2(v) for v in fcf],
        dividends=[r2(v) for v in dividends],
        total_equity=[r2(v) for v in equity],
        total_debt=[r2(v) for v in debt],
        cash=[r2(v) for v in cash],
        shares=[round(v, 3) for v in shares],
        margin=margin,
        failing_from=failing_from,
    )


FIGURES = ["revenue_m", "ebitda_m", "net_income_m", "free_cash_flow_m", "dividends_m", "total_equity_m", "total_debt_m", "cash_m", "shares_m"]
TRUTH_KEY = dict(zip(FIGURES, ["revenue", "ebitda", "net_income", "free_cash_flow", "dividends", "total_equity", "total_debt", "cash", "shares"]))


# --------------------------------------------------------------------------------------
# Publication: originals, late and missing quarters, restatements, missing cells
# --------------------------------------------------------------------------------------


def build_filings(companies: list[dict], truth: dict[int, dict]) -> tuple[list[dict], dict]:
    rng = stream("filing")
    defects: dict = {"late": [], "out_of_order": [], "never_filed": [], "prospectus": [], "restated": [], "restated_twice": [],
                     "restatement_fills_missing": [], "restatement_flips_sign": [], "missing_cells": {}}
    originals: list[dict] = []
    for company in companies:
        cid = company["company_id"]
        t = truth[cid]
        base_lag = int(rng.integers(24, 50))
        annual_extra = int(rng.integers(18, 36))
        for i, (year, q) in enumerate(QUARTERS):
            end = quarter_end(year, q)
            lag = base_lag + (annual_extra if q == 4 else 0) + int(rng.integers(-3, 7))
            published = next_business_day(end + timedelta(days=lag))
            row = dict(company_id=cid, fiscal_year=year, fiscal_quarter=q, period_end=end, published_on=published, i=i)
            for column in FIGURES:
                row[column] = t[TRUTH_KEY[column]][i]
            originals.append(row)

    by_company: dict[int, list[dict]] = {}
    for row in originals:
        by_company.setdefault(row["company_id"], []).append(row)
    ticker = {c["company_id"]: c["ticker"] for c in companies}
    company_of = {c["company_id"]: c for c in companies}

    # Late filings (published 45 to 140 days later than usual), and a few that arrive after the next quarter.
    # Defects are recorded only for rows that reach the database as planted (filtered after `kept` below).
    late_marks: list[tuple[list, dict]] = []
    for cid, rows in by_company.items():
        for k, row in enumerate(rows):
            if rng.random() < 0.010:
                row["published_on"] = next_business_day(row["published_on"] + timedelta(days=int(rng.integers(45, 140))))
                late_marks.append(([ticker[cid], row["fiscal_year"], row["fiscal_quarter"]], row))
    late_pairs = 0
    for cid in rng.permutation(sorted(by_company)).tolist():
        rows = by_company[cid]
        if late_pairs >= 14 or company_of[cid]["listed_on"] > date(2021, 1, 1):
            continue
        k = int(rng.integers(4, len(rows) - 3))
        row, following = rows[k], rows[k + 1]
        row["published_on"] = next_business_day(following["published_on"] + timedelta(days=int(rng.integers(3, 40))))
        late_pairs += 1

    # Quarters never filed.
    dropped: dict[int, list] = {}
    for cid in rng.permutation(sorted(by_company)).tolist()[:34]:
        rows = by_company[cid]
        k = int(rng.integers(2, len(rows) - 2))
        dropped[id(rows[k])] = [ticker[cid], rows[k]["fiscal_year"], rows[k]["fiscal_quarter"]]

    kept: list[dict] = []
    moved_to_listing: set[int] = set()   # rows whose publication date became the listing day
    gaps: set[int] = set()               # dropped quarters that would otherwise have been published
    for company in companies:
        cid = company["company_id"]
        listed, delisted = company["listed_on"], company["delisted_on"]
        history = [row for row in by_company[cid] if row["period_end"] < listed]
        prospectus = {id(row) for row in history[-8:]}
        for row in by_company[cid]:
            if row["period_end"] < listed:
                if id(row) not in prospectus:
                    continue  # too early for the prospectus: never published
                row["published_on"] = listed
                moved_to_listing.add(id(row))
            elif row["published_on"] < listed:
                row["published_on"] = listed
                moved_to_listing.add(id(row))
            if delisted is not None and row["published_on"] >= delisted:
                continue
            if row["published_on"] > LAST_DAY:
                continue
            if id(row) in dropped:
                gaps.add(id(row))
                continue
            kept.append(row)
        if listed > FIRST_DAY and history:
            defects["prospectus"].append([company["ticker"], listed.isoformat(), len(prospectus)])

    # The defects as they reach the database: a late filing that was never published (after the delivery or a
    # delisting) or was folded into a prospectus is not late; a quarter dropped after a delisting is not a gap.
    kept_ids = {id(row) for row in kept}
    defects["late"] = [entry for entry, row in late_marks if id(row) in kept_ids and id(row) not in moved_to_listing]
    defects["never_filed"] = [entry for row_id, entry in dropped.items() if row_id in gaps]
    first_published = {(r["company_id"], r["fiscal_year"], r["fiscal_quarter"]): r["published_on"] for r in kept}
    for row in sorted(kept, key=lambda r: (ticker[r["company_id"]], r["fiscal_year"], r["fiscal_quarter"])):
        year, q = row["fiscal_year"], row["fiscal_quarter"]
        following = first_published.get((row["company_id"], year + (q == 4), 1 if q == 4 else q + 1))
        if following is not None and following < row["published_on"]:
            defects["out_of_order"].append([ticker[row["company_id"]], year, q, row["published_on"].isoformat()])

    # Missing cells in the originals.
    miss = stream("missing")
    rates = {"revenue_m": 0.0015, "ebitda_m": 0.004, "net_income_m": 0.002, "free_cash_flow_m": 0.02, "dividends_m": 0.01,
             "total_equity_m": 0.002, "total_debt_m": 0.003, "cash_m": 0.006, "shares_m": 0.0015}
    for column in FIGURES:
        defects["missing_cells"][column] = 0
    for row in kept:
        for column in FIGURES:
            if row[column] is not None and miss.random() < rates[column]:
                row[column] = None
                defects["missing_cells"][column] += 1

    # Restatements: a new row for the same quarter, published later. The original is never changed.
    rs = stream("restate")
    restatements: list[dict] = []
    for row in kept:
        company = company_of[row["company_id"]]
        if rs.random() >= 0.03 or row["published_on"] > date(2026, 7, 31):
            continue
        published = next_business_day(row["published_on"] + timedelta(days=int(rs.integers(30, 420))))
        if published > LAST_DAY or (company["delisted_on"] and published >= company["delisted_on"]):
            continue
        new = dict(row)
        new["published_on"] = published
        kind = rs.choice(["earnings", "revenue", "fill", "flip"], p=[0.6, 0.25, 0.08, 0.07])
        if row["free_cash_flow_m"] is None and rs.random() < 0.7:
            kind = "fill"
        if kind == "fill" and row["free_cash_flow_m"] is not None:
            kind = "earnings"
        if kind == "flip" and not (row["net_income_m"] is not None and 0 < row["net_income_m"] < 0.08 * max(row["revenue_m"] or 0, 1)):
            kind = "earnings"
        if kind == "earnings" and row["net_income_m"] is not None:
            change = abs(row["net_income_m"]) * rs.uniform(0.08, 0.45)
            new["net_income_m"] = r2(row["net_income_m"] - change)
            if row["ebitda_m"] is not None:
                new["ebitda_m"] = r2(row["ebitda_m"] - change * rs.uniform(0.5, 1.0))
            if row["total_equity_m"] is not None:
                new["total_equity_m"] = r2(row["total_equity_m"] - change)
        elif kind == "revenue" and row["revenue_m"] is not None:
            cut = row["revenue_m"] * rs.uniform(0.01, 0.07)
            new["revenue_m"] = r2(row["revenue_m"] - cut)
            if row["ebitda_m"] is not None:
                new["ebitda_m"] = r2(row["ebitda_m"] - cut * 0.6)
            if row["net_income_m"] is not None:
                new["net_income_m"] = r2(row["net_income_m"] - cut * 0.45)
        elif kind == "fill":
            truth_value = truth[row["company_id"]]["free_cash_flow"][row["i"]]
            new["free_cash_flow_m"] = truth_value
            defects["restatement_fills_missing"].append([company["ticker"], row["fiscal_year"], row["fiscal_quarter"], published.isoformat()])
        elif kind == "flip":
            new["net_income_m"] = r2(-row["net_income_m"] * rs.uniform(0.3, 1.5))
            if row["total_equity_m"] is not None:
                new["total_equity_m"] = r2(row["total_equity_m"] - row["net_income_m"] + new["net_income_m"])
            defects["restatement_flips_sign"].append([company["ticker"], row["fiscal_year"], row["fiscal_quarter"], published.isoformat()])
        else:
            continue
        restatements.append(new)
        defects["restated"].append([company["ticker"], row["fiscal_year"], row["fiscal_quarter"], row["published_on"].isoformat(), published.isoformat()])
        if rs.random() < 0.09:
            second = next_business_day(published + timedelta(days=int(rs.integers(20, 200))))
            if second <= LAST_DAY and not (company["delisted_on"] and second >= company["delisted_on"]):
                again = dict(new)
                again["published_on"] = second
                if new["net_income_m"] is not None:
                    again["net_income_m"] = r2(new["net_income_m"] * rs.uniform(0.85, 1.1))
                if new["revenue_m"] is not None:
                    again["revenue_m"] = r2(new["revenue_m"] * rs.uniform(0.99, 1.005))
                restatements.append(again)
                defects["restated_twice"].append([company["ticker"], row["fiscal_year"], row["fiscal_quarter"], second.isoformat()])

    rows = kept + restatements
    rows.sort(key=lambda r: (r["published_on"], r["company_id"], r["fiscal_year"], r["fiscal_quarter"]))
    for filing_id, row in enumerate(rows, start=1):
        row["filing_id"] = filing_id
    return rows, defects


# --------------------------------------------------------------------------------------
# Prices
# --------------------------------------------------------------------------------------


def build_prices(companies: list[dict], truth: dict[int, dict], rates: dict) -> list[tuple[int, str, float]]:
    market = stream("market")
    months = len(MONTH_ENDS)
    # Persistent market and sector deviations from fair value (AR(1) in logs, monthly).
    def ar1(rng, sd, rho, size):
        out = np.zeros(size)
        for k in range(1, size):
            out[k] = rho * out[k - 1] + rng.normal(0.0, sd)
        return out
    market_path = ar1(market, 0.035, 0.95, months + 2)
    sector_path = {sector: ar1(stream("market", k + 1), 0.03, 0.93, months + 2) for k, sector in enumerate(sorted(SECTORS))}
    month_index = {d: k for k, d in enumerate(MONTH_ENDS)}

    rows: list[tuple[int, str, float]] = []
    for company in companies:
        cid = company["company_id"]
        t = truth[cid]
        p = SECTORS[company["sector"]]
        rng = stream("prices", cid)
        own = ar1(rng, 0.07, 0.90, months + 2)
        premium = math.exp(rng.normal(0.0, 0.25))
        listed, delisted = company["listed_on"], company["delisted_on"]
        start = max(listed, FIRST_DAY)
        end = previous_business_day(delisted) if delisted else LAST_DAY
        dates = [d for d in MONTH_ENDS if start <= d <= end]
        if listed >= FIRST_DAY and listed not in dates:
            dates.append(listed)
        if delisted and end not in dates and end >= start:
            dates.append(end)
        dates.sort()
        for d in dates:
            # The latest quarter that has ended by d (the market sees the business, not the filings).
            i = max([k for k, (y, q) in enumerate(QUARTERS) if quarter_end(y, q) <= d] or [0])
            window = range(max(0, i - 3), i + 1)
            revenue = sum(t["revenue"][k] for k in window) * 4 / len(window)
            equity = t["total_equity"][i]
            if company["sector"] == "Financials":
                roe = sum(t["net_income"][k] for k in window) * 4 / len(window) / max(abs(equity), 1.0)
                fair = max(equity, 0.2 * revenue) * p["mult"] * math.exp(4.0 * (roe - 0.11))
            elif t["story"] == "pre_revenue":
                fair = abs(t["total_equity"][0]) * 2.5 + 200.0 / NOMINAL_USD[company["reporting_currency"]]
            else:
                margins = [t["ebitda"][k] / t["revenue"][k] for k in window if t["revenue"][k] > 0]
                margin = sum(margins) / len(margins) if margins else 0.0
                quality = float(np.clip(1.0 + 3.0 * (margin - p["margin"]), 0.25, 3.0))
                ev = p["mult"] * revenue * quality
                net_debt = t["total_debt"][i] - t["cash"][i]
                fair = max(ev - net_debt, 0.06 * revenue + 5.0)
            k = month_index.get(d, None)
            if k is None:
                k = max(j for j, m in enumerate(MONTH_ENDS) if m <= d) if d >= MONTH_ENDS[0] else 0
            deviation = market_path[k] + sector_path[company["sector"]][k] + own[k]
            if company.get("fate") == "failed" and delisted and (delisted - d).days < 240:
                deviation -= 2.2 * (240 - (delisted - d).days) / 240
            if company.get("fate") == "acquired" and delisted and (delisted - d).days < 70:
                deviation += 0.28
            cap_reporting = fair * premium * math.exp(deviation)
            cap_listing = cap_reporting * usd_per(rates, d, company["reporting_currency"]) / usd_per(rates, d, company["listing_currency"])
            close = cap_listing / t["shares"][i]
            close = round(max(close, 0.01), 2)
            rows.append((cid, d.isoformat(), close))
    return rows


# --------------------------------------------------------------------------------------
# Writing
# --------------------------------------------------------------------------------------

SCHEMA = """
CREATE TABLE companies (
    company_id          INTEGER PRIMARY KEY,
    ticker              TEXT NOT NULL UNIQUE,
    name                TEXT NOT NULL,
    sector              TEXT NOT NULL,
    listing_currency    TEXT NOT NULL CHECK (listing_currency IN ('USD', 'GBP', 'EUR', 'ZAR')),
    reporting_currency  TEXT NOT NULL CHECK (reporting_currency IN ('USD', 'GBP', 'EUR', 'ZAR')),
    listed_on           TEXT NOT NULL,
    delisted_on         TEXT
);
CREATE TABLE filings (
    filing_id           INTEGER PRIMARY KEY,
    company_id          INTEGER NOT NULL REFERENCES companies (company_id),
    fiscal_year         INTEGER NOT NULL,
    fiscal_quarter      INTEGER NOT NULL CHECK (fiscal_quarter BETWEEN 1 AND 4),
    period_end          TEXT NOT NULL,
    published_on        TEXT NOT NULL,
    revenue_m           REAL,
    ebitda_m            REAL,
    net_income_m        REAL,
    free_cash_flow_m    REAL,
    dividends_m         REAL,
    total_equity_m      REAL,
    total_debt_m        REAL,
    cash_m              REAL,
    shares_m            REAL,
    UNIQUE (company_id, fiscal_year, fiscal_quarter, published_on)
);
CREATE TABLE prices (
    company_id          INTEGER NOT NULL REFERENCES companies (company_id),
    date                TEXT NOT NULL,
    close               REAL NOT NULL CHECK (close > 0),
    PRIMARY KEY (company_id, date)
) WITHOUT ROWID;
CREATE TABLE fx_rates (
    date                TEXT NOT NULL,
    currency            TEXT NOT NULL CHECK (currency IN ('EUR', 'GBP', 'ZAR')),
    usd_per_unit        REAL NOT NULL CHECK (usd_per_unit > 0),
    PRIMARY KEY (date, currency)
) WITHOUT ROWID;
"""


def write_database(companies, filings, prices, fx_rows) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for leftover in [DB_PATH, DB_PATH.with_name(DB_PATH.name + "-journal")]:
        leftover.unlink(missing_ok=True)
    connection = sqlite3.connect(DB_PATH)
    try:
        connection.executescript("PRAGMA page_size = 4096; PRAGMA journal_mode = DELETE; PRAGMA foreign_keys = ON;")
        connection.executescript(SCHEMA)
        connection.executemany(
            "INSERT INTO companies VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            [(c["company_id"], c["ticker"], c["name"], c["sector"], c["listing_currency"], c["reporting_currency"],
              c["listed_on"].isoformat(), c["delisted_on"].isoformat() if c["delisted_on"] else None) for c in companies],
        )
        connection.executemany(
            f"INSERT INTO filings VALUES ({', '.join('?' * 15)})",
            [(f["filing_id"], f["company_id"], f["fiscal_year"], f["fiscal_quarter"], f["period_end"].isoformat(),
              f["published_on"].isoformat(), *[f[c] for c in FIGURES]) for f in filings],
        )
        connection.executemany("INSERT INTO prices VALUES (?, ?, ?)", sorted(prices))
        connection.executemany("INSERT INTO fx_rates VALUES (?, ?, ?)", fx_rows)
        connection.commit()
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        connection.execute("VACUUM")
        connection.commit()
    finally:
        connection.close()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# --------------------------------------------------------------------------------------
# Verification of what lessons rely on
# --------------------------------------------------------------------------------------


def verify(companies, filings, prices, fx_rows) -> dict:
    tickers = [c["ticker"] for c in companies]
    assert len(set(tickers)) == len(tickers) == 2000
    assert len({c["name"] for c in companies}) == 2000
    _, forbidden_tickers = forbidden_names()
    assert not set(tickers) & forbidden_tickers
    # Exchange rates agree with the market file on every date it covers.
    with open(V1_DIR / "market" / "fx_rates.csv", newline="", encoding="utf-8") as handle:
        market = {(r["date"], r["currency"]): float(r["usd_per_unit"]) for r in csv.DictReader(handle)}
    ours = {(d, c): v for d, c, v in fx_rows}
    assert all(ours[key] == value for key, value in market.items())
    first_market = {c: market[(MARKET_FX_START.isoformat(), c)] for c in ("EUR", "GBP", "ZAR")}
    day_before = previous_business_day(MARKET_FX_START).isoformat()
    jump = {c: abs(math.log(ours[(day_before, c)] / first_market[c])) for c in first_market}
    assert max(jump.values()) < 0.03, jump
    # Every filing is published after its quarter ends and no later than the delivery.
    for f in filings:
        assert f["period_end"] < f["published_on"] <= LAST_DAY
    # Prices exist only while a company is listed.
    company_of = {c["company_id"]: c for c in companies}
    for cid, day, _ in prices:
        c = company_of[cid]
        d = date.fromisoformat(day)
        assert c["listed_on"] <= d and (c["delisted_on"] is None or d < c["delisted_on"])
    listed_on = lambda d: sum(1 for c in companies if c["listed_on"] <= d and (c["delisted_on"] is None or d < c["delisted_on"]))
    return {
        "companies": len(companies),
        "listed_on": {d: listed_on(date.fromisoformat(d)) for d in ["2022-06-30", "2024-06-28", "2026-10-30"]},
        "delisted": sum(1 for c in companies if c["delisted_on"]),
        "listed_during_period": sum(1 for c in companies if c["listed_on"] > FIRST_DAY),
        "reporting_differs_from_listing": sum(1 for c in companies if c["reporting_currency"] != c["listing_currency"]),
        "by_listing_currency": {cur: sum(1 for c in companies if c["listing_currency"] == cur) for cur in CURRENCIES},
        "by_reporting_currency": {cur: sum(1 for c in companies if c["reporting_currency"] == cur) for cur in CURRENCIES},
        "filings": len(filings),
        "prices": len(prices),
        "fx_rates": len(fx_rows),
        "fx_largest_log_step_into_market_file": round(max(jump.values()), 5),
    }


def main() -> None:
    forbidden_words, forbidden_tickers = forbidden_names()
    rates, fx_rows = build_fx()
    companies = build_companies(forbidden_words, forbidden_tickers)
    truth = {c["company_id"]: simulate(c, c["company_id"]) for c in companies}
    filings, defects = build_filings(companies, truth)
    prices = build_prices(companies, truth, rates)
    write_database(companies, filings, prices, fx_rows)
    summary = verify(companies, filings, prices, fx_rows)

    ticker = {c["company_id"]: c["ticker"] for c in companies}
    stories: dict[str, list] = {}
    for c in companies:
        story = truth[c["company_id"]]["story"]
        if story:
            stories.setdefault(story, []).append(c["ticker"])
    negative = {
        "loss_quarters": sum(1 for f in filings if f["net_income_m"] is not None and f["net_income_m"] < 0),
        "negative_ebitda_quarters": sum(1 for f in filings if f["ebitda_m"] is not None and f["ebitda_m"] < 0),
        "negative_fcf_quarters": sum(1 for f in filings if f["free_cash_flow_m"] is not None and f["free_cash_flow_m"] < 0),
        "negative_equity_quarters": sum(1 for f in filings if f["total_equity_m"] is not None and f["total_equity_m"] < 0),
        "zero_revenue_quarters": sum(1 for f in filings if f["revenue_m"] == 0),
        "companies_with_negative_equity": sorted({ticker[f["company_id"]] for f in filings if f["total_equity_m"] is not None and f["total_equity_m"] < 0}),
    }
    manifest = {
        "dataset": "screening",
        "version": VERSION,
        "description": "About 2,000 fictional listed companies with five and three-quarter years of quarterly filings, every restatement and its publication date, month-end prices and daily exchange rates: the raw layer of the research database for the equity screening engine (capstone CAP01).",
        "generator": "content/datasets/generators/build_screening.py",
        "seed": SEED,
        "sqlite_version": sqlite3.sqlite_version,
        "depends_on": {
            "../market/fx_rates.csv": "reproduced exactly on every date it covers (2023-11-01 to 2026-10-30)",
            "../universe.csv, ../market/clients.csv, ../finance/funds.csv": "names and tickers that must not be reused",
        },
        "notes": [
            "Synthetic data. Companies are fictional. Nothing here is evidence about real markets or future returns.",
            "The delivery is as of 2026-10-30: every filing published on or before that day, and nothing later.",
            "Fiscal years end on 31 December; fiscal quarter q of year y ends on 31 March, 30 June, 30 September or 31 December.",
            "Money is in millions of the company's reporting currency, to two decimal places. Prices are in units of the listing currency per share. shares_m is millions of shares.",
            "Flows are for the quarter alone: revenue_m, ebitda_m, net_income_m, free_cash_flow_m, dividends_m (dividends paid). Balances are at the quarter end: total_equity_m, total_debt_m (gross borrowings), cash_m, shares_m.",
            "Financials do not report EBITDA: ebitda_m is NULL for every Financials filing.",
            "Each filing carries its own publication date. This replaces the firm's 1 March convention for annual accounts (C2.7), which applies only to data without dates.",
            "A restatement is a new row for the same company and quarter with a later published_on. Earlier rows are never changed or deleted. A restatement repeats every figure of the quarter, corrected or not.",
            "A company is listed on day d when listed_on <= d and (delisted_on is NULL or d < delisted_on). Its last close is on the business day before delisted_on.",
            "Companies that list during the period publish up to eight earlier quarters in their prospectus, all with published_on equal to listed_on.",
            "Prices: the close on the last business day of each month while listed, plus the close on the listing day and on the last trading day.",
            "fx_rates: US dollars per unit of EUR, GBP and ZAR on every business day (Monday to Friday, no holidays) from 2021-01-01. USD is not listed: one dollar is always 1.",
            "The identities of a full accounting model are not enforced: a restatement changes its own quarter only.",
            "Price dynamics, by construction: a company's market value is its fair value (from its fundamentals) times exp(market + sector + own sentiment), each an AR(1) in logs (monthly persistence 0.95, 0.93 and 0.90). Sentiment decays towards fair value, so cheapness against fundamentals tends to correct and past returns tend to reverse at every horizon from one to twenty-four months: past-12-month winners (skipping a month) trailed losers by about 15% a year, decile against decile, t about -3.9. This is a property of this simulated market, not a finding about real ones, where published evidence on momentum and value differs by period and market.",
        ],
        "tables": {
            "companies": {
                "rows": len(companies),
                "columns": {
                    "company_id": "The firm's identifier, assigned in order of listing (not ticker order).",
                    "ticker": "Exchange ticker, unique and never reused.",
                    "name": "Company name (fictional).",
                    "sector": "One of ten sectors.",
                    "listing_currency": "Currency of the share price.",
                    "reporting_currency": "Currency of the filings. Differs from the listing currency for some resource and technology companies.",
                    "listed_on": "First day of listing, ISO date.",
                    "delisted_on": "First day no longer listed, ISO date; NULL if still listed on 2026-10-30.",
                },
            },
            "filings": {
                "rows": len(filings),
                "columns": {
                    "filing_id": "Identifier, in order of publication.",
                    "company_id": "References companies.",
                    "fiscal_year": "Fiscal year (ends 31 December).",
                    "fiscal_quarter": "1 to 4.",
                    "period_end": "Last day of the quarter, ISO date.",
                    "published_on": "Day the filing was published and became known to the firm, ISO date.",
                    **{c: ("Flow for the quarter, millions of the reporting currency; NULL when not reported." if c in FIGURES[:5] else
                           "Millions of shares at the quarter end; NULL when not reported." if c == "shares_m" else
                           "Balance at the quarter end, millions of the reporting currency; NULL when not reported.") for c in FIGURES},
                },
            },
            "prices": {"rows": len(prices), "columns": {"company_id": "References companies.", "date": "ISO date.", "close": "Closing price in the listing currency."}},
            "fx_rates": {"rows": len(fx_rows), "columns": {"date": "Business day, ISO date.", "currency": "EUR, GBP or ZAR.", "usd_per_unit": "US dollars per one unit of the currency, six decimal places."}},
        },
        "indexes": "Primary keys and the UNIQUE constraint on filings only; no secondary indexes.",
        "defects": {
            "restated": {"count": len(defects["restated"]), "columns": ["ticker", "fiscal_year", "fiscal_quarter", "original_published_on", "restated_on"], "rows": defects["restated"]},
            "restated_twice": {"count": len(defects["restated_twice"]), "columns": ["ticker", "fiscal_year", "fiscal_quarter", "second_restatement_on"], "rows": defects["restated_twice"]},
            "restatement_fills_missing": {"note": "The original filing left free_cash_flow_m NULL; the restatement reports it.", "rows": defects["restatement_fills_missing"]},
            "restatement_flips_sign": {"note": "A small profit restated as a loss.", "rows": defects["restatement_flips_sign"]},
            "late": {"note": "Published 45 to 140 days later than the company usually publishes.", "rows": defects["late"]},
            "out_of_order": {"note": "Published after the following quarter's filing: between the two dates the latest quarter is known but this one is not. Fourteen were planted this way; the rest are late filings that overtook the next quarter.", "columns": ["ticker", "fiscal_year", "fiscal_quarter", "published_on"], "rows": defects["out_of_order"]},
            "never_filed": {"note": "No filing for this quarter, although the company was listed when it would have been published.", "rows": defects["never_filed"]},
            "prospectus": {"note": "Listed during the period: earlier quarters published on the listing day.", "columns": ["ticker", "listed_on", "quarters"], "rows": defects["prospectus"]},
            "missing_cells": {"note": "NULL figures in original filings, by column (Financials' EBITDA not counted).", "counts": defects["missing_cells"]},
            "negative_and_zero_values": negative,
            "delisted": {
                "columns": ["ticker", "delisted_on", "fate"],
                "rows": [[c["ticker"], c["delisted_on"].isoformat(), c["fate"]] for c in sorted(companies, key=lambda c: c["ticker"]) if c["delisted_on"]],
            },
            "stories": {k: sorted(v) for k, v in sorted(stories.items())},
        },
        "summary": summary,
        "files": {"screening.db": {"bytes": DB_PATH.stat().st_size, "sha256": sha256(DB_PATH)}},
    }
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=1))
    print({k: (v["count"] if isinstance(v, dict) and "count" in v else (len(v["rows"]) if isinstance(v, dict) and "rows" in v else "")) for k, v in manifest["defects"].items()})
    print("sha256", manifest["files"]["screening.db"]["sha256"], manifest["files"]["screening.db"]["bytes"])


if __name__ == "__main__":
    main()

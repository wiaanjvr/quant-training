"""Equity screening engine (CAP01): the reference solution to parts 1 to 4."""

import math
import sqlite3
import tomllib
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from research_fixture import company, filing, fixture_db, price, quarters, rate


# ====================================================================================================
# Part 1: the point-in-time layer
# ====================================================================================================

FLOWS = ["revenue_m", "ebitda_m", "net_income_m", "free_cash_flow_m", "dividends_m"]
BALANCES = ["total_equity_m", "total_debt_m", "cash_m", "shares_m"]
FIGURES = FLOWS + BALANCES

# A view, not a table: it is computed whenever it is read, so tomorrow's filings appear in it without
# rebuilding anything. No new index is needed: the UNIQUE constraint on filings already indexes
# (company_id, fiscal_year, fiscal_quarter, published_on), the order the window function reads in, and
# the primary key of prices serves "the last close on or before the day" for each company.
PIT_LAYER = """
CREATE VIEW IF NOT EXISTS filing_versions AS
SELECT f.*,
       f.published_on AS known_from,
       LEAD(f.published_on) OVER (
           PARTITION BY f.company_id, f.fiscal_year, f.fiscal_quarter
           ORDER BY f.published_on
       ) AS known_to
FROM filings AS f;
"""


def add_pit_layer(conn: sqlite3.Connection) -> None:
    """Create the `filing_versions` view and its indexes. Safe to run more than once."""
    conn.executescript(PIT_LAYER)
    conn.commit()


def known_filings(conn: sqlite3.Connection, as_of: date) -> pd.DataFrame:
    """The version of every quarterly filing the firm held on `as_of`: one row per company and quarter."""
    query = f"""
        SELECT company_id, fiscal_year, fiscal_quarter, period_end, published_on, {", ".join(FIGURES)}
        FROM filing_versions
        WHERE known_from <= :day AND (known_to IS NULL OR known_to > :day)
        ORDER BY company_id, fiscal_year, fiscal_quarter
    """
    frame = pd.read_sql_query(query, conn, params={"day": as_of.isoformat()})
    frame["period_end"] = pd.to_datetime(frame["period_end"])
    frame["published_on"] = pd.to_datetime(frame["published_on"])
    frame[FIGURES] = frame[FIGURES].astype("float64")
    return frame


def trailing(panel: pd.DataFrame, latest: pd.Series, column: str, offsets: range) -> pd.Series:
    """Sum of `column` over the quarters `latest - k` for k in `offsets`; NaN if any is unknown or missing."""
    parts = []
    for k in offsets:
        keys = pd.MultiIndex.from_arrays([latest.index, latest.to_numpy() - k])
        parts.append(panel[column].reindex(keys).to_numpy())
    return pd.Series(pd.DataFrame(parts).T.sum(axis=1, skipna=False).to_numpy(), index=latest.index)


def listed_companies(conn: sqlite3.Connection, day: str) -> pd.DataFrame:
    """The companies listed on `day` (an ISO date), indexed by ticker, A to Z."""
    return pd.read_sql_query(
        """
        SELECT ticker, company_id, name, sector, listing_currency, reporting_currency
        FROM companies
        WHERE listed_on <= :day AND (delisted_on IS NULL OR delisted_on > :day)
        """,
        conn,
        params={"day": day},
    ).set_index("ticker").sort_index()


def last_closes(conn: sqlite3.Connection, day: str) -> pd.DataFrame:
    """Each company's last close on or before `day`, indexed by company_id."""
    return pd.read_sql_query(
        """
        SELECT p.company_id, p.date AS price_date, p.close
        FROM prices AS p
        JOIN (SELECT company_id, MAX(date) AS date FROM prices WHERE date <= :day GROUP BY company_id) AS last
          ON last.company_id = p.company_id AND last.date = p.date
        """,
        conn,
        params={"day": day},
    ).set_index("company_id")


def figures_as_known(known: pd.DataFrame) -> pd.DataFrame:
    """Per company: the latest known quarter's end, trailing flows, prior-year revenue and latest balances."""
    known = known.assign(q=known["fiscal_year"] * 4 + known["fiscal_quarter"] - 1)
    panel = known.set_index(["company_id", "q"])
    latest = known.groupby("company_id")["q"].max()
    figures = pd.DataFrame(index=latest.index)
    figures["period_end"] = panel["period_end"].reindex(pd.MultiIndex.from_arrays([latest.index, latest.to_numpy()])).to_numpy()
    for column in FLOWS:
        figures[column] = trailing(panel, latest, column, range(0, 4))
    figures["revenue_prior_m"] = trailing(panel, latest, "revenue_m", range(4, 8))
    for column in BALANCES:
        figures[column] = trailing(panel, latest, column, range(0, 1))
    return figures


def point_in_time(conn: sqlite3.Connection, as_of: date) -> pd.DataFrame:
    """Every company listed on `as_of`, with its last close and its figures as the firm knew them that day.

    Flows are trailing twelve months (the four quarters up to the latest quarter known); balances are
    those of the latest quarter known. Money is in millions of the reporting currency; the close is in
    the listing currency. Nobody is dropped: what is not known is NaN or NaT.
    """
    day = as_of.isoformat()
    out = listed_companies(conn, day)
    prices = last_closes(conn, day)
    figures = figures_as_known(known_filings(conn, as_of))
    ids = out["company_id"]
    out["price_date"] = pd.to_datetime(prices["price_date"].reindex(ids).to_numpy())
    out["close"] = prices["close"].reindex(ids).to_numpy(dtype="float64")
    out["period_end"] = pd.to_datetime(figures["period_end"].reindex(ids).to_numpy())
    for column in [*FLOWS, "revenue_prior_m", *BALANCES]:
        out[column] = figures[column].reindex(ids).to_numpy(dtype="float64")
    out["company_id"] = out["company_id"].astype("int64")
    return out


# ====================================================================================================
# Part 2: one currency and the thirteen metrics
# ====================================================================================================

METRICS = [
    "market_cap_m", "revenue_m", "revenue_growth", "ebitda_margin", "net_margin", "roe", "debt_to_equity",
    "net_debt_to_ebitda", "pe", "pb", "ev_ebitda", "fcf_yield", "dividend_yield",
]
MONEY = ["revenue_m", "ebitda_m", "net_income_m", "free_cash_flow_m", "dividends_m", "revenue_prior_m",
         "total_equity_m", "total_debt_m", "cash_m"]


def usd_rates(conn: sqlite3.Connection, as_of: date) -> pd.Series:
    """US dollars per unit of each currency: the last rate on or before `as_of` (a dollar is 1)."""
    rates = pd.read_sql_query(
        """
        SELECT r.currency, r.usd_per_unit
        FROM fx_rates AS r
        JOIN (SELECT currency, MAX(date) AS date FROM fx_rates WHERE date <= :day GROUP BY currency) AS last
          ON last.currency = r.currency AND last.date = r.date
        """,
        conn,
        params={"day": as_of.isoformat()},
    ).set_index("currency")["usd_per_unit"]
    rates["USD"] = 1.0
    return rates.astype("float64")


def ratio(top: pd.Series, bottom: pd.Series) -> pd.Series:
    """top / bottom, undefined (NaN) wherever the denominator is missing, zero or negative."""
    return (top / bottom).where(bottom > 0)


def snapshot(conn: sqlite3.Connection, as_of: date, currency: str = "USD") -> pd.DataFrame:
    """Every company listed on `as_of` with the thirteen metrics, money in millions of `currency`."""
    if currency not in ("USD", "GBP", "EUR", "ZAR"):
        raise ValueError(f"unknown base currency {currency!r}: use USD, GBP, EUR or ZAR")
    pit = point_in_time(conn, as_of)
    rates = usd_rates(conn, as_of)
    target = rates.get(currency, float("nan"))   # NaN if no rate is known yet
    reporting = pit["reporting_currency"].map(rates) / target   # base currency per unit of reporting currency
    listing = pit["listing_currency"].map(rates) / target       # base currency per unit of listing currency
    money = pit[MONEY].mul(reporting, axis=0)
    market_cap = pit["close"] * pit["shares_m"] * listing
    net_debt = money["total_debt_m"] - money["cash_m"]

    out = pit[["name", "sector"]].copy()
    out["market_cap_m"] = market_cap
    out["revenue_m"] = money["revenue_m"]
    out["revenue_growth"] = ratio(money["revenue_m"], money["revenue_prior_m"]) - 1
    out["ebitda_margin"] = ratio(money["ebitda_m"], money["revenue_m"])
    out["net_margin"] = ratio(money["net_income_m"], money["revenue_m"])
    out["roe"] = ratio(money["net_income_m"], money["total_equity_m"])
    out["debt_to_equity"] = ratio(money["total_debt_m"], money["total_equity_m"])
    out["net_debt_to_ebitda"] = ratio(net_debt, money["ebitda_m"])
    out["pe"] = ratio(market_cap, money["net_income_m"])
    out["pb"] = ratio(market_cap, money["total_equity_m"])
    out["ev_ebitda"] = ratio(market_cap + net_debt, money["ebitda_m"])
    out["fcf_yield"] = ratio(money["free_cash_flow_m"], market_cap)
    out["dividend_yield"] = ratio(money["dividends_m"], market_cap)
    out[METRICS] = out[METRICS].astype("float64")
    return out


# ====================================================================================================
# Part 3: the criteria file and the screen
# ====================================================================================================

CURRENCIES = {"USD", "GBP", "EUR", "ZAR"}
SECTORS = {
    "Consumer Discretionary", "Consumer Staples", "Energy", "Financials", "Healthcare",
    "Industrials", "Materials", "Real Estate", "Technology", "Utilities",
}
LIMITS = (0.05, 0.95)
EXPLANATION_COLUMNS = ["ticker", "rule", "metric", "value", "status"]


def _number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _only(table: dict, allowed: set, where: str) -> None:
    unknown = sorted(set(table) - allowed)
    if unknown:
        raise ValueError(f"{where}: unknown key(s) {', '.join(unknown)}; allowed: {', '.join(sorted(allowed))}")


def _check_rule(rule, number: int, names: set) -> None:
    """Raise ValueError unless `rule` is a valid sector rule or metric rule with a new name."""
    if not isinstance(rule, dict) or not isinstance(rule.get("name"), str) or not rule["name"].strip():
        raise ValueError(f"rule {number}: every rule needs a `name`")
    where = f"rule {rule['name']!r}"
    if rule["name"] in names:
        raise ValueError(f"{where}: two rules have the same name")
    names.add(rule["name"])
    if "sectors" in rule:
        _only(rule, {"name", "sectors"}, where)
        sectors = rule["sectors"]
        if not isinstance(sectors, list) or not sectors or any(not isinstance(s, str) or s not in SECTORS for s in sectors):
            raise ValueError(f"{where}: `sectors` must be a non-empty list of sector names from: {', '.join(sorted(SECTORS))}")
        return
    _only(rule, {"name", "metric", "min", "max", "relative"}, where)
    if rule.get("metric") not in METRICS:
        raise ValueError(f"{where}: `metric` must be one of {', '.join(METRICS)}")
    if "min" not in rule and "max" not in rule:
        raise ValueError(f"{where}: a metric rule needs `min`, `max` or both")
    for bound in ("min", "max"):
        if bound in rule and not _number(rule[bound]):
            raise ValueError(f"{where}: `{bound}` must be a number")
    if "min" in rule and "max" in rule and rule["min"] > rule["max"]:
        raise ValueError(f"{where}: `min` is greater than `max`, so nothing could pass")
    if "relative" in rule and rule["relative"] != "sector":
        raise ValueError(f"{where}: `relative` can only be \"sector\"")


def _check_rank(part, number: int) -> None:
    """Raise ValueError unless `part` is a valid [[rank]] table."""
    where = f"rank {number}"
    if not isinstance(part, dict):
        raise ValueError(f"{where}: write the ranking as [[rank]] tables")
    _only(part, {"metric", "better", "weight"}, where)
    if part.get("metric") not in METRICS:
        raise ValueError(f"{where}: `metric` must be one of {', '.join(METRICS)}")
    if part.get("better") not in ("high", "low"):
        raise ValueError(f"{where}: `better` must be \"high\" or \"low\"")
    if "weight" in part and not (_number(part["weight"]) and part["weight"] > 0):
        raise ValueError(f"{where}: `weight` must be a positive number")


def load_criteria(path) -> dict:
    """Read and validate a TOML criteria file. Every problem raises ValueError with a readable message."""
    with open(path, "rb") as handle:
        try:
            criteria = tomllib.load(handle)
        except tomllib.TOMLDecodeError as exc:
            raise ValueError(f"{path} is not valid TOML: {exc}") from None
    _only(criteria, {"name", "description", "as_of", "currency", "rules", "rank"}, "criteria")
    if not isinstance(criteria.get("name"), str) or not criteria["name"].strip():
        raise ValueError("criteria: `name` is required and must be text")
    if "description" in criteria and not isinstance(criteria["description"], str):
        raise ValueError("criteria: `description` must be text")
    if type(criteria.get("as_of")) is not date:
        raise ValueError("criteria: `as_of` is required and must be a date, written as 2024-06-28 without quotes")
    if not isinstance(criteria.get("currency"), str) or criteria["currency"] not in CURRENCIES:
        raise ValueError(f"criteria: `currency` must be one of {', '.join(sorted(CURRENCIES))}")
    rules = criteria.get("rules", [])
    if not isinstance(rules, list):
        raise ValueError("criteria: `rules` must be written as [[rules]] tables")
    names: set = set()
    for number, rule in enumerate(rules, start=1):
        _check_rule(rule, number, names)
    rank = criteria.get("rank")
    if not isinstance(rank, list) or not rank:
        raise ValueError("criteria: at least one [[rank]] table is required")
    for number, part in enumerate(rank, start=1):
        _check_rank(part, number)
    return criteria


def sector_zscores(table: pd.DataFrame, columns: list[str], limits=LIMITS) -> pd.DataFrame:
    """Each column winsorised across the whole table, then standardised within each sector (house method)."""
    values = table[columns].astype("float64")
    low, high = values.quantile(limits[0]), values.quantile(limits[1])
    clipped = values.clip(lower=low, upper=high, axis=1)
    grouped = clipped.groupby(table["sector"])
    mean, spread = grouped.transform("mean"), grouped.transform("std")
    return ((clipped - mean) / spread).where(spread > 0)


def rule_result(universe: pd.DataFrame, zscores: pd.DataFrame, rule: dict) -> pd.DataFrame:
    """One rule applied to every company: the metric, the value compared and its status."""
    if "sectors" in rule:
        value = pd.Series(math.nan, index=universe.index)
        status = universe["sector"].isin(rule["sectors"]).map({True: "pass", False: "fail"})
        metric = "sector"
    else:
        metric = rule["metric"]
        value = zscores[metric] if rule.get("relative") == "sector" else universe[metric]
        inside = pd.Series(True, index=universe.index)
        if "min" in rule:
            inside &= value >= rule["min"]
        if "max" in rule:
            inside &= value <= rule["max"]
        # Comparisons with NaN are False, so an undefined value is caught separately and never passed.
        status = pd.Series("fail", index=universe.index).where(~inside, "pass").where(value.notna(), "undefined")
    return pd.DataFrame({"ticker": universe.index, "rule": rule["name"], "metric": metric,
                         "value": value.to_numpy(dtype="float64"), "status": status.to_numpy()})


def composite_score(zscores: pd.DataFrame, rank: list[dict]) -> pd.Series:
    """Weighted average of the signed sector z-scores; NaN if any of them is undefined."""
    weights = [float(part.get("weight", 1.0)) for part in rank]
    signed = sum(w * (zscores[p["metric"]] if p["better"] == "high" else -zscores[p["metric"]]) for w, p in zip(weights, rank))
    return signed / sum(weights)


def screen(conn: sqlite3.Connection, criteria_path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run the screen a criteria file describes. Returns (ranked, explanation)."""
    criteria = load_criteria(criteria_path)
    universe = snapshot(conn, criteria["as_of"], criteria["currency"])
    rules, rank = criteria.get("rules", []), criteria["rank"]

    # Standing first, on the whole universe, so that no rule can change anyone's z-score.
    relative = [r["metric"] for r in rules if r.get("relative") == "sector"]
    zscores = sector_zscores(universe, sorted(set(relative) | {p["metric"] for p in rank}))

    results = [rule_result(universe, zscores, rule) for rule in rules]
    if results:
        # One block per rule in file order; a stable sort by ticker keeps that order within each company.
        explanation = pd.concat(results, ignore_index=True).sort_values("ticker", kind="stable").reset_index(drop=True)
        passed = pd.concat([r.set_index("ticker")["status"] == "pass" for r in results], axis=1).all(axis=1)
    else:
        explanation = pd.DataFrame({c: pd.Series(dtype="float64" if c == "value" else "object") for c in EXPLANATION_COLUMNS})
        passed = pd.Series(True, index=universe.index)

    shown = list(dict.fromkeys([r["metric"] for r in rules if "metric" in r] + [p["metric"] for p in rank]))
    ranked = universe.loc[passed, ["name", "sector"]].copy()
    ranked["score"] = composite_score(zscores, rank)[passed]
    for metric in shown:
        ranked[metric] = universe.loc[passed, metric]
    ranked = ranked.sort_values(["score", "ticker"], ascending=[False, True], na_position="last")
    return ranked, explanation


# ====================================================================================================
# Part 4: explanations, tests and the analysts' guide
# ====================================================================================================

def _bounds(rule: dict) -> str:
    parts = []
    if "min" in rule:
        parts.append(f"at least {rule['min']:g}")
    if "max" in rule:
        parts.append(f"at most {rule['max']:g}")
    return " and ".join(parts)


def explain(conn: sqlite3.Connection, criteria_path, ticker: str) -> str:
    """The reason a company is in or out of a screen, rule by rule, in plain English."""
    criteria = load_criteria(criteria_path)
    ranked, explanation = screen(conn, criteria_path)
    rows = explanation[explanation["ticker"] == ticker]
    found = conn.execute("SELECT name, sector FROM companies WHERE ticker = ?", (ticker,)).fetchone()
    listed = ticker in ranked.index or len(rows) > 0
    if not listed and found is not None:
        listed = ticker in snapshot(conn, criteria["as_of"], criteria["currency"]).index
    if found is None or not listed:
        raise ValueError(f"{ticker} was not listed on {criteria['as_of']}, so the screen did not consider it")
    name, sector = found
    head = f"{ticker} {name} ({sector}): "
    if ticker in ranked.index:
        score = ranked.loc[ticker, "score"]
        if pd.isna(score):
            head += "included, unscored (a ranking metric is undefined), listed after every scored company"
        else:
            position = list(ranked.index).index(ticker) + 1
            head += f"included, position {position} of {len(ranked)}, score {score:.2f} standard deviations"
    else:
        failed = int((rows["status"] == "fail").sum())
        undefined = int((rows["status"] == "undefined").sum())
        reasons = [f"failed {failed}" if failed else "", f"undefined on {undefined}" if undefined else ""]
        head += f"excluded: {' and '.join(r for r in reasons if r)} of {len(rows)} rules"
    lines = [head]
    for rule, (_, row) in zip(criteria.get("rules", []), rows.iterrows()):
        if "sectors" in rule:
            joined = ", ".join(rule["sectors"])
            detail = f"sector {sector} is {'one' if row['status'] == 'pass' else 'not one'} of {joined}"
        elif row["status"] == "undefined":
            what = "sector z-score" if rule.get("relative") == "sector" else "value"
            detail = (f"{rule['metric']} {what} is undefined (a figure is missing, a denominator is not positive, "
                      "or the sector has too few companies to compare)")
        elif rule.get("relative") == "sector":
            detail = f"{rule['metric']} sector z-score {row['value']:.2f}, needs {_bounds(rule)}"
        elif rule["metric"].endswith("_m"):
            detail = f"{rule['metric']} {criteria['currency']} {row['value']:,.1f} million, needs {_bounds(rule)}"
        else:
            detail = f"{rule['metric']} {row['value']:,.4g}, needs {_bounds(rule)}"
        lines.append(f"  {row['status']:<9}  {rule['name']}: {detail}")
    return "\n".join(lines)


GUIDE = """
# Writing a screen: a guide for analysts

A screen is a TOML file that says what you want, as of which day and in which currency. The engine runs it on
what the firm knew that day: filings count from the day they were published, restatements from the day they
were published, and companies that were listed that day are all there, including those delisted since. The
same file always gives the same answer, so store it with the committee papers.

## The top of the file

- `name`: a title for the screen.
- `description` (optional): what the screen is for, in a sentence.
- `as_of`: the screen date, written as `2024-06-28`, without quotes. There is no default: a screen without a
  date could not be reproduced.
- `currency`: the base currency, `USD`, `GBP`, `EUR` or `ZAR`. Every amount is converted at that day's rates.

## Rules

Each rule is a `[[rules]]` table with a unique `name`, which is what the explanation shows. A company must pass
every rule to be ranked.

- A metric rule names a `metric` and a `min`, a `max` or both. Bounds include their end points.
- Add `relative = "sector"` and the bounds apply to the company's sector z-score: how many standard deviations
  it sits from its sector's average, after the most extreme 5% at each end are pulled in. `max = -0.5` means
  "at least half a standard deviation cheaper than its sector".
- A sector rule lists `sectors`, and passes companies in any of them.

A rule whose value is undefined does not pass: the explanation says "undefined", not "fail", so you can tell a
missing figure from a bad one.

## Ranking

Each `[[rank]]` table names a `metric`, whether `better` is `high` or `low`, and an optional `weight` (default
1). The score is the weighted average of the sector z-scores, signed so that higher is better. A company with
an undefined ranking metric is listed after the scored companies.

## Metrics

Flows are the last four quarters known on the day; balances the latest quarter. Ratios are undefined when the
denominator is missing, zero or negative.

| Metric | Meaning |
|---|---|
| `market_cap_m` | share price times shares, millions of the base currency |
| `revenue_m` | trailing revenue, millions of the base currency |
| `revenue_growth` | trailing revenue against the year before, decimal |
| `ebitda_margin` | EBITDA over revenue (Financials have none) |
| `net_margin` | net income over revenue |
| `roe` | net income over equity |
| `debt_to_equity` | gross debt over equity |
| `net_debt_to_ebitda` | debt less cash, in years of EBITDA |
| `pe` | market capitalisation over net income |
| `pb` | market capitalisation over equity |
| `ev_ebitda` | market capitalisation plus net debt, over EBITDA |
| `fcf_yield` | free cash flow over market capitalisation |
| `dividend_yield` | dividends paid over market capitalisation |

## Reading the output

`explain` gives one company's story: included or excluded, its position, and every rule with the value it was
judged on. A screen is a reading list. A very high yield or a very low multiple is often a price that has
collapsed for a reason the accounts do not yet show.
"""


# ---- tests: each builds a small database with research_fixture and checks one rule of the brief -----------


def screen_file(text: str) -> str:
    """Write a criteria file for a test and return its path."""
    path = Path("test_screen.toml")
    path.write_text(text, encoding="utf-8")
    return str(path)


def one_company_db(**figures):
    """One USD company with four quarters of 2023, published 30 days after each, and a close on 2024-03-28."""
    return fixture_db(
        companies=[company(1, "AAAA")],
        filings=quarters(1, (2023, 1), 4, **figures),
        prices=[price(1, "2024-03-28", 20.0)],
    )


def test_a_filing_is_unknown_until_it_is_published():
    """Mistake 1: a quarter is not known between its end and its publication."""
    conn = one_company_db()
    add_pit_layer(conn)
    before = known_filings(conn, date(2024, 1, 29))   # 2023 Q4 ended 31 December, published 30 January
    on_the_day = known_filings(conn, date(2024, 1, 30))
    assert list(before["fiscal_quarter"]) == [1, 2, 3]
    assert list(on_the_day["fiscal_quarter"]) == [1, 2, 3, 4]


def test_a_restatement_counts_from_its_own_publication_day():
    """Mistake 2: the original figure stands until the day the restatement is published."""
    conn = fixture_db(
        companies=[company(1, "AAAA")],
        filings=quarters(1, (2023, 1), 4) + [filing(1, 2023, 4, "2024-05-01", net_income_m=-6.0)],
        prices=[price(1, "2024-03-28", 20.0)],
    )
    add_pit_layer(conn)
    assert point_in_time(conn, date(2024, 4, 30)).loc["AAAA", "net_income_m"] == pytest.approx(40.0)
    assert point_in_time(conn, date(2024, 5, 1)).loc["AAAA", "net_income_m"] == pytest.approx(24.0)


def test_a_delisted_company_is_in_past_screens_until_its_last_day():
    """Mistake 3: a company delisted later is in the universe of every earlier day."""
    conn = fixture_db(
        companies=[company(1, "AAAA"), company(2, "GONE", delisted_on="2024-06-01")],
        filings=quarters(1, (2023, 1), 4) + quarters(2, (2023, 1), 4),
        prices=[price(1, "2024-03-28", 20.0), price(2, "2024-03-28", 5.0)],
    )
    add_pit_layer(conn)
    assert "GONE" in point_in_time(conn, date(2024, 5, 31)).index
    assert "GONE" not in point_in_time(conn, date(2024, 6, 1)).index


def test_negative_equity_and_losses_leave_ratios_undefined():
    """Mistake 4: no ratio over a negative denominator; a negative numerator is fine."""
    conn = one_company_db(total_equity_m=-50.0, net_income_m=-5.0)
    add_pit_layer(conn)
    row = snapshot(conn, date(2024, 4, 1), "USD").loc["AAAA"]
    for metric in ("pe", "pb", "roe", "debt_to_equity"):
        assert math.isnan(row[metric]), metric
    assert row["net_margin"] == pytest.approx(-20.0 / 400.0)    # a negative numerator is a real value


def test_a_missing_figure_leaves_the_trailing_sum_undefined():
    """Mistake 5: one unreported quarter makes the trailing sum unknown, not smaller."""
    filings = quarters(1, (2023, 1), 4)
    filings[1]["free_cash_flow_m"] = None
    conn = fixture_db(companies=[company(1, "AAAA")], filings=filings, prices=[price(1, "2024-03-28", 20.0)])
    add_pit_layer(conn)
    row = point_in_time(conn, date(2024, 4, 1)).loc["AAAA"]
    assert math.isnan(row["free_cash_flow_m"])
    assert row["revenue_m"] == pytest.approx(400.0)


def test_a_trailing_year_needs_four_consecutive_quarters():
    """A quarter never filed leaves a hole in the year: the four latest on file are not a year."""
    filings = [f for f in quarters(1, (2022, 4), 6) if f["fiscal_quarter"] != 2]   # 2023 Q2 never filed
    conn = fixture_db(companies=[company(1, "AAAA")], filings=filings, prices=[price(1, "2024-03-28", 20.0)])
    add_pit_layer(conn)
    assert math.isnan(point_in_time(conn, date(2024, 4, 1)).loc["AAAA", "revenue_m"])


def test_amounts_are_converted_with_dollars_per_unit():
    """Mistake 6: multiply by the source currency's rate, divide by the base's, on the last day on or before."""
    conn = fixture_db(
        companies=[company(1, "GBPC", listing_currency="GBP"), company(2, "USDC")],
        filings=quarters(1, (2023, 1), 4) + quarters(2, (2023, 1), 4),
        prices=[price(1, "2024-03-28", 20.0), price(2, "2024-03-28", 20.0)],
        rates=[rate("2024-03-28", "GBP", 1.25)],
    )
    add_pit_layer(conn)
    in_dollars = snapshot(conn, date(2024, 3, 30), "USD")      # a Saturday: Thursday's rate applies
    in_sterling = snapshot(conn, date(2024, 3, 30), "GBP")
    assert in_dollars.loc["GBPC", "revenue_m"] == pytest.approx(400.0 * 1.25)
    assert in_sterling.loc["USDC", "revenue_m"] == pytest.approx(400.0 / 1.25)
    assert in_dollars.loc["GBPC", "pe"] == pytest.approx(in_sterling.loc["GBPC", "pe"])


def test_an_undefined_value_fails_its_rule_and_is_not_ranked():
    """Mistake 7: a loss-maker has no P/E, so a P/E rule is undefined for it and it is not ranked."""
    conn = fixture_db(
        companies=[company(1, "GAIN"), company(2, "LOSS")],
        filings=quarters(1, (2023, 1), 4) + quarters(2, (2023, 1), 4, net_income_m=-3.0),
        prices=[price(1, "2024-03-28", 20.0), price(2, "2024-03-28", 20.0)],
    )
    add_pit_layer(conn)
    path = screen_file('name = "t"\nas_of = 2024-04-01\ncurrency = "USD"\n'
                       '[[rules]]\nname = "cheap"\nmetric = "pe"\nmax = 50\n'
                       '[[rank]]\nmetric = "roe"\nbetter = "high"\n')
    ranked, explanation = screen(conn, path)
    assert list(ranked.index) == ["GAIN"]
    status = explanation.set_index("ticker").loc["LOSS", "status"]
    assert status == "undefined"


def test_sector_z_scores_are_measured_within_each_sector():
    """Each sector's z-scores average zero: companies are compared with their own sector."""
    tickers = ["TEC1", "TEC2", "TEC3", "UTL1", "UTL2", "UTL3"]
    sectors = ["Technology"] * 3 + ["Utilities"] * 3
    closes = [30.0, 40.0, 50.0, 6.0, 8.0, 10.0]                 # P/Es 15, 20, 25 and 3, 4, 5
    conn = fixture_db(
        companies=[company(k, t, sector=s) for k, (t, s) in enumerate(zip(tickers, sectors), start=1)],
        filings=[f for k in range(1, 7) for f in quarters(k, (2023, 1), 4, net_income_m=5.0)],
        prices=[price(k, "2024-03-28", c) for k, c in enumerate(closes, start=1)],
    )
    add_pit_layer(conn)
    path = screen_file('name = "t"\nas_of = 2024-04-01\ncurrency = "USD"\n'
                       '[[rules]]\nname = "z"\nmetric = "pe"\nrelative = "sector"\nmin = -10\nmax = 10\n'
                       '[[rank]]\nmetric = "pe"\nbetter = "low"\n')
    _, explanation = screen(conn, path)
    zscores = explanation.set_index("ticker")["value"]
    assert zscores[["TEC1", "TEC2", "TEC3"]].sum() == pytest.approx(0.0, abs=1e-9)
    assert zscores[["UTL1", "UTL2", "UTL3"]].sum() == pytest.approx(0.0, abs=1e-9)


def test_a_criteria_file_with_an_unknown_metric_is_refused():
    """A misspelt metric is an error, not a rule that silently does nothing."""
    path = screen_file('name = "t"\nas_of = 2024-04-01\ncurrency = "USD"\n[[rank]]\nmetric = "p_e"\nbetter = "low"\n')
    with pytest.raises(ValueError):
        load_criteria(path)

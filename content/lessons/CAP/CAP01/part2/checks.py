import inspect
import math
import os
import re
import shutil
import sqlite3
import time
import tomllib
from datetime import date, timedelta

import numpy as np
import pandas as pd
from qcheck import CheckFailed, check, expect, short

# ---- an independent reference engine: plain Python over rows, no pandas arithmetic ------------------
# Written separately from the player-facing solution, so that the two cross-check each other.
# `fault` switches on one deliberate mistake, for assessing the player's tests.



FLOWS = ["revenue_m", "ebitda_m", "net_income_m", "free_cash_flow_m", "dividends_m"]
BALANCES = ["total_equity_m", "total_debt_m", "cash_m", "shares_m"]
FIGURES = FLOWS + BALANCES
METRICS = [
    "market_cap_m", "revenue_m", "revenue_growth", "ebitda_margin", "net_margin", "roe", "debt_to_equity",
    "net_debt_to_ebitda", "pe", "pb", "ev_ebitda", "fcf_yield", "dividend_yield",
]
PIT_COLUMNS = [
    "company_id", "name", "sector", "listing_currency", "reporting_currency", "price_date", "close", "period_end",
    "revenue_m", "ebitda_m", "net_income_m", "free_cash_flow_m", "dividends_m", "revenue_prior_m",
    "total_equity_m", "total_debt_m", "cash_m", "shares_m",
]
KNOWN_COLUMNS = ["company_id", "fiscal_year", "fiscal_quarter", "period_end", "published_on", *FIGURES]
CURRENCY_SET = {"USD", "GBP", "EUR", "ZAR"}
SECTOR_SET = {
    "Consumer Discretionary", "Consumer Staples", "Energy", "Financials", "Healthcare",
    "Industrials", "Materials", "Real Estate", "Technology", "Utilities",
}
NAN = float("nan")


def _nan(value):
    return value is None or (isinstance(value, float) and math.isnan(value))


def _day(as_of):
    return as_of.isoformat() if hasattr(as_of, "isoformat") else str(as_of)


def _rows(conn, sql, params=()):
    cursor = conn.execute(sql, params)
    names = [d[0] for d in cursor.description]
    return [dict(zip(names, row)) for row in cursor.fetchall()]


def ref_add_pit_layer(conn, fault=None):
    conn.execute(
        """
        CREATE VIEW IF NOT EXISTS filing_versions AS
        SELECT f.*, f.published_on AS known_from,
               (SELECT MIN(g.published_on) FROM filings AS g
                 WHERE g.company_id = f.company_id AND g.fiscal_year = f.fiscal_year
                   AND g.fiscal_quarter = f.fiscal_quarter AND g.published_on > f.published_on) AS known_to
        FROM filings AS f
        """
    )
    conn.commit()


def _versions(conn, as_of, fault=None):
    """{(company_id, year, quarter): row} of the version known on as_of."""
    day = _day(as_of)
    chosen = {}
    first_seen = {}
    for row in _rows(conn, "SELECT * FROM filings"):
        key = (row["company_id"], row["fiscal_year"], row["fiscal_quarter"])
        if fault == "lookahead":
            visible = row["period_end"] <= day  # the quarter has ended, so it is "known": the classic mistake
        else:
            visible = row["published_on"] <= day
        if fault == "restated_early":
            if row["published_on"] <= day:
                first_seen[key] = True
            visible = True  # every version is a candidate; the quarter must still have been published
        if not visible:
            continue
        held = chosen.get(key)
        if held is None or row["published_on"] > held["published_on"]:
            chosen[key] = row
    if fault == "restated_early":
        chosen = {key: row for key, row in chosen.items() if key in first_seen}
    return chosen


def ref_known_filings(conn, as_of, fault=None):
    chosen = _versions(conn, as_of, fault)
    records = []
    for key in sorted(chosen):
        row = chosen[key]
        record = {c: row[c] for c in KNOWN_COLUMNS}
        for c in FIGURES:
            record[c] = NAN if row[c] is None else float(row[c])
        records.append(record)
    frame = pd.DataFrame(records, columns=KNOWN_COLUMNS)
    for c in ["company_id", "fiscal_year", "fiscal_quarter"]:
        frame[c] = frame[c].astype("int64")
    for c in ["period_end", "published_on"]:
        frame[c] = pd.to_datetime(frame[c])
    for c in FIGURES:
        frame[c] = frame[c].astype("float64")
    return frame


def _listed(company, day):
    return company["listed_on"] <= day and (company["delisted_on"] is None or day < company["delisted_on"])


def _pit_records(conn, as_of, fault=None):
    day = _day(as_of)
    companies = sorted(_rows(conn, "SELECT * FROM companies"), key=lambda c: c["ticker"])
    universe = [c for c in companies if _listed(c, day)]
    if fault == "survivorship":
        universe = [c for c in universe if c["delisted_on"] is None]
    last_close = {}
    for row in _rows(conn, "SELECT company_id, date, close FROM prices WHERE date <= ?", (day,)):
        held = last_close.get(row["company_id"])
        if held is None or row["date"] > held[0]:
            last_close[row["company_id"]] = (row["date"], float(row["close"]))
    chosen = _versions(conn, as_of, fault)
    by_company = {}
    for (cid, year, quarter), row in chosen.items():
        by_company.setdefault(cid, {})[year * 4 + quarter - 1] = row

    def figure(row, column):
        if row is None:
            return 0.0 if fault == "missing_as_zero" else None
        value = row[column]
        if value is None and fault == "missing_as_zero":
            return 0.0
        return value

    records = []
    for c in universe:
        quarters = by_company.get(c["company_id"], {})
        record = {"ticker": c["ticker"], **{k: c[k] for k in ["company_id", "name", "sector", "listing_currency", "reporting_currency"]}}
        price = last_close.get(c["company_id"])
        record["price_date"] = price[0] if price else None
        record["close"] = price[1] if price else NAN
        if quarters:
            latest = max(quarters)
            record["period_end"] = quarters[latest]["period_end"]
            if fault == "gaps_ignored":
                ordered = sorted(quarters)
                recent = [quarters[q] for q in ordered[-4:]] if len(ordered) >= 4 else None
                earlier = [quarters[q] for q in ordered[-8:-4]] if len(ordered) >= 8 else None
            else:
                recent = [quarters.get(latest - k) for k in range(4)]
                earlier = [quarters.get(latest - k) for k in range(4, 8)]

            def total(rows, column):
                if rows is None:
                    return NAN
                values = [figure(r, column) for r in rows]
                return NAN if any(v is None for v in values) else float(sum(values))

            for column in FLOWS:
                record[column] = total(recent, column)
            record["revenue_prior_m"] = total(earlier, "revenue_m")
            for column in BALANCES:
                value = figure(quarters[latest], column)
                record[column] = NAN if value is None else float(value)
        else:
            record["period_end"] = None
            for column in [*FLOWS, "revenue_prior_m", *BALANCES]:
                record[column] = 0.0 if fault == "missing_as_zero" else NAN
        records.append(record)
    return records


def ref_point_in_time(conn, as_of, fault=None):
    records = _pit_records(conn, as_of, fault)
    frame = pd.DataFrame(records, columns=["ticker", *PIT_COLUMNS]).set_index("ticker")
    frame["company_id"] = frame["company_id"].astype("int64")
    for c in ["price_date", "period_end"]:
        frame[c] = pd.to_datetime(frame[c])
    for c in ["close", *FLOWS, "revenue_prior_m", *BALANCES]:
        frame[c] = frame[c].astype("float64")
    return frame


def _usd_per_unit(conn, day, fault=None):
    rates = {"USD": 1.0}
    for currency in ["EUR", "GBP", "ZAR"]:
        found = conn.execute(
            "SELECT usd_per_unit FROM fx_rates WHERE currency = ? AND date <= ? ORDER BY date DESC LIMIT 1", (currency, day)
        ).fetchone()
        rates[currency] = float(found[0]) if found else NAN
    if fault == "fx_inverted":
        rates = {k: (1.0 / v if v else NAN) for k, v in rates.items()}
    return rates


def _ratio(top, bottom, fault=None):
    if _nan(top) or _nan(bottom):
        return NAN
    if fault == "negative_denominator":
        return NAN if bottom == 0 else top / bottom
    return top / bottom if bottom > 0 else NAN


def _snapshot_records(conn, as_of, currency, fault=None):
    if currency not in CURRENCY_SET:
        raise ValueError(f"unknown currency {currency!r}")
    day = _day(as_of)
    rates = _usd_per_unit(conn, day, fault)
    out = []
    for r in _pit_records(conn, as_of, fault):
        to_base = rates[r["reporting_currency"]] / rates[currency]
        listing_to_base = rates[r["listing_currency"]] / rates[currency]
        m = {k: (NAN if _nan(r[k]) else r[k] * to_base) for k in [*FLOWS, "revenue_prior_m", "total_equity_m", "total_debt_m", "cash_m"]}
        cap = NAN if (_nan(r["close"]) or _nan(r["shares_m"])) else r["close"] * r["shares_m"] * listing_to_base
        net_debt = NAN if (_nan(m["total_debt_m"]) or _nan(m["cash_m"])) else m["total_debt_m"] - m["cash_m"]
        growth = _ratio(m["revenue_m"], m["revenue_prior_m"], fault)
        row = {
            "ticker": r["ticker"], "name": r["name"], "sector": r["sector"],
            "market_cap_m": cap,
            "revenue_m": m["revenue_m"],
            "revenue_growth": growth - 1 if not _nan(growth) else NAN,
            "ebitda_margin": _ratio(m["ebitda_m"], m["revenue_m"], fault),
            "net_margin": _ratio(m["net_income_m"], m["revenue_m"], fault),
            "roe": _ratio(m["net_income_m"], m["total_equity_m"], fault),
            "debt_to_equity": _ratio(m["total_debt_m"], m["total_equity_m"], fault),
            "net_debt_to_ebitda": _ratio(net_debt, m["ebitda_m"], fault),
            "pe": _ratio(cap, m["net_income_m"], fault),
            "pb": _ratio(cap, m["total_equity_m"], fault),
            "ev_ebitda": _ratio(NAN if _nan(cap) or _nan(net_debt) else cap + net_debt, m["ebitda_m"], fault),
            "fcf_yield": _ratio(m["free_cash_flow_m"], cap, fault),
            "dividend_yield": _ratio(m["dividends_m"], cap, fault),
        }
        out.append(row)
    return out


def ref_snapshot(conn, as_of, currency="USD", fault=None):
    records = _snapshot_records(conn, as_of, currency, fault)
    frame = pd.DataFrame(records, columns=["ticker", "name", "sector", *METRICS]).set_index("ticker")
    for c in METRICS:
        frame[c] = frame[c].astype("float64")
    return frame


def ref_load_criteria(path, fault=None):
    with open(path, "rb") as handle:
        try:
            data = tomllib.load(handle)
        except tomllib.TOMLDecodeError as exc:
            raise ValueError(f"not valid TOML: {exc}") from None

    def fail(message):
        raise ValueError(message)

    def number(x):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)

    extra = set(data) - {"name", "description", "as_of", "currency", "rules", "rank"}
    if extra:
        fail(f"unknown key {sorted(extra)[0]!r}")
    if not isinstance(data.get("name"), str) or not data["name"].strip():
        fail("name is required")
    if "description" in data and not isinstance(data["description"], str):
        fail("description must be text")
    if type(data.get("as_of")) is not date:
        fail("as_of must be a TOML date")
    if not isinstance(data.get("currency"), str) or data["currency"] not in CURRENCY_SET:
        fail("unknown currency")
    seen = set()
    rules = data.get("rules", [])
    if not isinstance(rules, list):
        fail("rules must be an array of tables")
    for rule in rules:
        if not isinstance(rule, dict) or not isinstance(rule.get("name"), str) or not rule["name"].strip():
            fail("rule without a name")
        if rule["name"] in seen:
            fail("duplicate rule name")
        seen.add(rule["name"])
        if "sectors" in rule:
            if set(rule) - {"name", "sectors"}:
                fail("unknown key in a sector rule")
            sectors = rule["sectors"]
            if not isinstance(sectors, list) or not sectors or not all(isinstance(x, str) and x in SECTOR_SET for x in sectors):
                fail("bad sectors")
            continue
        if set(rule) - {"name", "metric", "min", "max", "relative"}:
            fail("unknown key in a rule")
        if rule.get("metric") not in METRICS:
            fail("unknown metric")
        if "min" not in rule and "max" not in rule:
            fail("no bound")
        if any(b in rule and not number(rule[b]) for b in ("min", "max")):
            fail("bound not a number")
        if "min" in rule and "max" in rule and rule["min"] > rule["max"]:
            fail("min above max")
        if "relative" in rule and rule["relative"] != "sector":
            fail("bad relative")
    rank = data.get("rank")
    if not isinstance(rank, list) or not rank:
        fail("rank required")
    for part in rank:
        if not isinstance(part, dict) or set(part) - {"metric", "better", "weight"}:
            fail("unknown key in rank")
        if part.get("metric") not in METRICS:
            fail("unknown rank metric")
        if part.get("better") not in ("high", "low"):
            fail("better must be high or low")
        if "weight" in part and not (number(part["weight"]) and part["weight"] > 0):
            fail("weight must be positive")
    return data


def _quantile(values, q):
    ordered = sorted(values)
    position = q * (len(ordered) - 1)
    low = math.floor(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def ref_zscores(records, metric, fault=None, limits=(0.05, 0.95)):
    """{ticker: z or nan}: winsorised across all records, standardised within each sector."""
    defined = [r[metric] for r in records if not _nan(r[metric])]
    if not defined:
        return {r["ticker"]: NAN for r in records}
    low, high = _quantile(defined, limits[0]), _quantile(defined, limits[1])
    clipped = {r["ticker"]: min(max(r[metric], low), high) for r in records if not _nan(r[metric])}
    groups = {}
    for r in records:
        if r["ticker"] in clipped:
            group = "all" if fault == "universe_zscores" else r["sector"]
            groups.setdefault(group, []).append(clipped[r["ticker"]])
    stats = {}
    for group, values in groups.items():
        if len(values) < 2:
            stats[group] = None
            continue
        if max(values) == min(values):  # no spread; a computed sd would be rounding error, not zero
            stats[group] = None
            continue
        mean = sum(values) / len(values)
        sd = math.sqrt(sum((v - mean) ** 2 for v in values) / (len(values) - 1))
        stats[group] = (mean, sd) if sd > 0 else None
    out = {}
    for r in records:
        group = "all" if fault == "universe_zscores" else r["sector"]
        if r["ticker"] not in clipped or stats.get(group) is None:
            out[r["ticker"]] = NAN
        else:
            mean, sd = stats[group]
            out[r["ticker"]] = (clipped[r["ticker"]] - mean) / sd
    return out


def ref_screen(conn, criteria_path, fault=None):
    criteria = ref_load_criteria(criteria_path)
    records = _snapshot_records(conn, criteria["as_of"], criteria["currency"], fault)
    rules = criteria.get("rules", [])
    rank = criteria["rank"]
    needed = {r["metric"] for r in rules if r.get("relative") == "sector"} | {p["metric"] for p in rank}
    z = {metric: ref_zscores(records, metric, fault) for metric in needed}
    explanation, passed = [], {}
    for r in records:
        ok = True
        for rule in rules:
            if "sectors" in rule:
                metric, value = "sector", NAN
                status = "pass" if r["sector"] in rule["sectors"] else "fail"
            else:
                metric = rule["metric"]
                value = z[metric][r["ticker"]] if rule.get("relative") == "sector" else r[metric]
                if _nan(value):
                    status = "pass" if fault == "undefined_passes" else "undefined"
                elif ("min" in rule and value < rule["min"]) or ("max" in rule and value > rule["max"]):
                    status = "fail"
                else:
                    status = "pass"
            ok = ok and status == "pass"
            explanation.append({"ticker": r["ticker"], "rule": rule["name"], "metric": metric,
                                "value": NAN if _nan(value) else float(value), "status": status})
        passed[r["ticker"]] = ok
    total_weight = sum(float(p.get("weight", 1.0)) for p in rank)
    shown = []
    for name in [r["metric"] for r in rules if "metric" in r] + [p["metric"] for p in rank]:
        if name not in shown:
            shown.append(name)
    scored, unscored = [], []
    for r in records:
        if not passed[r["ticker"]]:
            continue
        parts = [z[p["metric"]][r["ticker"]] for p in rank]
        if any(_nan(v) for v in parts):
            score = NAN
        else:
            score = sum(float(p.get("weight", 1.0)) * (v if p["better"] == "high" else -v) for p, v in zip(rank, parts)) / total_weight
        row = {"ticker": r["ticker"], "name": r["name"], "sector": r["sector"], "score": score, **{m: r[m] for m in shown}}
        (unscored if _nan(score) else scored).append(row)
    scored.sort(key=lambda row: row["ticker"])
    scored.sort(key=lambda row: row["score"], reverse=True)
    unscored.sort(key=lambda row: row["ticker"])
    ranked = pd.DataFrame(scored + unscored, columns=["ticker", "name", "sector", "score", *shown]).set_index("ticker")
    for c in ["score", *shown]:
        ranked[c] = ranked[c].astype("float64")
    expl = pd.DataFrame(explanation, columns=["ticker", "rule", "metric", "value", "status"])
    expl["value"] = expl["value"].astype("float64")
    return ranked, expl


# ---- helpers shared by the checks -----------------------------------------------------------------


SOURCE_DB = "screening.db"
_STATE = {}


def research_copy(s, name="check_research.db", layer=True):
    """A private copy of screening.db with the player's point-in-time layer added (once per run)."""
    key = (name, layer)
    if key not in _STATE:
        if os.path.exists(name):
            os.remove(name)
        shutil.copyfile(SOURCE_DB, name)
        conn = sqlite3.connect(name)
        if layer:
            s.call("add_pit_layer", conn)
        _STATE[key] = conn
    return _STATE[key]


def ticker_of(conn, company_id):
    found = conn.execute("SELECT ticker FROM companies WHERE company_id = ?", (int(company_id),)).fetchone()
    return found[0] if found else f"company {company_id}"


def _kind(series):
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime64"
    if pd.api.types.is_bool_dtype(series):
        return "bool"
    if pd.api.types.is_integer_dtype(series):
        return "int64"
    if pd.api.types.is_float_dtype(series):
        return "float64"
    return "text"


def _show(value):
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "NaN"
    if value is pd.NaT or (isinstance(value, (pd.Timestamp, np.datetime64)) and pd.isna(value)):
        return "NaT"
    if isinstance(value, (pd.Timestamp, np.datetime64)):
        return str(pd.Timestamp(value).date())
    if isinstance(value, (float, np.floating)):
        return repr(round(float(value), 10))
    return repr(value.item() if hasattr(value, "item") else value)


def check_frame(actual, expected, what, *, label=None, index_name=None, rtol=1e-9, atol=1e-9, columns_only=None):
    """Compare a player's DataFrame with the reference: type, columns, index, dtypes, then every value.

    `label(position)` names a row for messages. Floats agree to a relative 1e-9 (sums in another order
    differ in the last digits); NaN must meet NaN.
    """
    if not isinstance(actual, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a pandas DataFrame, but it returned {short(actual)} ({type(actual).__name__}).")
    wanted = list(expected.columns)
    if list(actual.columns) != wanted:
        missing = [c for c in wanted if c not in actual.columns]
        extra = [c for c in actual.columns if c not in wanted]
        detail = (f" Missing: {missing}." if missing else "") + (f" Not in the specification: {extra}." if extra else "")
        if not missing and not extra:
            detail = " The columns are right but in the wrong order."
        raise CheckFailed(f"`{what}` should have exactly the columns {wanted}, in that order.{detail}")
    if index_name is not None:
        if actual.index.name != index_name:
            raise CheckFailed(f"`{what}` should be indexed by `{index_name}` (index name {index_name!r}); its index is named {actual.index.name!r}.")
        got, need = list(actual.index), list(expected.index)
        if got != need:
            extra = sorted(set(got) - set(need))
            lost = sorted(set(need) - set(got))
            if extra or lost or len(got) != len(need):
                detail = ""
                if lost:
                    detail += f" It leaves out {len(lost)}, for example {short(lost[:5])}."
                if extra:
                    detail += f" It includes {len(extra)} that should not be there, for example {short(extra[:5])}."
                if not extra and not lost:
                    detail = " Some appear more than once."
                raise CheckFailed(f"`{what}` should have {len(need)} rows, one per {index_name}; it has {len(got)}.{detail}")
            raise CheckFailed(f"`{what}` has the right rows in the wrong order: sort the index A to Z.")
    elif len(actual) != len(expected):
        raise CheckFailed(f"`{what}` should have {len(expected)} rows; it has {len(actual)}.")
    for column in wanted if len(expected) else []:  # an empty column's dtype is vacuous: not assessed
        need, got = _kind(expected[column]), _kind(actual[column])
        if need != got and not (need == "text" and got == "text"):
            raise CheckFailed(f"Column `{column}` of `{what}` should be {need}; it is {actual[column].dtype}.")
    names = list(actual.index) if index_name is not None else None
    for column in (columns_only or wanted):
        a, e = actual[column], expected[column]
        kind = _kind(e)
        if kind == "float64":
            av, ev = a.to_numpy(dtype="float64"), e.to_numpy(dtype="float64")
            bad = ~np.isclose(av, ev, rtol=rtol, atol=atol, equal_nan=True)
        elif kind == "datetime64":
            av, ev = a.to_numpy(dtype="datetime64[ns]"), e.to_numpy(dtype="datetime64[ns]")
            bad = ~((av == ev) | (np.isnat(av) & np.isnat(ev)))
        else:
            av, ev = a.to_numpy(dtype=object), e.to_numpy(dtype=object)
            bad = np.array([not (x == y) for x, y in zip(av, ev)], dtype=bool)
        if bad.any():
            position = int(np.argmax(bad))
            row = names[position] if names is not None else (label(position) if label else f"row {position}")
            count = int(bad.sum())
            raise CheckFailed(
                f"`{what}`, {row}, column `{column}`: expected {_show(ev[position])}, got {_show(av[position])}"
                + (f" ({count} rows differ in this column)." if count > 1 else ".")
            )


def known_label(frame, conn):
    def label(position):
        row = frame.iloc[position]
        return f"{ticker_of(conn, row['company_id'])} {int(row['fiscal_year'])} Q{int(row['fiscal_quarter'])}"
    return label


# ---- part 2 ---------------------------------------------------------------------------------------

RATIO_RULES = {
    "revenue_growth": "revenue_prior_m", "ebitda_margin": "revenue_m", "net_margin": "revenue_m",
    "roe": "total_equity_m", "debt_to_equity": "total_equity_m", "net_debt_to_ebitda": "ebitda_m",
    "pe": "net_income_m", "pb": "total_equity_m", "ev_ebitda": "ebitda_m",
}


def snap_of(s, conn, day, currency="USD", what=None):
    what = what or f"snapshot(conn, date({day.year}, {day.month}, {day.day}), {currency!r})"
    result = s.call("snapshot", conn, day, currency)
    check_frame(result, ref_snapshot(conn, day, currency), what, index_name="ticker", rtol=1e-9, atol=1e-12)
    return result


def invented_money():
    """Nine companies built so that each currency rule and each undefined ratio shows on its own."""
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        """
        CREATE TABLE companies (company_id INTEGER PRIMARY KEY, ticker TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
            sector TEXT NOT NULL, listing_currency TEXT NOT NULL, reporting_currency TEXT NOT NULL,
            listed_on TEXT NOT NULL, delisted_on TEXT);
        CREATE TABLE filings (filing_id INTEGER PRIMARY KEY, company_id INTEGER NOT NULL, fiscal_year INTEGER NOT NULL,
            fiscal_quarter INTEGER NOT NULL, period_end TEXT NOT NULL, published_on TEXT NOT NULL, revenue_m REAL,
            ebitda_m REAL, net_income_m REAL, free_cash_flow_m REAL, dividends_m REAL, total_equity_m REAL,
            total_debt_m REAL, cash_m REAL, shares_m REAL, UNIQUE (company_id, fiscal_year, fiscal_quarter, published_on));
        CREATE TABLE prices (company_id INTEGER NOT NULL, date TEXT NOT NULL, close REAL NOT NULL, PRIMARY KEY (company_id, date));
        CREATE TABLE fx_rates (date TEXT NOT NULL, currency TEXT NOT NULL, usd_per_unit REAL NOT NULL, PRIMARY KEY (date, currency));
        """
    )
    companies = [
        # id, ticker, sector, listing, reporting, figures per quarter (revenue, ebitda, net, fcf, dividends, equity, debt, cash, shares), close
        (21, "PLAN", "Industrials", "USD", "USD", (100, 20, 10, 8, 2, 200, 50, 30, 10), 25.0),
        (22, "XCUR", "Materials", "GBP", "USD", (300, 90, 40, 30, 10, 900, 200, 50, 100), 5.0),
        (23, "NEGE", "Consumer Discretionary", "EUR", "EUR", (80, 12, 3, 2, 0, -50, 400, 10, 20), 4.0),
        (24, "ZERO", "Utilities", "ZAR", "ZAR", (500, None, 30, 20, 15, 0, 900, 40, 60), 90.0),
        (25, "BANK", "Financials", "USD", "USD", (150, None, 35, 30, 12, 1200, 3000, 400, 80), 18.0),
        (26, "NOREV", "Healthcare", "GBP", "GBP", (0, -30, -32, -35, 0, 400, 0, 300, 50), 2.5),
        (27, "LOSS", "Technology", "EUR", "EUR", (60, 6, -9, -12, 0, 150, 20, 45, 30), 7.0),
        (28, "NOPX", "Energy", "USD", "USD", (210, 70, 25, 20, 5, 600, 150, 60, 40), None),
        (29, "CASH", "Technology", "USD", "USD", (90, 25, 15, 14, 0, 700, 0, 650, 25), 4.0),
    ]
    conn.executemany(
        "INSERT INTO companies VALUES (?, ?, ?, ?, ?, ?, '2001-02-01', NULL)",
        [(c[0], c[1], f"{c[1].title()} Holdings", c[2], c[3], c[4]) for c in companies],
    )
    ends = {1: "03-31", 2: "06-30", 3: "09-30", 4: "12-31"}
    lag = {1: "05-10", 2: "08-09", 3: "11-08", 4: "02-20"}
    quarters = [(2022, 3), (2022, 4), (2023, 1), (2023, 2), (2023, 3), (2023, 4), (2024, 1), (2024, 2)]
    rows = []
    for cid, _, sector, _, _, figures, _ in companies:
        for k, (year, quarter) in enumerate(quarters):
            revenue, ebitda, net, fcf, dividends, equity, debt, cash, shares = figures
            grow = 1.0 + 0.02 * k
            if cid == 24:
                ebitda, grow = (5.0 if k % 2 else -5.0), 1.0   # a trailing EBITDA of exactly zero
            rows.append((cid, year, quarter, f"{year}-{ends[quarter]}", f"{year + (quarter == 4)}-{lag[quarter]}",
                         revenue * grow, None if ebitda is None else ebitda * grow, net * grow, fcf, dividends,
                         equity, debt, cash, shares))
    rows.sort(key=lambda r: (r[4], r[0], r[1], r[2]))
    conn.executemany("INSERT INTO filings VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", [(n, *r) for n, r in enumerate(rows, start=1)])
    prices = [(c[0], "2024-07-31", c[6]) for c in companies if c[6] is not None]
    prices += [(c[0], "2024-08-19", c[6] * 3) for c in companies if c[6] is not None]   # after the day: ignored
    conn.executemany("INSERT INTO prices VALUES (?, ?, ?)", prices)
    rates = [("2024-07-31", "EUR", 1.08), ("2024-07-31", "GBP", 1.29), ("2024-07-31", "ZAR", 0.054),
             ("2024-08-16", "EUR", 1.10), ("2024-08-16", "GBP", 1.28), ("2024-08-16", "ZAR", 0.055),
             ("2024-08-19", "EUR", 1.50), ("2024-08-19", "GBP", 2.00), ("2024-08-19", "ZAR", 0.100)]
    conn.executemany("INSERT INTO fx_rates VALUES (?, ?, ?)", rates)
    conn.commit()
    return conn


# ---- checks -----------------------------------------------------------------------------------------


@check(
    "snapshot on 28 June 2024 in US dollars: thirteen metrics for every listed company",
    concept="val.pe",
    feedback="Start from `point_in_time`. Convert every amount into the base currency at the rate of the "
    "screen date, compute market capitalisation from the close and the latest share count, then each metric "
    "exactly as the table in the brief defines it. Columns, order and dtypes are in the brief.",
)
def snapshot_usd(s):
    conn = research_copy(s)
    snap_of(s, conn, date(2024, 6, 28), "USD")


@check(
    "The same day in sterling and in rand: amounts convert, ratios do not move",
    concept="fin.fx_quotes",
    feedback="`usd_per_unit` is US dollars per unit, so an amount in currency c is worth amount x u(c) / u(base) "
    "in the base currency, with u(USD) = 1, at the last rate on or before the day. Dividing where you should "
    "multiply inverts every conversion.",
)
def other_currencies(s):
    conn = research_copy(s)
    usd = ref_snapshot(conn, date(2024, 6, 28), "USD")
    for currency in ("GBP", "ZAR"):
        result = snap_of(s, conn, date(2024, 6, 28), currency)
        moved = (result["roe"] - usd["roe"]).abs().max()
        expect.true(not (moved > 1e-9), f"ROE should be the same in any base currency; in {currency} it moved by up to {moved:.3g}.")


@check(
    "A company listed in one currency and reporting in another: price and accounts meet in one currency",
    category="edge",
    concept="fin.fx_quotes",
    feedback="Market capitalisation is in the listing currency (the close) and earnings in the reporting "
    "currency (the filings). Convert each from its own currency before dividing; converting both from the same "
    "one gives a P/E that is off by the exchange rate.",
)
def mixed_currency_company(s):
    conn = research_copy(s)
    day = date(2024, 6, 28)
    result = s.call("snapshot", conn, day, "EUR")
    expect.true(isinstance(result, pd.DataFrame) and "ABMI" in result.index, "`snapshot(conn, date(2024, 6, 28), 'EUR')` should include Abbotsley Mining (ABMI).")
    wanted = ref_snapshot(conn, day, "EUR").loc["ABMI"]
    for column in ("market_cap_m", "pe", "pb", "fcf_yield"):
        expect.close(float(result.loc["ABMI", column]), float(wanted[column]), rel=1e-9,
                     what=f"Abbotsley Mining (listed in GBP, reporting in USD) `{column}` in euros on 2024-06-28")


@check(
    "Zero and negative denominators give undefined ratios, never a number and never an infinity",
    category="edge",
    concept="val.multiple_pitfalls",
    feedback="Every ratio is undefined (NaN) when its denominator is missing, zero or negative: a loss-maker has "
    "no P/E, negative equity gives no P/B, ROE or debt-to-equity, no positive EBITDA gives no EV/EBITDA or net "
    "debt to EBITDA, and no revenue gives no margin. Dividing first and filtering infinities afterwards misses "
    "the negative denominators.",
)
def negative_denominators(s):
    conn = research_copy(s)
    day = date(2025, 12, 31)
    result = s.call("snapshot", conn, day, "USD")
    expect.true(isinstance(result, pd.DataFrame), "`snapshot` should return a DataFrame.")
    pit = ref_point_in_time(conn, day)
    values = result.reindex(columns=METRICS).to_numpy(dtype=float)
    expect.true(not np.isinf(values).any(), "The snapshot contains an infinity. A zero denominator makes a ratio undefined (NaN).")
    for metric, denominator in RATIO_RULES.items():
        bad = pit.index[(pit[denominator] <= 0).to_numpy()]
        shown = result.loc[bad, metric] if len(bad) else pd.Series(dtype=float)
        defined = shown[shown.notna()]
        if len(defined):
            ticker = defined.index[0]
            raise CheckFailed(
                f"{ticker}'s `{denominator.replace('_m', '')}` is {pit.loc[ticker, denominator]:.2f} on 2025-12-31, which is not "
                f"positive, so its `{metric}` is undefined; your snapshot gives {defined.iloc[0]:.4g} "
                f"({len(defined)} companies have this problem)."
            )
    snap_of(s, conn, day, "USD")


@check(
    "Negative numerators are real numbers: a loss gives a negative ROE, burning cash a negative yield",
    category="edge",
    concept="fin.free_cash_flow",
    feedback="Only the denominator decides whether a ratio exists. A negative free cash flow over a positive "
    "market capitalisation is a negative yield, and an analyst wants to see it; net cash makes net debt to "
    "EBITDA negative, which is good news, not a missing value.",
)
def negative_numerators(s):
    conn = research_copy(s)
    day = date(2025, 12, 31)
    result = s.call("snapshot", conn, day, "USD")
    wanted = ref_snapshot(conn, day, "USD")
    for metric in ("roe", "fcf_yield", "net_margin", "net_debt_to_ebitda", "revenue_growth"):
        negative = wanted.index[(wanted[metric] < 0).to_numpy()]
        got = result.loc[negative, metric]
        missing = got[got.isna()]
        if len(missing):
            ticker = missing.index[0]
            raise CheckFailed(f"{ticker}'s `{metric}` on 2025-12-31 is {wanted.loc[ticker, metric]:.4f}, a negative number; your snapshot gives NaN.")


@check(
    "An unknown base currency is refused",
    concept="fin.fx_quotes",
    feedback="The engine compares in USD, GBP, EUR or ZAR. Anything else should raise ValueError rather than "
    "quietly return a table of NaN.",
)
def unknown_currency(s):
    conn = research_copy(s)
    expect.raises(ValueError, s.fn("snapshot"), conn, date(2024, 6, 28), "CHF", what="snapshot(conn, date(2024, 6, 28), 'CHF')")


@check(
    "Hidden check: a small invented database of currency and denominator cases",
    hidden=True,
    category="edge",
    concept="val.multiple_pitfalls",
    feedback="Check each rule separately: the rate of the last day on or before the screen date, even on a "
    "weekend, and nothing later; the close in the listing currency and the accounts in the reporting "
    "currency; a denominator of exactly zero; a company with no price; a Financials company with no EBITDA.",
)
def invented_money_cases(s):
    conn = invented_money()
    s.call("add_pit_layer", conn)
    for currency in ("USD", "GBP", "ZAR"):
        result = s.call("snapshot", conn, date(2024, 8, 17), currency)
        check_frame(result, ref_snapshot(conn, date(2024, 8, 17), currency), f"snapshot on an invented database in {currency}",
                    index_name="ticker", rtol=1e-9, atol=1e-12)


@check(
    "Hidden check: other days and currencies on the real database",
    hidden=True,
    concept="fin.fx_quotes",
    feedback="Every day, every base currency: the rates of that day, the universe of that day, the figures "
    "known that day. Compare one company by hand in two currencies to find which step differs.",
)
def other_days(s):
    conn = research_copy(s)
    for day, currency in ((date(2023, 3, 1), "EUR"), (date(2025, 12, 31), "ZAR"), (date(2022, 9, 5), "GBP"), (date(2024, 3, 18), "USD")):
        snap_of(s, conn, day, currency, what="snapshot on another day")


@check(
    "snapshot is quick enough for a two-second screen",
    category="efficiency",
    concept="ds.benchmarking",
    feedback="Convert and divide whole columns at once. A loop over companies, or a query per company for its "
    "rate, will not leave time for the rules and the ranking.",
)
def snapshot_speed(s):
    conn = research_copy(s)
    seconds = s.seconds("snapshot", conn, date(2025, 6, 30), "GBP", repeat=2)
    expect.true(seconds < 1.5, f"`snapshot` took {seconds:.2f} s on the full database; it must take under 1.5 s.")

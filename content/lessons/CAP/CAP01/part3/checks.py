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


# ---- part 3 ---------------------------------------------------------------------------------------

STATUSES = {"pass", "fail", "undefined"}
EXPLANATION_COLUMNS = ["ticker", "rule", "metric", "value", "status"]
CRITERIA_DIR = "check_criteria"


def write_criteria(name, text):
    os.makedirs(CRITERIA_DIR, exist_ok=True)
    path = os.path.join(CRITERIA_DIR, name)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return path


def run_screen(s, conn, path, what):
    result = s.call("screen", conn, path)
    if not (isinstance(result, tuple) and len(result) == 2):
        raise CheckFailed(f"`{what}` should return a tuple `(ranked, explanation)` of two DataFrames; it returned {short(result)}.")
    ranked, explanation = result
    for name, frame in (("ranked", ranked), ("explanation", explanation)):
        if not isinstance(frame, pd.DataFrame):
            raise CheckFailed(f"The {name} part of `{what}` should be a DataFrame; it is {type(frame).__name__}.")
    return ranked, explanation


def why_not(expected_explanation, ticker):
    rows = expected_explanation[(expected_explanation["ticker"] == ticker) & (expected_explanation["status"] != "pass")]
    if not len(rows):
        return ""
    row = rows.iloc[0]
    return f" (rule {row['rule']!r} is {row['status']} for it)"


def check_ranked(actual, expected, expected_explanation, what):
    if actual.index.name != "ticker":
        raise CheckFailed(f"The ranked table from `{what}` should be indexed by ticker, with the index named `ticker`; its index is named {actual.index.name!r}.")
    wanted = list(expected.columns)
    if list(actual.columns) != wanted:
        raise CheckFailed(
            f"The ranked table from `{what}` should have exactly the columns {wanted}: `name`, `sector`, `score`, then "
            f"each metric named in the rules and the ranking, in order of first appearance. It has {list(actual.columns)}."
        )
    got, need = list(actual.index), list(expected.index)
    extra, lost = sorted(set(got) - set(need)), sorted(set(need) - set(got))
    if extra:
        raise CheckFailed(
            f"The ranked table from `{what}` includes {len(extra)} companies that should not pass every rule, for "
            f"example {extra[0]}{why_not(expected_explanation, extra[0])}. Only companies that pass every rule are ranked."
        )
    if lost:
        raise CheckFailed(
            f"The ranked table from `{what}` leaves out {len(lost)} companies that pass every rule, for example {lost[0]}."
        )
    if len(got) != len(need):
        raise CheckFailed(f"The ranked table from `{what}` lists some companies more than once.")
    scores = expected["score"]
    mine = actual["score"].reindex(need).to_numpy(dtype=float)
    theirs = scores.to_numpy(dtype=float)
    bad = ~np.isclose(mine, theirs, rtol=1e-9, atol=1e-12, equal_nan=True)
    if bad.any():
        k = int(np.argmax(bad))
        raise CheckFailed(f"In `{what}`, the score of {need[k]} should be {_show(theirs[k])}; yours is {_show(mine[k])} ({int(bad.sum())} scores differ).")
    for position, (ticker, want) in enumerate(zip(got, need), start=1):
        if ticker != want:
            a, b = scores[ticker], scores[want]
            if not (math.isnan(a) or math.isnan(b)) and abs(a - b) <= 1e-12 * max(1.0, abs(a)):
                reason = " They have the same score: equal scores are ordered by ticker, A to Z."
            elif math.isnan(a) or math.isnan(b):
                reason = " Companies with no score come after every scored company, in ticker order."
            else:
                reason = " Highest score first."
            raise CheckFailed(f"In `{what}`, position {position} should be {want} (score {_show(b)}), but it is {ticker} (score {_show(a)}).{reason}")
    check_frame(actual, expected, f"the ranked table from {what}", index_name="ticker", rtol=1e-9, atol=1e-12)


def check_explanation(actual, expected, what):
    if list(actual.columns) != EXPLANATION_COLUMNS:
        raise CheckFailed(f"The explanation from `{what}` should have exactly the columns {EXPLANATION_COLUMNS}; it has {list(actual.columns)}.")
    if len(actual) != len(expected):
        companies, rules = expected["ticker"].nunique(), expected["rule"].nunique()
        raise CheckFailed(
            f"The explanation from `{what}` should have one row for every company listed on the day and every rule: "
            f"{companies} companies x {rules} rules = {len(expected)} rows. It has {len(actual)}."
        )
    statuses = set(actual["status"].astype(str))
    if not statuses <= STATUSES:
        raise CheckFailed(f"Each `status` should be 'pass', 'fail' or 'undefined'; the explanation also holds {sorted(statuses - STATUSES)}.")
    for column in ("ticker", "rule"):
        a, e = actual[column].astype(str).to_numpy(), expected[column].astype(str).to_numpy()
        if (a != e).any():
            k = int(np.argmax(a != e))
            raise CheckFailed(
                f"Row {k} of the explanation from `{what}` should be {expected['ticker'].iloc[k]}, rule {expected['rule'].iloc[k]!r}; "
                f"it is {actual['ticker'].iloc[k]}, rule {actual['rule'].iloc[k]!r}. Rows go company by company in ticker order, "
                "and within a company rule by rule in the order of the criteria file."
            )
    a, e = actual["status"].astype(str).to_numpy(), expected["status"].astype(str).to_numpy()
    if (a != e).any():
        k = int(np.argmax(a != e))
        row = expected.iloc[k]
        raise CheckFailed(
            f"In the explanation from `{what}`, {row['ticker']} on rule {row['rule']!r} ({row['metric']} = {_show(row['value'])}) "
            f"should be {row['status']!r}; yours says {actual['status'].iloc[k]!r} ({int((a != e).sum())} statuses differ)."
        )
    check_frame(actual, expected, f"the explanation from {what}", rtol=1e-9, atol=1e-12,
                label=lambda k: f"{expected['ticker'].iloc[k]}, rule {expected['rule'].iloc[k]!r}")


def screened(s, conn, path, what=None):
    what = what or f"screen(conn, {path!r})"
    ranked, explanation = run_screen(s, conn, path, what)
    want_ranked, want_explanation = ref_screen(conn, path)
    check_explanation(explanation, want_explanation, what)
    check_ranked(ranked, want_ranked, want_explanation, what)
    return ranked, explanation


INVALID = {
    "an unknown metric": 'name = "x"\nas_of = 2024-06-28\ncurrency = "USD"\n[[rules]]\nname = "a"\nmetric = "p_e"\nmax = 20\n[[rank]]\nmetric = "roe"\nbetter = "high"\n',
    "no as_of": 'name = "x"\ncurrency = "USD"\n[[rank]]\nmetric = "roe"\nbetter = "high"\n',
    "as_of written as text": 'name = "x"\nas_of = "2024-06-28"\ncurrency = "USD"\n[[rank]]\nmetric = "roe"\nbetter = "high"\n',
    "min above max": 'name = "x"\nas_of = 2024-06-28\ncurrency = "USD"\n[[rules]]\nname = "a"\nmetric = "pe"\nmin = 30\nmax = 10\n[[rank]]\nmetric = "roe"\nbetter = "high"\n',
    "a bound under a misspelt name": 'name = "x"\nas_of = 2024-06-28\ncurrency = "USD"\n[[rules]]\nname = "a"\nmetric = "pe"\nmaximum = 20\n[[rank]]\nmetric = "roe"\nbetter = "high"\n',
    "an unknown currency": 'name = "x"\nas_of = 2024-06-28\ncurrency = "CHF"\n[[rank]]\nmetric = "roe"\nbetter = "high"\n',
    "no ranking": 'name = "x"\nas_of = 2024-06-28\ncurrency = "USD"\n[[rules]]\nname = "a"\nmetric = "pe"\nmax = 20\n',
    "a direction other than high or low": 'name = "x"\nas_of = 2024-06-28\ncurrency = "USD"\n[[rank]]\nmetric = "pe"\nbetter = "lower"\n',
    "a weight of zero": 'name = "x"\nas_of = 2024-06-28\ncurrency = "USD"\n[[rank]]\nmetric = "pe"\nbetter = "low"\nweight = 0\n',
    "two rules with the same name": 'name = "x"\nas_of = 2024-06-28\ncurrency = "USD"\n[[rules]]\nname = "a"\nmetric = "pe"\nmax = 20\n[[rules]]\nname = "a"\nmetric = "pb"\nmax = 3\n[[rank]]\nmetric = "roe"\nbetter = "high"\n',
    "an unknown sector": 'name = "x"\nas_of = 2024-06-28\ncurrency = "USD"\n[[rules]]\nname = "a"\nsectors = ["Tech"]\n[[rank]]\nmetric = "roe"\nbetter = "high"\n',
    "relative to something other than the sector": 'name = "x"\nas_of = 2024-06-28\ncurrency = "USD"\n[[rules]]\nname = "a"\nmetric = "pe"\nrelative = "universe"\nmax = 0\n[[rank]]\nmetric = "roe"\nbetter = "high"\n',
    "a bound that is not a number": 'name = "x"\nas_of = 2024-06-28\ncurrency = "USD"\n[[rules]]\nname = "a"\nmetric = "pe"\nmax = "20"\n[[rank]]\nmetric = "roe"\nbetter = "high"\n',
    "a rule with no bound": 'name = "x"\nas_of = 2024-06-28\ncurrency = "USD"\n[[rules]]\nname = "a"\nmetric = "pe"\n[[rank]]\nmetric = "roe"\nbetter = "high"\n',
    "a misspelt key beside a valid rule": 'name = "x"\nas_of = 2024-06-28\ncurrency = "USD"\n[[rules]]\nname = "a"\nmetric = "pe"\nmax = 20\nrelative_to = "sector"\n[[rank]]\nmetric = "roe"\nbetter = "high"\n',
    "an unknown key at the top level": 'name = "x"\nas_of = 2024-06-28\ncurrency = "USD"\ntop = 25\n[[rank]]\nmetric = "roe"\nbetter = "high"\n',
    "a misspelt key in the ranking": 'name = "x"\nas_of = 2024-06-28\ncurrency = "USD"\n[[rank]]\nmetric = "roe"\nbetter = "high"\nwieght = 2\n',
    "a file that is not TOML": 'name = "x"\nas_of = 2024-06-28\ncurrency = USD\n',
}

UNSEEN = {
    "sterling_value.toml": '''name = "Cheap quality in sterling"
as_of = 2022-09-05
currency = "GBP"
[[rules]]
name = "Cheap on earnings"
metric = "pe"
max = 15
[[rules]]
name = "Decent returns"
metric = "roe"
min = 0.08
[[rules]]
name = "Less borrowed than its peers"
metric = "debt_to_equity"
relative = "sector"
max = 0.5
[[rank]]
metric = "pe"
better = "low"
[[rank]]
metric = "roe"
better = "high"
[[rank]]
metric = "fcf_yield"
better = "high"
weight = 0.5
''',
    "resources_rand.toml": '''name = "Resources in rand"
as_of = 2025-12-31
currency = "ZAR"
[[rules]]
name = "Resources only"
sectors = ["Energy", "Materials"]
[[rules]]
name = "Not expensive"
metric = "ev_ebitda"
max = 8
[[rules]]
name = "Less net debt than its sector"
metric = "net_debt_to_ebitda"
relative = "sector"
max = 0
[[rank]]
metric = "ev_ebitda"
better = "low"
[[rank]]
metric = "dividend_yield"
better = "high"
weight = 2
''',
    "growth_euro.toml": '''name = "Growth in euros"
as_of = 2023-11-20
currency = "EUR"
[[rules]]
name = "Big enough"
metric = "market_cap_m"
min = 1000
[[rules]]
name = "Growing"
metric = "revenue_growth"
min = 0.0
[[rules]]
name = "Margin around its sector"
metric = "net_margin"
relative = "sector"
min = 0.0
max = 2.0
[[rank]]
metric = "revenue_growth"
better = "high"
[[rank]]
metric = "pb"
better = "low"
weight = 1.5
''',
    "yield_dollars.toml": '''name = "Yield in dollars"
as_of = 2024-03-18
currency = "USD"
[[rules]]
name = "Yield in a sensible band"
metric = "dividend_yield"
min = 0.02
max = 0.12
[[rules]]
name = "Cash behind it"
metric = "fcf_yield"
min = 0.03
[[rank]]
metric = "dividend_yield"
better = "high"
[[rank]]
metric = "fcf_yield"
better = "high"
[[rank]]
metric = "pe"
better = "low"
''',
    "rank_only.toml": '''name = "Margins, everyone"
as_of = 2026-10-30
currency = "GBP"
[[rank]]
metric = "ebitda_margin"
better = "high"
''',
}


def invented_screen():
    """Thirteen companies: ties, a one-company sector, a bound met exactly, undefined values, unscored passers."""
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
    # ticker, sector, quarterly EBITDA, quarterly net income, equity, close (10 million shares, revenue 100 a quarter)
    rows = [
        ("TIEA", "Technology", 20.0, 5.0, 200.0, 20.0), ("TIEB", "Technology", 20.0, 5.0, 200.0, 20.0),
        ("TIEC", "Technology", 20.0, 5.0, 200.0, 20.0), ("TECD", "Technology", 20.0, 2.0, 100.0, 16.0),
        ("INDA", "Industrials", 20.0, 4.0, 160.0, 16.0), ("INDB", "Industrials", 18.0, 3.0, 150.0, 12.0),
        ("INDC", "Industrials", 5.0, -1.0, 150.0, 9.0), ("INDD", "Industrials", 30.0, 6.0, 300.0, 24.0),
        ("ALON", "Utilities", 40.0, 7.0, 400.0, 28.0), ("NEGQ", "Healthcare", 15.0, 4.0, -20.0, 15.0),
        ("HLTH", "Healthcare", 15.0, 4.5, 220.0, 14.0), ("FINA", "Financials", None, 6.0, 500.0, 25.0),
        ("FINB", "Financials", None, 5.0, 450.0, 26.0),
    ]
    conn.executemany(
        "INSERT INTO companies VALUES (?, ?, ?, ?, 'USD', 'USD', '2010-01-04', NULL)",
        [(k, row[0], f"{row[0].title()} plc", row[1]) for k, row in enumerate(rows, start=1)],
    )
    filings = []
    for k, (ticker, _, ebitda, net, equity, _) in enumerate(rows, start=1):
        for year, quarter, end, published in ((2023, 3, "2023-09-30", "2023-11-08"), (2023, 4, "2023-12-31", "2024-02-20"),
                                              (2024, 1, "2024-03-31", "2024-05-10"), (2024, 2, "2024-06-30", "2024-08-09")):
            filings.append((k, year, quarter, end, published, 100.0, ebitda, net, 8.0, 2.0, equity, 50.0, 30.0, 10.0))
    filings.sort(key=lambda r: (r[4], r[0]))
    conn.executemany("INSERT INTO filings VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", [(n, *r) for n, r in enumerate(filings, start=1)])
    conn.executemany("INSERT INTO prices VALUES (?, '2024-07-31', ?)", [(k, row[5]) for k, row in enumerate(rows, start=1)])
    conn.commit()
    return conn


INVENTED_CRITERIA = '''name = "Edge cases"
as_of = 2024-08-16
currency = "USD"
[[rules]]
name = "P/E at most 20"
metric = "pe"
max = 20
[[rules]]
name = "Not the dearest in its sector"
metric = "pb"
relative = "sector"
max = 1.0
[[rank]]
metric = "roe"
better = "high"
[[rank]]
metric = "ev_ebitda"
better = "low"
'''


def reordered_copy(s, name):
    """screening.db with new company and filing numbers, every table's rows inserted in reverse order."""
    if os.path.exists(name):
        os.remove(name)
    source = sqlite3.connect(SOURCE_DB)
    target = sqlite3.connect(name)
    for (sql,) in source.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name IN ('companies', 'filings', 'prices', 'fx_rates')"):
        target.execute(sql)
    renumber = "3000 - company_id"
    queries = {
        "companies": f"SELECT {renumber}, ticker, name, sector, listing_currency, reporting_currency, listed_on, delisted_on FROM companies ORDER BY company_id DESC",
        "filings": f"SELECT 100000 - filing_id, {renumber}, fiscal_year, fiscal_quarter, period_end, published_on, revenue_m, ebitda_m, "
                   "net_income_m, free_cash_flow_m, dividends_m, total_equity_m, total_debt_m, cash_m, shares_m FROM filings ORDER BY filing_id",
        "prices": f"SELECT {renumber}, date, close FROM prices ORDER BY date DESC, company_id",
        "fx_rates": "SELECT date, currency, usd_per_unit FROM fx_rates ORDER BY date DESC, currency DESC",
    }
    for table, query in queries.items():
        rows = source.execute(query).fetchall()
        target.executemany(f"INSERT INTO {table} VALUES ({', '.join('?' * len(rows[0]))})", rows)
    target.commit()
    source.close()
    s.call("add_pit_layer", target)
    return target


# ---- checks -----------------------------------------------------------------------------------------


@check(
    "load_criteria reads both example files, and every kind of wrong file raises ValueError",
    concept="py.validation",
    feedback="Validate everything the brief allows and refuse everything else, before any screen runs: required "
    "keys, a TOML date for as_of, the four currencies, known metrics and sectors, numeric bounds with min no "
    "greater than max, 'high' or 'low', positive weights, unique rule names, and no unknown keys. A misspelt key "
    "that is silently ignored is a rule that silently does nothing.",
)
def criteria_validation(s):
    for path in ("criteria/quality_value.toml", "criteria/income.toml"):
        result = s.call("load_criteria", path)
        expect.true(isinstance(result, dict), f"`load_criteria({path!r})` should return the criteria as a dict; it returned {type(result).__name__}.")
    for problem, text in INVALID.items():
        path = write_criteria("invalid.toml", text)
        try:
            s.fn("load_criteria")(path)
        except ValueError:
            continue
        except Exception as exc:  # noqa: BLE001
            raise CheckFailed(f"A criteria file with {problem} should raise ValueError; `load_criteria` raised {type(exc).__name__}: {exc}") from None
        raise CheckFailed(f"A criteria file with {problem} should raise ValueError, but `load_criteria` accepted it.")


@check(
    "The quality-at-a-reasonable-price example: every rule explained for every company, and the ranking",
    concept="fin.peer_comparison",
    feedback="The explanation has a row for every company listed on the day and every rule; the ranked table only "
    "the companies that pass every rule. A relative rule compares the sector z-score, computed over every "
    "company listed that day before any rule is applied. The score is the weighted average of the signed "
    "sector z-scores.",
)
def example_quality_value(s):
    conn = research_copy(s)
    screened(s, conn, "criteria/quality_value.toml")


@check(
    "The income example: a sector rule, a minimum, and one ranking metric",
    concept="ds.pandas_filtering",
    feedback="A sector rule passes or fails (never undefined) and its `value` is NaN, with `sector` as its metric. "
    "Absolute bounds include their end points.",
)
def example_income(s):
    conn = research_copy(s)
    screened(s, conn, "criteria/income.toml")


@check(
    "An undefined value fails its rule as 'undefined', and that company is never ranked",
    category="edge",
    concept="ds.missing_data",
    feedback="A company whose metric (or sector z-score) is NaN cannot be said to meet a bound: its status is "
    "'undefined', and it is excluded. Comparisons with NaN are False in pandas, so `~(value > max)` lets every "
    "NaN through.",
)
def undefined_fails(s):
    conn = research_copy(s)
    ranked, explanation = run_screen(s, conn, "criteria/quality_value.toml", "screen(conn, 'criteria/quality_value.toml')")
    _, wanted = ref_screen(conn, "criteria/quality_value.toml")
    undefined = set(wanted.loc[wanted["status"] == "undefined", "ticker"])
    leaked = sorted(undefined & set(ranked.index))
    if leaked:
        raise CheckFailed(f"{leaked[0]} has an undefined value on at least one rule{why_not(wanted, leaked[0])}, yet it is ranked ({len(leaked)} such companies).")
    if "status" in explanation:
        counted = int((explanation["status"].astype(str) == "undefined").sum())
        expected_count = int((wanted["status"] == "undefined").sum())
        expect.true(counted == expected_count, f"The explanation should mark {expected_count} rule results 'undefined'; yours marks {counted}.")


@check(
    "Reproducible: the same file gives the same answer twice, and on a copy of the database numbered and stored differently",
    concept="se.reproducibility",
    feedback="Nothing in the answer may depend on the order rows happen to be stored or returned in, on the "
    "firm's internal numbers for companies and filings, or on when the screen runs. Sort every intermediate "
    "result you rely on, break every tie by ticker as the brief says, and take the date from the criteria file only.",
)
def reproducible(s):
    conn = research_copy(s)
    first = run_screen(s, conn, "criteria/quality_value.toml", "screen(conn, 'criteria/quality_value.toml')")
    second = run_screen(s, conn, "criteria/quality_value.toml", "screen(conn, 'criteria/quality_value.toml') a second time")
    expect.true(first[0].equals(second[0]) and first[1].equals(second[1]), "Running the same criteria file twice gave two different answers.")
    other = reordered_copy(s, "check_reordered.db")
    try:
        again = run_screen(s, other, "criteria/quality_value.toml", "screen on a database with its rows stored in another order")
    finally:
        other.close()
    expect.true(list(again[0].index) == list(first[0].index), "On a copy of the database with the same companies and filings, numbered and stored differently, the ranked list came out in a different order.")
    for frame, original, label in ((again[0], first[0], "ranked table"), (again[1], first[1], "explanation")):
        numeric = [c for c in original.columns if pd.api.types.is_float_dtype(original[c])]
        same = all(np.allclose(frame[c].to_numpy(dtype=float), original[c].to_numpy(dtype=float), rtol=1e-12, atol=1e-12, equal_nan=True) for c in numeric)
        expect.true(same and len(frame) == len(original), f"On a copy of the database with the same companies and filings, numbered and stored differently, the {label} changed.")


@check(
    "A full screen of the universe takes under two seconds",
    category="efficiency",
    concept="ds.benchmarking",
    feedback="Two seconds from the open database to the ranked table and its explanation. Build the explanation "
    "a rule at a time over whole columns, not a company at a time, and read each table once.",
)
def screen_speed(s):
    conn = research_copy(s)
    seconds = s.seconds("screen", conn, "criteria/quality_value.toml", repeat=2)
    expect.true(seconds < 2.0, f"`screen` took {seconds:.2f} s on the full universe; the committee's limit is two seconds.")


@check(
    "Hidden check: criteria files you have not seen, on other days and in other currencies",
    hidden=True,
    concept="fin.peer_comparison",
    feedback="Every combination the file format allows must work: several relative rules, a sector rule with "
    "metric rules, weights that are not whole numbers, a file with no rules at all, any of the four base "
    "currencies and any day. Compare one company's explanation and score by hand with the brief.",
)
def unseen_criteria(s):
    conn = research_copy(s)
    for name, text in UNSEEN.items():
        screened(s, conn, write_criteria(name, text), what="screen on an unseen criteria file")


@check(
    "Hidden check: a small invented universe with ties, a one-company sector and bounds met exactly",
    hidden=True,
    category="edge",
    concept="ds.pandas_sorting",
    feedback="A bound is inclusive. A sector with a single company has no spread, so its sector z-scores are "
    "undefined and a relative rule on it is 'undefined'. Equal scores are ordered by ticker. A company that "
    "passes every rule but has an undefined ranking metric is ranked last, unscored, in ticker order.",
)
def invented_edges(s):
    conn = invented_screen()
    s.call("add_pit_layer", conn)
    screened(s, conn, write_criteria("edges.toml", INVENTED_CRITERIA), what="screen on an invented universe")


@check(
    "Hidden check: filings, prices and listings that arrive after the screen date change nothing",
    hidden=True,
    concept="sql.point_in_time",
    feedback="A screen of a past date must give the same answer however much has been loaded since: later "
    "restatements, later prices, later rates, later listings. If the answer moves, something reads data dated "
    "after `as_of`.",
)
def later_data_changes_nothing(s):
    conn = research_copy(s)
    before = run_screen(s, conn, "criteria/quality_value.toml", "screen before the new data")
    later = research_copy(s, name="check_research_later.db")
    later.executescript(
        """
        INSERT OR IGNORE INTO filings (company_id, fiscal_year, fiscal_quarter, period_end, published_on, revenue_m, ebitda_m,
            net_income_m, free_cash_flow_m, dividends_m, total_equity_m, total_debt_m, cash_m, shares_m)
        SELECT company_id, fiscal_year, fiscal_quarter, period_end, '2024-07-01', revenue_m * 0.5, ebitda_m * 0.5,
            -ABS(net_income_m), free_cash_flow_m, dividends_m, total_equity_m, total_debt_m, cash_m, shares_m
        FROM filings WHERE published_on <= '2024-06-28' AND fiscal_year = 2024 AND fiscal_quarter = 1
          AND published_on = (SELECT MAX(g.published_on) FROM filings AS g WHERE g.company_id = filings.company_id
                              AND g.fiscal_year = 2024 AND g.fiscal_quarter = 1);
        INSERT OR REPLACE INTO prices SELECT company_id, '2024-06-29', close * 3 FROM prices WHERE date = '2024-06-28';
        INSERT OR REPLACE INTO fx_rates SELECT '2024-06-29', currency, usd_per_unit * 2 FROM fx_rates WHERE date = '2024-06-28';
        INSERT INTO companies VALUES (9001, 'LATR', 'Later Listing plc', 'Industrials', 'USD', 'USD', '2024-07-15', NULL);
        INSERT INTO filings (company_id, fiscal_year, fiscal_quarter, period_end, published_on, revenue_m, ebitda_m,
            net_income_m, free_cash_flow_m, dividends_m, total_equity_m, total_debt_m, cash_m, shares_m)
        VALUES (9001, 2024, 1, '2024-03-31', '2024-07-15', 500, 400, 300, 200, 0, 100, 0, 50, 10);
        INSERT INTO prices VALUES (9001, '2024-07-31', 1.0);
        """
    )
    later.commit()
    after = run_screen(s, later, "criteria/quality_value.toml", "screen after later data was loaded")
    expect.true(list(after[0].index) == list(before[0].index), "After filings, prices and rates dated later than the screen date were loaded, the ranked list changed. A past screen must not see them.")
    expect.true(np.allclose(after[0]["score"].to_numpy(dtype=float), before[0]["score"].to_numpy(dtype=float), equal_nan=True, rtol=1e-12),
                "After data dated later than the screen date was loaded, the scores changed.")

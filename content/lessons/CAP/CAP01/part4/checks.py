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
import pytest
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


# ---- part 4 ---------------------------------------------------------------------------------------



ENGINE_NAMES = ["add_pit_layer", "known_filings", "point_in_time", "snapshot", "load_criteria", "screen"]
GUIDE_KEYS = ["name", "description", "as_of", "currency", "rules", "rank", "metric", "min", "max", "relative",
              "sectors", "better", "weight"]


def engine(fault=None):
    """The reference engine, with one deliberate fault switched on (or none)."""

    def add_pit_layer(conn):
        return ref_add_pit_layer(conn)

    def known_filings(conn, as_of):
        return ref_known_filings(conn, as_of, fault)

    def point_in_time(conn, as_of):
        return ref_point_in_time(conn, as_of, fault)

    def snapshot(conn, as_of, currency="USD"):
        return ref_snapshot(conn, as_of, currency, fault)

    def load_criteria(path):
        return ref_load_criteria(path)

    def screen(conn, criteria_path):
        return ref_screen(conn, criteria_path, fault)

    return {"add_pit_layer": add_pit_layer, "known_filings": known_filings, "point_in_time": point_in_time,
            "snapshot": snapshot, "load_criteria": load_criteria, "screen": screen}


class NotRunnable(CheckFailed):
    """The player's tests cannot be called as they stand."""


def prepare(s):
    """Make the player's tests safe to call directly (pytest's own outcomes become AssertionErrors)."""
    if not s.tests():
        raise NotRunnable(
            "I could not find any test functions. A test is a function whose name starts with `test_`, defined at "
            "the top level of your file."
        )
    for name, test in s.tests().items():
        if getattr(test, "_prepared", False):
            continue
        required = [
            p.name for p in inspect.signature(test).parameters.values()
            if p.default is inspect.Parameter.empty and p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD, p.KEYWORD_ONLY)
        ]
        if required:
            raise NotRunnable(
                f"`{name}` takes the argument `{required[0]}`. Each test is called directly with no arguments, so "
                "pytest fixtures and parametrised tests cannot be used: write one plain function per case."
            )

        def prepared(test=test):
            try:
                return test()
            except (pytest.fail.Exception, pytest.skip.Exception) as outcome:
                raise AssertionError(str(outcome) or type(outcome).__name__) from None

        prepared._prepared = True
        s.ns[name] = prepared


def reliable_tests(s):
    if "reliable" not in _STATE:
        try:
            prepare(s)
        except NotRunnable:
            raise CheckFailed("Your tests cannot be run yet. The check on your tests passing says why.") from None
        _STATE["reliable"] = {name for name, passed, _ in s.run_tests(engine()) if passed}
    if not _STATE["reliable"]:
        raise CheckFailed("None of your tests passes against a correct engine, so none of them can tell a correct engine from a faulty one.")
    return _STATE["reliable"]


def catches(s, fault, description):
    reliable = reliable_tests(s)
    caught = [name for name, passed, _ in s.run_tests(engine(fault)) if not passed and name in reliable]
    if not caught:
        raise CheckFailed(f"Every test of yours that passes against a correct engine also passes against one that {description}. No test notices.")


def explain_text(s, conn, path, ticker):
    text = s.call("explain", conn, path, ticker)
    expect.true(isinstance(text, str), f"`explain(conn, {path!r}, {ticker!r})` should return a string; it returned {type(text).__name__}.")
    lines = [line for line in text.splitlines() if line.strip()]
    expect.true(len(lines) >= 1, f"`explain(conn, {path!r}, {ticker!r})` returned no text.")
    return lines


def words(line):
    return set(re.findall(r"[a-z]+", line.lower()))


def check_explain(s, conn, path, ticker, what):
    ranked, explanation = ref_screen(conn, path)
    criteria = ref_load_criteria(path)
    lines = explain_text(s, conn, path, ticker)
    first = lines[0]
    expect.true(ticker in first, f"The first line of `explain` for {ticker} ({what}) should name the ticker; it reads {first!r}.")
    included = ticker in ranked.index
    found = words(first)
    if included:
        expect.true("included" in found and "excluded" not in found,
                    f"{ticker} passes every rule ({what}), so the first line of `explain` should say 'included'; it reads {first!r}.")
        score = ranked.loc[ticker, "score"]
        if not math.isnan(score):
            position, total = list(ranked.index).index(ticker) + 1, len(ranked)
            expect.true(f"position {position} of {total}" in first,
                        f"{ticker} is ranked {position} of {total} ({what}); the first line of `explain` should say 'position {position} of {total}'. It reads {first!r}.")
    else:
        expect.true("excluded" in found and "included" not in found,
                    f"{ticker} fails at least one rule ({what}), so the first line of `explain` should say 'excluded'; it reads {first!r}.")
    mine = explanation[explanation["ticker"] == ticker]
    for rule, (_, row) in zip(criteria.get("rules", []), mine.iterrows()):
        holding = [line for line in lines[1:] if rule["name"] in line]
        expect.true(len(holding) == 1, f"`explain` for {ticker} ({what}) should have exactly one line naming the rule {rule['name']!r}; it has {len(holding)}.")
        others = STATUSES - {row["status"]}
        line_words = words(holding[0])
        expect.true(row["status"] in line_words and not (others & line_words),
                    f"For {ticker} ({what}), the line for rule {rule['name']!r} should say {row['status']!r} (and no other status); it reads {holding[0].strip()!r}.")


STATUSES = {"pass", "fail", "undefined"}


# ---- checks -----------------------------------------------------------------------------------------


@check(
    "Your tests pass against a correct engine, and the suite runs in under three seconds",
    concept="se.unit_tests",
    feedback="Every test must hold for a correct engine: work each expected value out by hand on a database small "
    "enough to check on paper (research_fixture.py builds one in a call), compare floats with `pytest.approx`, "
    "and test through the six public functions only. Small databases also keep the suite fast.",
)
def tests_sound(s):
    prepare(s)
    start = time.perf_counter()
    outcomes = s.run_tests(engine())
    seconds = time.perf_counter() - start
    failed = [(name, message) for name, passed, message in outcomes if not passed]
    if failed:
        name, message = failed[0]
        raise CheckFailed(f"`{name}` fails against a correct engine ({message[:300]}). A test that fails on correct code asserts something that is not true.")
    expect.true(len(outcomes) >= 6, f"You have {len(outcomes)} tests. One test per rule worth protecting is the minimum here: at least six.")
    expect.true(seconds < 3.0, f"Your suite took {seconds:.1f} s against a correct engine. It must take under three: build small databases with research_fixture.py rather than reading screening.db in every test.")
    _STATE["reliable"] = {name for name, passed, _ in outcomes if passed}


@check(
    "Your tests notice look-ahead: a filing used before it was published, or a restatement used too early",
    concept="fin.point_in_time_fundamentals",
    feedback="Build a filing published some weeks after its quarter ends and ask about a day in between; build a "
    "restatement and ask about the day before it and the day of it. Assert on the figure, not only on the number "
    "of rows.",
)
def tests_catch_lookahead(s):
    catches(s, "lookahead", "treats a quarter as known from the day it ends, not the day it was published")
    catches(s, "restated_early", "applies a restatement from the day the quarter was first published")


@check(
    "Your tests notice delisted companies vanishing from past screens",
    concept="sql.point_in_time",
    feedback="Give one company a `delisted_on` date and ask about the day before it: the company must be there. "
    "A test database in which nobody is ever delisted cannot notice survivorship.",
)
def tests_catch_survivorship(s):
    catches(s, "survivorship", "drops every company that has since been delisted, even from dates when it was listed")


@check(
    "Your tests notice a ratio over a negative denominator, and a missing figure counted as zero",
    category="edge",
    concept="val.multiple_pitfalls",
    feedback="Two separate tests. One with negative equity or a loss, asserting that the ratio is NaN; one with a "
    "figure set to None in one quarter, asserting that the trailing sum (or a metric built on it) is NaN.",
)
def tests_catch_undefined(s):
    catches(s, "negative_denominator", "computes ratios whenever the denominator is not zero, negative ones included")
    catches(s, "missing_as_zero", "counts a missing figure as zero")


@check(
    "Your tests notice an exchange rate applied upside down, and an undefined value passing a rule",
    category="edge",
    concept="fin.fx_quotes",
    feedback="For the rate: a company in one currency, a rate you choose, and an amount in another base currency "
    "you can work out by hand. For the rule: a loss-maker against a P/E rule, asserting its status is 'undefined' "
    "and that it is not ranked.",
)
def tests_catch_fx_and_rules(s):
    catches(s, "fx_inverted", "divides by `usd_per_unit` where it should multiply")
    catches(s, "undefined_passes", "lets a company whose value is undefined pass the rule")


@check(
    "explain names the company, says included or excluded, gives the position, and has a line per rule with its status",
    concept="fin.peer_comparison",
    feedback="First line: the ticker, the name and 'included' or 'excluded', with 'position N of M' for a scored "
    "company. Then one line for each rule, in file order, naming the rule and saying pass, fail or undefined, "
    "with the value compared and the bound.",
)
def explain_examples(s):
    conn = research_copy(s)
    path = "criteria/quality_value.toml"
    ranked, explanation = ref_screen(conn, path)
    top = ranked.index[0]
    undefined = explanation.loc[explanation["status"] == "undefined", "ticker"].iloc[0]
    failed = explanation.loc[(explanation["status"] == "fail"), "ticker"].iloc[0]
    for ticker, what in ((top, "the top of the quality screen"), (undefined, "a company with an undefined value"),
                         (failed, "a company that fails a rule")):
        check_explain(s, conn, path, ticker, what)


@check(
    "The guide names every key and every metric, in at least 250 words",
    concept="se.reproducibility",
    feedback="GUIDE is a module-level string for the analysts: every top-level key, both kinds of rule and their "
    "keys, the ranking keys, and the thirteen metrics by name. It is checked for length and for naming them; "
    "whether an analyst can follow it is for you to judge.",
)
def guide(s):
    text = s.var("GUIDE")
    expect.true(isinstance(text, str), f"`GUIDE` should be a string; it is {type(text).__name__}.")
    count = len(text.split())
    expect.true(count >= 250, f"`GUIDE` has {count} words; the analysts need at least 250.")
    missing = [k for k in GUIDE_KEYS + METRICS if not re.search(rf"(?<![A-Za-z_]){re.escape(k)}(?![A-Za-z_])", text)]
    expect.true(not missing, f"`GUIDE` does not mention {', '.join(f'`{m}`' for m in missing[:6])}{' and more' if len(missing) > 6 else ''}.")


@check(
    "Hidden check: your tests notice sector-relative values taken across the whole universe",
    hidden=True,
    concept="fin.peer_comparison",
    feedback="A relative rule or a ranking compares each company with its own sector. Two sectors at different "
    "levels show the difference: within each, the z-scores average zero; across the universe, one sector's are "
    "all negative.",
)
def tests_catch_universe_zscores(s):
    catches(s, "universe_zscores", "measures sector z-scores against the whole universe instead of each sector")


@check(
    "Hidden check: your tests notice a trailing year built from quarters that are not consecutive",
    hidden=True,
    concept="ds.missing_data",
    feedback="Leave a quarter out (never filed, or published late) and ask about a day when it falls inside the "
    "trailing year: the sum must be NaN, not the four latest quarters on file.",
)
def tests_catch_gaps(s):
    catches(s, "gaps_ignored", "sums the four latest quarters on file even when they are not consecutive")


@check(
    "Hidden check: explain on unseen screens, for an unscored company, and for a ticker not listed that day",
    hidden=True,
    category="edge",
    concept="ds.missing_data",
    feedback="Every company in the universe can be explained, including one that passes every rule but has no "
    "score (it is included, without a position), and one excluded by a sector rule. A ticker that was not listed "
    "on the screen date was never considered: raise ValueError.",
)
def explain_hidden(s):
    conn = research_copy(s)
    path = write_criteria("unseen_explain.toml", UNSEEN_EXPLAIN)
    ranked, explanation = ref_screen(conn, path)
    unscored = ranked.index[ranked["score"].isna()][0]
    by_sector = explanation[(explanation["metric"] == "sector") & (explanation["status"] == "fail")]["ticker"].iloc[0]
    for ticker, what in ((unscored, "a company included without a score"), (by_sector, "a company outside the screen's sectors"),
                         (ranked.index[3], "a company ranked fourth")):
        check_explain(s, conn, path, ticker, what)
    expect.raises(ValueError, s.fn("explain"), conn, path, "BRRR", what="explain for a company delisted before the screen date")


UNSEEN_EXPLAIN = '''name = "Unseen"
as_of = 2025-03-03
currency = "EUR"
[[rules]]
name = "Covered sectors"
sectors = ["Financials", "Technology", "Industrials"]
[[rules]]
name = "Returns above the sector"
metric = "roe"
relative = "sector"
min = 0.0
[[rank]]
metric = "ev_ebitda"
better = "low"
'''


def write_criteria(name, text):
    os.makedirs("check_criteria", exist_ok=True)
    path = os.path.join("check_criteria", name)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return path

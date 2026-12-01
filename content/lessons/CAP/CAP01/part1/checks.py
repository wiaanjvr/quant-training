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


# ---- part 1 ---------------------------------------------------------------------------------------

FILING_COLUMNS = ["filing_id", "company_id", "fiscal_year", "fiscal_quarter", "period_end", "published_on", *FIGURES]


def expected_versions(conn):
    """{filing_id: (known_from, known_to)} computed from the filings table."""
    groups = {}
    for filing_id, cid, year, quarter, published in conn.execute(
        "SELECT filing_id, company_id, fiscal_year, fiscal_quarter, published_on FROM filings"
    ):
        groups.setdefault((cid, year, quarter), []).append((published, filing_id))
    out = {}
    for versions in groups.values():
        versions.sort()
        for k, (published, filing_id) in enumerate(versions):
            out[filing_id] = (published, versions[k + 1][0] if k + 1 < len(versions) else None)
    return out


def check_view(conn, where):
    found = conn.execute("SELECT type FROM sqlite_master WHERE name = 'filing_versions'").fetchone()
    if found is None:
        raise CheckFailed(
            f"{where} there is no `filing_versions` in the database. `add_pit_layer(conn)` must create it in the "
            "database itself (a view, or a table kept up to date), not only in Python, and not as a TEMP view, "
            "which vanishes when the connection closes."
        )
    columns = [row[1] for row in conn.execute("PRAGMA table_info(filing_versions)")]
    missing = [c for c in [*FILING_COLUMNS, "known_from", "known_to"] if c not in columns]
    if missing:
        raise CheckFailed(f"`filing_versions` should have every column of `filings` plus `known_from` and `known_to`; it lacks {missing}.")
    wanted = expected_versions(conn)
    got = {row[0]: (row[1], row[2]) for row in conn.execute("SELECT filing_id, known_from, known_to FROM filing_versions")}
    if len(got) != len(wanted):
        raise CheckFailed(f"`filing_versions` should have one row per filing ({len(wanted)}); {where} it has {len(got)}.")
    for filing_id, (known_from, known_to) in sorted(wanted.items()):
        if got.get(filing_id) != (known_from, known_to):
            cid, year, quarter = conn.execute(
                "SELECT company_id, fiscal_year, fiscal_quarter FROM filings WHERE filing_id = ?", (filing_id,)
            ).fetchone()
            a = got.get(filing_id)
            raise CheckFailed(
                f"{where} `filing_versions` for filing {filing_id} ({ticker_of(conn, cid)} {year} Q{quarter}): expected "
                f"known_from {known_from!r} and known_to {known_to!r}, got {a[0]!r} and {a[1]!r}. `known_to` is the "
                "`published_on` of the next version of the same company's same quarter, or NULL for the latest."
            )


def known_of(s, conn, day, what=None):
    what = what or f"known_filings(conn, date({day.year}, {day.month}, {day.day}))"
    result = s.call("known_filings", conn, day)
    expected = ref_known_filings(conn, day)
    if isinstance(result, pd.DataFrame) and list(result.columns) == list(expected.columns) and len(result) and len(expected):
        keys = ["company_id", "fiscal_year", "fiscal_quarter"]
        got = set(map(tuple, result[keys].to_numpy().tolist()))
        need = set(map(tuple, expected[keys].to_numpy().tolist()))
        lost, extra = sorted(need - got), sorted(got - need)
        if extra:
            cid, year, quarter = extra[0]
            raise CheckFailed(
                f"`{what}` includes {len(extra)} quarter(s) of which the firm held no filing that day, for example "
                f"{ticker_of(conn, cid)} {year} Q{quarter}. Nothing published after the day may appear."
            )
        if lost:
            cid, year, quarter = lost[0]
            raise CheckFailed(
                f"`{what}` leaves out {len(lost)} quarter(s) the firm held that day, for example {ticker_of(conn, cid)} "
                f"{year} Q{quarter}. Every company's filings count, delisted companies' included."
            )
        if len(result) != len(expected):
            raise CheckFailed(f"`{what}` should have one row per company and quarter; some quarters appear more than once.")
    check_frame(result, expected, what, label=known_label(expected, conn))
    return result


def pit_of(s, conn, day, what=None):
    what = what or f"point_in_time(conn, date({day.year}, {day.month}, {day.day}))"
    result = s.call("point_in_time", conn, day)
    check_frame(result, ref_point_in_time(conn, day), what, index_name="ticker")
    return result


def row_of(frame, conn, ticker, year, quarter):
    cid = conn.execute("SELECT company_id FROM companies WHERE ticker = ?", (ticker,)).fetchone()[0]
    rows = frame[(frame["company_id"] == cid) & (frame["fiscal_year"] == year) & (frame["fiscal_quarter"] == quarter)]
    return rows.iloc[0] if len(rows) else None


def invented_database():
    """Eight small companies, each built to separate a right answer from a nearly right one."""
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
    ends = {1: "03-31", 2: "06-30", 3: "09-30", 4: "12-31"}
    companies = [
        (11, "RSTD", "Restated Same Day plc", "Industrials", "USD", "USD", "2010-01-04", None),
        (12, "GONE", "Gone Today plc", "Energy", "GBP", "GBP", "2005-03-01", "2024-08-17"),
        (13, "NEWC", "New Today plc", "Technology", "EUR", "EUR", "2024-08-17", None),
        (14, "NOFL", "No Filings Yet plc", "Utilities", "USD", "USD", "2024-01-02", None),
        (15, "LATE", "All Late plc", "Materials", "ZAR", "ZAR", "2001-06-01", None),
        (16, "BALN", "Balance Missing plc", "Healthcare", "USD", "USD", "1999-01-04", None),
        (17, "HOLE", "Hole In The Year plc", "Financials", "GBP", "USD", "1990-01-02", None),
        (18, "EDGE", "Published Today plc", "Real Estate", "USD", "USD", "2012-05-01", None),
    ]
    conn.executemany("INSERT INTO companies VALUES (?, ?, ?, ?, ?, ?, ?, ?)", companies)
    rows = []

    def add(cid, year, quarter, published, revenue, net, equity=500.0, fcf=8.0, cash=40.0, debt=90.0):
        rows.append((cid, year, quarter, f"{year}-{ends[quarter]}", published, revenue, revenue * 0.2, net, fcf, 2.0,
                     equity, debt, cash, 50.0))

    lag = {1: "05-10", 2: "08-09", 3: "11-08", 4: "02-20"}
    for k, (year, quarter) in enumerate([(2022, 3), (2022, 4), (2023, 1), (2023, 2), (2023, 3), (2023, 4), (2024, 1), (2024, 2)]):
        published = f"{year + (quarter == 4)}-{lag[quarter]}"
        for cid in (11, 12, 16, 17, 18):
            if cid == 18 and (year, quarter) == (2024, 2):
                published = "2024-08-17"                # published on the day itself, a Saturday
            add(cid, year, quarter, published, 100.0 + 5 * k + cid, 9.0 + k)
    add(11, 2024, 1, "2024-08-09", 77.0, -3.0)          # restatement published the same day as the next quarter
    add(15, 2023, 3, "2024-08-16", 60.0, 4.0)           # everything published in one late batch, the day before
    add(15, 2023, 4, "2024-08-16", 61.0, 4.5)
    add(15, 2024, 1, "2024-08-16", 62.0, 5.0)
    add(15, 2024, 2, "2024-08-16", 63.0, 5.5)
    add(15, 2024, 2, "2024-08-19", 64.0, 6.0)           # a restatement published after the day: not yet known
    add(13, 2024, 1, "2024-08-17", 30.0, -2.0)          # prospectus, published on the listing day
    add(13, 2024, 2, "2024-08-17", 31.0, -1.0)
    rows = [r for r in rows if not (r[0] == 17 and r[1] == 2023 and r[2] == 3)]  # never filed
    for i, row in enumerate(rows):
        if row[0] == 16 and row[1] == 2024 and row[2] == 2:
            rows[i] = row[:10] + (None,) + row[11:]     # equity not reported in the latest quarter
    rows.sort(key=lambda r: (r[4], r[0], r[1], r[2]))
    conn.executemany(
        "INSERT INTO filings VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [(n, *r) for n, r in enumerate(rows, start=1)],
    )
    prices = [(cid, "2024-07-31", 12.5 + cid) for cid in (11, 12, 15, 16, 17, 18)]
    prices += [(12, "2024-08-16", 3.2), (13, "2024-08-19", 40.0), (11, "2024-08-19", 99.0)]
    conn.executemany("INSERT INTO prices VALUES (?, ?, ?)", prices)
    conn.executemany("INSERT INTO fx_rates VALUES (?, ?, ?)", [("2024-08-16", c, v) for c, v in (("EUR", 1.10), ("GBP", 1.28), ("ZAR", 0.055))])
    conn.commit()
    return conn


INVENTED_DAY = date(2024, 8, 17)  # a Saturday


# ---- checks -----------------------------------------------------------------------------------------


@check(
    "`add_pit_layer` builds filing_versions in the database, dating every version; running it twice is harmless",
    concept="sql.point_in_time",
    feedback="Each version of a quarter is the firm's knowledge from its own `published_on` until the next "
    "version's `published_on`. A window function over the versions of one company's one quarter, ordered by "
    "publication, gives each row the next one's date. Create the view with `IF NOT EXISTS` so that a second run "
    "changes nothing.",
)
def layer_dates_every_version(s):
    conn = research_copy(s)
    s.call("add_pit_layer", conn)  # a second time: must do no harm
    check_view(conn, "After `add_pit_layer(conn)`,")
    reopened = sqlite3.connect("check_research.db")
    try:
        check_view(reopened, "On a new connection to the same database,")
    finally:
        reopened.close()


@check(
    "known_filings holds each quarter's version as known on the day, and nothing published later",
    concept="fin.point_in_time_fundamentals",
    feedback="On day d the firm holds, for each company and quarter, the latest version with `published_on` on "
    "or before d: in the view, `known_from <= d` and `known_to` NULL or after d. A filing published on d is "
    "known on d. Delisted companies' filings remain in the firm's records. Columns, order, dtypes and sorting "
    "are in the brief.",
)
def known_on_real_days(s):
    conn = research_copy(s)
    for day in (date(2024, 3, 18), date(2025, 6, 30)):
        known_of(s, conn, day)
    statements = []
    conn.set_trace_callback(statements.append)
    try:
        s.call("known_filings", conn, date(2024, 3, 18))
    finally:
        conn.set_trace_callback(None)
    expect.true(
        any("filing_versions" in sql.lower() for sql in statements),
        "`known_filings` gives the right rows but never reads `filing_versions`. The brief asks for the layer to "
        "be what the engine reads: select the versions known on the day from the view, by `known_from` and `known_to`.",
    )


@check(
    "A restatement replaces the earlier figures from the day it is published, and not a day sooner",
    category="edge",
    concept="sql.point_in_time",
    feedback="Pick, for each company and quarter, the version with the latest `published_on` among those "
    "published on or before the day. Using the latest version regardless of date applies a correction before "
    "anyone had it; using the first version forever ignores it.",
)
def restatement_boundaries(s):
    conn = research_copy(s)
    cases = [
        ("TSBI", 2023, 3, date(2024, 5, 10), "net_income_m", 20.44, "before Tisbury Industries restated its 2023 Q3 profit as a loss on 13 May 2024"),
        ("TSBI", 2023, 3, date(2024, 5, 13), "net_income_m", -29.44, "the day Tisbury Industries' restatement was published"),
        ("FXTA", 2022, 4, date(2023, 11, 17), "net_income_m", 11.81, "before Foxton Aerospace's first restatement of 2022 Q4"),
        ("FXTA", 2022, 4, date(2023, 11, 20), "net_income_m", 6.89, "the day of Foxton Aerospace's first restatement"),
        ("FXTA", 2022, 4, date(2024, 2, 13), "net_income_m", 6.95, "the day of Foxton Aerospace's second restatement"),
    ]
    for ticker, year, quarter, day, column, wanted, when in cases:
        frame = s.call("known_filings", conn, day)
        expect.true(isinstance(frame, pd.DataFrame), "`known_filings` should return a DataFrame.")
        row = row_of(frame, conn, ticker, year, quarter)
        expect.true(row is not None, f"`known_filings(conn, {day!r})` has no row for {ticker} {year} Q{quarter}, which the firm held {when}.")
        expect.close(float(row[column]), wanted, tol=0.005, what=f"{ticker} {year} Q{quarter} `{column}` on {day} ({when})")


@check(
    "point_in_time on 28 June 2024: every listed company, its last close, trailing-year flows and latest balances",
    concept="fin.point_in_time_fundamentals",
    feedback="Rows: every company with `listed_on` on or before the day and no `delisted_on` on or before it. "
    "Close: the last one on or before the day. Flows: the sum over the latest quarter known that day and the "
    "three before it. Balances: the latest quarter known. Money stays in the reporting currency.",
)
def pit_real_day(s):
    conn = research_copy(s)
    pit_of(s, conn, date(2024, 6, 28))


@check(
    "Delisted companies are there until the day they go; new listings appear on their listing day with their prospectus",
    category="edge",
    concept="sql.point_in_time",
    feedback="A company is listed on day d when `listed_on <= d` and `delisted_on` is NULL or after d. A screen of "
    "a past date must include the companies that were listed then, however they ended. A company listing on d "
    "published its prospectus that day, so its history is known on d.",
)
def universe_edges(s):
    conn = research_copy(s)
    before = s.call("point_in_time", conn, date(2024, 1, 30))
    expect.true(isinstance(before, pd.DataFrame), "`point_in_time` should return a DataFrame.")
    expect.true("BRRR" in before.index, "Borrowdale REIT (BRRR) was delisted on 31 January 2024, so it was listed on 30 January and must be in `point_in_time(conn, date(2024, 1, 30))`.")
    on = s.call("point_in_time", conn, date(2024, 1, 31))
    expect.true("BRRR" not in on.index, "Borrowdale REIT (BRRR) was delisted on 31 January 2024: it is not listed that day.")
    expect.true("ACKM" not in s.call("point_in_time", conn, date(2024, 2, 27)).index, "Acklam Mining (ACKM) listed on 28 February 2024; it is not in the universe the day before.")
    listed = s.call("point_in_time", conn, date(2024, 2, 28))
    expect.true("ACKM" in listed.index, "Acklam Mining (ACKM) listed on 28 February 2024 and must be in the universe that day.")
    wanted = ref_point_in_time(conn, date(2024, 2, 28)).loc["ACKM"]
    for column in ["period_end", "revenue_m", "net_income_m", "close"]:
        got = listed.loc["ACKM", column]
        if column == "period_end":
            expect.true(pd.Timestamp(got) == wanted[column], f"ACKM's `period_end` on its listing day should be {wanted[column].date()} (its prospectus), not {got}.")
        else:
            expect.close(float(got), float(wanted[column]), rel=1e-9, what=f"point_in_time(conn, date(2024, 2, 28)).loc['ACKM', '{column}']")


@check(
    "A trailing year with a quarter not yet known, or never filed, is undefined, never a sum of fewer quarters",
    category="edge",
    concept="ds.missing_data",
    feedback="The trailing year is the latest known quarter and the three quarters immediately before it. If any "
    "of them is not known on the day (filed late, after the next quarter, or never filed), the sum is NaN. "
    "Taking 'the four latest quarters you have' silently spans more than a year.",
)
def trailing_gaps(s):
    conn = research_copy(s)
    early = s.call("point_in_time", conn, date(2024, 3, 18))
    expect.true(isinstance(early, pd.DataFrame) and "WGTF" in early.index, "`point_in_time(conn, date(2024, 3, 18))` should include Wigton Fuels (WGTF).")
    row = early.loc["WGTF"]
    expect.true(
        math.isnan(float(row["revenue_m"])),
        "On 18 March 2024 Wigton Fuels (WGTF) had published 2023 Q4 (on 15 March) but not 2023 Q3 (20 March), so its "
        f"trailing revenue is undefined that day; `revenue_m` is {_show(row['revenue_m'])}.",
    )
    expect.close(float(row["total_equity_m"]), 2221.81, tol=0.005, what="WGTF `total_equity_m` on 2024-03-18 (from 2023 Q4)")
    later = s.call("point_in_time", conn, date(2024, 3, 20)).loc["WGTF"]
    expect.close(float(later["revenue_m"]), round(457.89 + 426.68 + 441.82 + 468.84, 2), tol=0.005, what="WGTF `revenue_m` on 2024-03-20, 2023 Q1 to Q4")
    for day in (date(2024, 8, 30), date(2025, 6, 2)):
        pit_of(s, conn, day)


@check(
    "Hidden check: a small invented database of awkward cases",
    hidden=True,
    category="edge",
    concept="fin.point_in_time_fundamentals",
    feedback="Re-read the rules for the boundaries. A filing, a listing or a restatement dated the day itself "
    "counts that day; a delisting dated the day itself does not. A day may be a weekend. A company with no "
    "filing or no price yet keeps its row. A balance missing in the latest quarter is missing, not taken from "
    "an earlier one, and a quarter that was never filed leaves every trailing sum that needs it undefined.",
)
def invented_cases(s):
    conn = invented_database()
    s.call("add_pit_layer", conn)
    for day in (INVENTED_DAY, date(2024, 8, 16)):
        label = f"on a small invented database, for a day like {day.strftime('%A')}"
        result = s.call("known_filings", conn, day)
        check_frame(result, ref_known_filings(conn, day), f"known_filings ({label})", label=known_label(ref_known_filings(conn, day), conn))
        result = s.call("point_in_time", conn, day)
        check_frame(result, ref_point_in_time(conn, day), f"point_in_time ({label})", index_name="ticker")


@check(
    "Hidden check: other days on the real database, either side of publications, restatements and delistings",
    hidden=True,
    concept="sql.point_in_time",
    feedback="Every day must give the answer as it stood that day. Check the day a filing, a restatement or a "
    "delisting takes effect, and the day before, against the rules in the brief: `<=` for what is known and "
    "listed, `<` for a delisting.",
)
def other_real_days(s):
    conn = research_copy(s)
    for day in (date(2023, 3, 1), date(2022, 9, 5), date(2025, 12, 31), date(2026, 10, 30)):
        pit_of(s, conn, day, what="point_in_time on another day")
    known_of(s, conn, date(2022, 11, 28), what="known_filings on another day")


@check(
    "Hidden check: the layer stays right when tomorrow's filings are loaded",
    hidden=True,
    concept="sql.point_in_time",
    feedback="The research database is loaded every day. A layer computed once, as a table copied from today's "
    "filings, is wrong as soon as a new filing or restatement arrives. A view is computed whenever it is "
    "read; a table must be kept up to date by the load itself.",
)
def layer_stays_current(s):
    conn = research_copy(s, name="check_research_load.db")
    cid = conn.execute("SELECT company_id FROM companies WHERE ticker = 'WGTF'").fetchone()[0]
    conn.execute(
        "INSERT INTO filings (company_id, fiscal_year, fiscal_quarter, period_end, published_on, revenue_m, ebitda_m, "
        "net_income_m, free_cash_flow_m, dividends_m, total_equity_m, total_debt_m, cash_m, shares_m) "
        "SELECT company_id, fiscal_year, fiscal_quarter, period_end, '2026-10-31', revenue_m, ebitda_m, 1.0, "
        "free_cash_flow_m, dividends_m, total_equity_m, total_debt_m, cash_m, shares_m FROM filings "
        "WHERE company_id = ? AND fiscal_year = 2026 AND fiscal_quarter = 2", (cid,))
    conn.commit()
    check_view(conn, "After a new filing was loaded,")
    frame = s.call("known_filings", conn, date(2026, 11, 2))
    row = row_of(frame, conn, "WGTF", 2026, 2)
    expect.true(row is not None and abs(float(row["net_income_m"]) - 1.0) < 1e-9,
                "After a restatement published on 31 October 2026 was loaded, `known_filings` two days later should use it.")


@check(
    "point_in_time is quick enough for a two-second screen",
    category="efficiency",
    concept="sql.indexes",
    feedback="The whole screen in part 3 has two seconds. Read each table once and work on whole columns, or let "
    "SQL do the work with indexes that match its joins; a query per company or a loop over 40,000 filings in "
    "Python will not fit.",
)
def pit_speed(s):
    conn = research_copy(s)
    seconds = s.seconds("point_in_time", conn, date(2025, 6, 30), repeat=2)
    expect.true(seconds < 1.5, f"`point_in_time` took {seconds:.2f} s on the full database. It must take under 1.5 s, so that the whole screen fits in two.")

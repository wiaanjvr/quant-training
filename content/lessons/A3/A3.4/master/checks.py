import csv

import pandas as pd

from qcheck import CheckFailed, check, expect, short

AS_AT = "2026-10-30"
COLUMNS = ["client_id", "sector", "value_base", "weight", "target", "active"]
FILES = ["holdings.csv", "securities.csv", "accounts.csv", "clients.csv", "fx_rates.csv", "model_portfolios.csv"]

CARDINALITY = (
    "Count the rows each join should give. Holdings to the master, the register and the client list are "
    "many-to-one and keep 607 rows. The rates must be cut to one date first, or every holding meets every "
    "date. Families to their models is meant to multiply: one row per family per model sector. Joining "
    "exposures to models on the profile alone gives every exposure every target; joining on profile and "
    "sector without the family makes an unheld model sector a row that belongs to no family. Build the "
    "family-by-model-sector rows first, then join them to the exposures on both `client_id` and `sector`, "
    "`how=\"outer\"`, `validate=\"one_to_one\"`."
)


def call(s, *args):
    """Call model_report with copies of the tables; a failure names the call readably."""
    function = s.fn("model_report")
    try:
        return function(*[arg.copy() if isinstance(arg, pd.DataFrame) else arg for arg in args])
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"`model_report(holdings, securities, accounts, clients, fx_rates, models, {args[-1]!r})` raised "
            f"{type(exc).__name__}: {exc}",
            raised=type(exc).__name__,
        ) from None


def report_result(value, what="model_report(...)"):
    if value is None:
        raise CheckFailed(f"`{what}` returned None. Does the function end with `return`?")
    if not isinstance(value, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(value)} ({type(value).__name__}).")
    if list(value.columns) != COLUMNS:
        raise CheckFailed(f"The columns of `{what}` should be exactly {COLUMNS}, in that order; they are {list(value.columns)}.")
    return value


def tables():
    return [pd.read_csv(name) for name in FILES]


def run(s, as_at=AS_AT, **replace):
    given = dict(zip(["holdings", "securities", "accounts", "clients", "fx_rates", "models"], tables()))
    given.update(replace)
    return report_result(call(s, *given.values(), as_at), f'model_report(holdings, securities, accounts, clients, fx_rates, models, "{as_at}")')


# ---- independent reference: csv rows and dicts ---------------------------------------------------------
def read_rows(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def rates_on(as_at):
    rates = {row["currency"]: float(row["usd_per_unit"]) for row in read_rows("fx_rates.csv") if row["date"] == as_at}
    rates["USD"] = 1.0
    return rates


def family_values(as_at=AS_AT):
    """{(client, sector): value in the family's base currency}, straight from the unjoined holdings."""
    rates = rates_on(as_at)
    security = {row["ticker"]: (row["sector"], row["currency"]) for row in read_rows("securities.csv")}
    owner = {row["account_id"]: row["client_id"] for row in read_rows("accounts.csv")}
    base = {row["client_id"]: row["base_currency"] for row in read_rows("clients.csv")}
    values = {}
    for row in read_rows("holdings.csv"):
        client = owner[row["account_id"]]
        sector, currency = security[row["ticker"]]
        key = (client, sector)
        values[key] = values.get(key, 0.0) + float(row["market_value"]) * rates[currency] / rates[base[client]]
    return values


def reference(model_rows=None, as_at=AS_AT):
    values = family_values(as_at)
    totals = {}
    for (client, _), value in values.items():
        totals[client] = totals.get(client, 0.0) + value
    profile = {row["client_id"]: row["risk_profile"] for row in read_rows("clients.csv")}
    model_rows = model_rows if model_rows is not None else read_rows("model_portfolios.csv")
    targets = {}
    for row in model_rows:
        for client, client_profile in profile.items():
            if client_profile == row["risk_profile"]:
                targets[(client, row["sector"])] = float(row["target_weight"])
    result = {}
    for key in set(values) | set(targets):
        value = values.get(key, 0.0)
        weight = value / totals[key[0]]
        target = targets.get(key, 0.0)
        result[key] = (value, weight, target, weight - target)
    return result, totals


def pairs(report):
    return list(zip(report["client_id"], report["sector"]))


# ---- checks -------------------------------------------------------------------------------------------
@check(
    "model_report returns one row per family and sector, with the six columns",
    concept="ds.pandas_dataframe",
    feedback="Each family and sector appears once: the report is a table keyed by the pair. Rows numbered "
    "0, 1, 2, ... come from `ignore_index=True` when you sort.",
)
def shape(s):
    report = run(s)
    keys = pairs(report)
    expect.true(len(keys) == len(set(keys)), f"The report has {len(keys) - len(set(keys))} repeated family and sector pair(s).")
    expect.equal(list(report.index), list(range(len(report))), what="list(report.index)")


@check(
    "Every sector a family holds or its model targets, and no other",
    concept="ds.pandas_merge",
    feedback=CARDINALITY,
)
def coverage(s):
    report = run(s)
    expected, _ = reference()
    keys = pairs(report)
    missing = [key for key in expected if key not in set(keys)]
    extra = [key for key in keys if key not in expected]
    if missing or extra:
        parts = []
        if missing:
            parts.append(f"{len(missing)} expected pair(s) missing, for example {missing[0]}")
        if extra:
            parts.append(f"{len(extra)} unexpected row(s), for example {extra[0]}")
        raise CheckFailed(f"The report should have {len(expected)} rows; it has {len(keys)}: " + "; ".join(parts) + ".")


@check(
    "Within each family, weights sum to one, targets sum to one and active weights to zero",
    category="numerical",
    concept="fin.portfolio_weights",
    feedback="A weight is a share of the family's own total, in its base currency. If the weights sum to "
    "more than one, a join has repeated rows; to less, a join or a missing rate has lost some, which is "
    "usually the US-dollar holdings, because the rates file has no USD row.",
)
def sums(s):
    report = run(s)
    weight, target, active = {}, {}, {}
    for client, w, t, a in zip(report["client_id"], report["weight"], report["target"], report["active"]):
        for store, value in ((weight, w), (target, t), (active, a)):
            if pd.isna(value):
                raise CheckFailed(f"The report has a NaN for {client}. A sector held but not targeted has a target of 0.0, and one targeted but not held a value and weight of 0.0.")
            store[client] = store.get(client, 0.0) + float(value)
    expect.equal(len(weight), 41, what="the number of families in the report")
    for client in sorted(weight):
        expect.close(weight[client], 1.0, tol=1e-9, what=f"the sum of {client}'s weights")
        expect.close(target[client], 1.0, tol=1e-9, what=f"the sum of {client}'s targets")
        expect.close(active[client], 0.0, tol=1e-9, what=f"the sum of {client}'s active weights")


@check(
    "Each row's value, weight, target and active weight",
    category="numerical",
    concept="ds.pandas_groupby",
    feedback="`value_base` is the family's holdings in the sector, each converted with the rates of `as_at`: "
    "market value x rate of the listing currency / rate of the family's base currency. `active` is weight "
    "minus target, so an underweight is negative.",
)
def values(s):
    report = run(s)
    expected, _ = reference()
    for key, value, weight, target, active in zip(pairs(report), report["value_base"], report["weight"], report["target"], report["active"]):
        if key not in expected:
            raise CheckFailed(f"The report has a row for {key}, which the family neither holds nor is targeted in.")
        want = expected[key]
        expect.close(float(value), want[0], tol=0.005, rel=1e-12, what=f"value_base for {key}")
        for name, got, wanted in (("weight", weight, want[1]), ("target", target, want[2]), ("active", active, want[3])):
            expect.close(float(got), wanted, tol=1e-9, what=f"{name} for {key}")


@check(
    "Sorted by family, then by the size of the active weight, largest first",
    concept="ds.pandas_sorting",
    feedback="`sort_values` accepts `key=`, a function that receives each sort column and returns what to "
    "sort by, as `sorted` does (A1.5). Sorting `active` by its absolute value puts an eleven-point "
    "underweight above a five-point overweight; sorting the signed values puts it last.",
)
def order(s):
    report = run(s)
    rows = list(zip(report["client_id"], report["active"]))
    for position, (earlier, later) in enumerate(zip(rows, rows[1:])):
        if earlier[0] > later[0]:
            raise CheckFailed(f"Rows {position} and {position + 1} are out of order: {earlier[0]} comes before {later[0]}.")
        if earlier[0] == later[0] and abs(float(earlier[1])) + 1e-12 < abs(float(later[1])):
            raise CheckFailed(
                f"Rows {position} and {position + 1} are out of order: for {earlier[0]}, an active weight of "
                f"{float(earlier[1]):+.4f} comes before one of {float(later[1]):+.4f}, which is larger in size."
            )


@check(
    "A family whose risk profile has no model stops the report",
    category="edge",
    concept="ds.pandas_filtering",
    feedback="`indicator=True` on the join of families to models marks a family whose profile matched no "
    "model as `left_only`. Without a test, those families quietly get a target of zero in every sector, "
    "and the report shows them overweight in everything they hold. Raise a `ValueError` naming the profile.",
)
def no_model(s):
    holdings, securities, accounts, clients, fx_rates, models = tables()
    partial = models.loc[models["risk_profile"] != "growth"]
    function = s.fn("model_report")
    try:
        result = function(holdings, securities, accounts, clients, fx_rates, partial, AS_AT)
    except ValueError as error:
        expect.true("growth" in str(error), f"The ValueError says {str(error)!r}; it should name the profile without a model, growth.")
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"With no growth model, `model_report` raised {type(exc).__name__}, not ValueError: {exc}") from None
    raise CheckFailed(
        f"With the growth model missing, `model_report` returned a report of "
        f"{len(result) if isinstance(result, pd.DataFrame) else short(result)} rows instead of raising ValueError."
    )


@check(
    "model_report leaves the tables it is given unchanged",
    category="quality",
    concept="ds.pandas_dataframe",
    feedback="Work on the results of `merge` and `groupby`, which are new tables. A column added to an "
    "argument changes the caller's DataFrame.",
)
def inputs_unchanged(s):
    given = tables()
    copies = [frame.copy() for frame in given]
    try:
        s.fn("model_report")(*given, AS_AT)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`model_report` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    for name, before, after in zip(FILES, copies, given):
        try:
            pd.testing.assert_frame_equal(after, before, check_exact=False)
        except AssertionError:
            raise CheckFailed(f"`model_report` changed the table read from {name}.") from None


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="ds.pandas_merge",
    feedback="A hidden run values the same holdings with the rates of another date. Each family's total in "
    "the report must equal its holdings converted directly with that date's rates, for every family: a "
    "join that loses or repeats holdings, a rate taken from the wrong date, or a missing dollar rate all "
    "break the reconciliation.",
)
def reconcile_other_date(s):
    report = run(s, as_at="2026-09-30")
    values = family_values("2026-09-30")
    totals = {}
    for (client, _), value in values.items():
        totals[client] = totals.get(client, 0.0) + value
    got = {}
    for client, value in zip(report["client_id"], report["value_base"]):
        got[client] = got.get(client, 0.0) + float(value)
    expect.equal(sorted(got), sorted(totals), what="the families in the report")
    for client, total in totals.items():
        expect.close(got[client], total, tol=0.01, what=f"the total for {client}")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.pandas_merge",
    feedback="Hidden runs repeat a key that should identify one row: a ticker in the security master, an "
    "account in the register, a family in the client list. Each must make the report raise a ValueError "
    "(pandas' `MergeError` is one) instead of counting holdings twice. `validate=` on every join states "
    "the cardinality you expect and enforces it.",
)
def repeated_keys(s):
    holdings, securities, accounts, clients, fx_rates, models = tables()
    cases = [
        ("securities", pd.concat([securities, securities.loc[securities["ticker"] == "QLN"]], ignore_index=True)),
        ("accounts", pd.concat([accounts, accounts.loc[accounts["account_id"] == "ACC0021"]], ignore_index=True)),
        ("clients", pd.concat([clients, clients.loc[clients["client_id"] == "C012"]], ignore_index=True)),
    ]
    for name, doubled in cases:
        given = {"holdings": holdings, "securities": securities, "accounts": accounts, "clients": clients, "fx_rates": fx_rates, "models": models}
        given[name] = doubled
        try:
            s.fn("model_report")(*given.values(), AS_AT)
        except ValueError:
            continue
        except Exception as exc:  # noqa: BLE001
            raise CheckFailed(f"raised {type(exc).__name__}", raised=type(exc).__name__) from None
        raise CheckFailed(f"no error with a repeated key in {name}")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.pandas_merge",
    feedback="A hidden model targets a sector that no family of its profile holds, and drops one that they "
    "do hold. Every family of that profile needs its own row for the unheld sector (value and weight "
    "0.0, the model's target) and a row for the held sector with a target of 0.0. A join on profile and "
    "sector that leaves out the family cannot produce either for more than one family.",
)
def unheld_model_sector(s):
    models = read_rows("model_portfolios.csv")
    changed = []
    for row in models:
        if row["risk_profile"] == "conservative" and row["sector"] == "Energy":
            changed.append({"risk_profile": "conservative", "sector": "Telecoms", "target_weight": row["target_weight"]})
        else:
            changed.append(row)
    frame = pd.DataFrame(changed)
    frame["target_weight"] = frame["target_weight"].astype(float)
    report = run(s, models=frame)
    expected, _ = reference(changed)
    keys = pairs(report)
    expect.equal(len(keys), len(expected), what="the number of rows")
    expect.true(set(keys) == set(expected), "rows")
    for key, value, weight, target, active in zip(keys, report["value_base"], report["weight"], report["target"], report["active"]):
        want = expected[key]
        expect.close(float(target), want[2], tol=1e-12, what="target")
        expect.close(float(active), want[3], tol=1e-9, what="active")

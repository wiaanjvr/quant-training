from qcheck import CheckFailed, check, expect, short

VERSIONS = [
    {"published": "2025-03-01", "fiscal_year": 2024, "value": 303.31},
    {"published": "2024-03-01", "fiscal_year": 2023, "value": 328.34},
    {"published": "2025-03-01", "fiscal_year": 2023, "value": 328.34},
    {"published": "2026-03-01", "fiscal_year": 2024, "value": 288.10},
    {"published": "2026-03-01", "fiscal_year": 2025, "value": 276.60},
]


def known(s, versions, date):
    out = s.call("as_known", versions, date)
    if not isinstance(out, dict):
        raise CheckFailed(f"`as_known(...)` should return a dict of fiscal year to value; it returned {short(out)}.")
    return out


@check("On the day of the purchase: the figures as first published", concept="fin.point_in_time_fundamentals",
       feedback="On 14 May 2025 the FY2024 accounts had been published (1 March 2025) and the restatement of FY2024 "
                "had not (1 March 2026): the firm knew 303.31.")
def purchase_day(s):
    expect.equal(known(s, VERSIONS, "2025-05-14"), {2023: 328.34, 2024: 303.31}, what='as_known(versions, "2025-05-14")')


@check("Today: the latest version of every year", concept="fin.point_in_time_fundamentals",
       feedback="After 1 March 2026 the restated FY2024 figure replaces the original, and FY2025 exists.")
def today(s):
    expect.equal(known(s, VERSIONS, "2026-10-30"), {2023: 328.34, 2024: 288.10, 2025: 276.60},
                 what='as_known(versions, "2026-10-30")')


@check("Publication day counts, and order of the list does not", category="edge", concept="fin.point_in_time_fundamentals",
       feedback="A version published on the date itself is known that day. Sort by publication date rather than "
                "trusting the order of the list.")
def boundaries(s):
    shuffled = list(reversed(VERSIONS))
    expect.equal(known(s, shuffled, "2026-03-01"), {2023: 328.34, 2024: 288.10, 2025: 276.60},
                 what='as_known(reversed versions, "2026-03-01")')
    expect.equal(known(s, shuffled, "2026-02-28"), {2023: 328.34, 2024: 303.31},
                 what='as_known(reversed versions, "2026-02-28")')


@check("Before anything was published, nothing is known", category="edge", concept="fin.point_in_time_fundamentals",
       feedback="Return an empty dict when no version had been published by the date. Leave the caller's list unchanged.")
def nothing_yet(s):
    expect.equal(known(s, VERSIONS, "2024-02-29"), {}, what='as_known(versions, "2024-02-29")')
    s.expect_no_mutation("as_known", VERSIONS, "2025-05-14")

from qcheck import check, expect, short

ROWS = [("2024-09-30", "2024-11-05", 41.0, 880.0), ("2024-12-31", "2025-03-03", 38.5, 905.0),
        ("2025-03-31", "2025-05-06", 36.0, 921.0), ("2025-06-30", "2025-08-04", 33.5, 940.0),
        ("2024-12-31", "2025-09-15", 12.5, 879.0), ("2025-09-30", "2025-11-04", 30.0, 955.0)]
FILINGS = [{"period_end": p, "published_on": d, "net_income_m": n, "total_equity_m": e} for p, d, n, e in ROWS]


@check("The figure on 29 August 2025", concept="port.quality_factor",
       feedback="Only filings published on or before the date: the latest quarter is June 2025, and the four quarters "
       "from September 2024 to June 2025 are all known.")
def august(s):
    expect.close(s.call("trailing_roe", FILINGS, "2025-08-29"), (41.0 + 38.5 + 36.0 + 33.5) / 940.0, kind="closed_form",
                 what='trailing_roe(filings, "2025-08-29")')


@check("The restatement counts from its publication", concept="port.quality_factor",
       feedback="On 30 September 2025 the December 2024 quarter's restated net income, 12.5m, has replaced the original "
       "38.5m. The latest quarter, and so the equity, is still June 2025.")
def after_restatement(s):
    expect.close(s.call("trailing_roe", FILINGS, "2025-09-30"), (41.0 + 12.5 + 36.0 + 33.5) / 940.0, kind="closed_form",
                 what='trailing_roe(filings, "2025-09-30")')


@check("Fewer than four known quarters: no figure", category="edge", concept="port.quality_factor",
       feedback="On 30 June 2025 only three quarters have been published; on 1 October 2024 none has. Return None rather "
       "than a figure built from less than a year.")
def too_few(s):
    for day in ("2025-06-30", "2024-10-01"):
        got = s.call("trailing_roe", FILINGS, day)
        expect.true(got is None, f'`trailing_roe(filings, "{day}")` should be None, but it is {short(got)}.')


@check("A gap among the latest four: no figure", category="edge", concept="port.quality_factor",
       feedback="If the March 2025 quarter was never filed, the four latest known quarters are not consecutive, and the "
       "trailing figure does not exist.")
def gap(s):
    filings = [f for f in FILINGS if f["period_end"] != "2025-03-31"]
    got = s.call("trailing_roe", filings, "2025-12-31")
    expect.true(got is None, f'With the March 2025 quarter missing, `trailing_roe(filings, "2025-12-31")` should be None, but it is {short(got)}.')

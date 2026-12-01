"""Screener v0's way of working, extended to v1's specification: a list of dicts and plain loops.

It is correct, and it is the benchmark. Screener v1 must give the same answers, and give them faster.

    from screener_v0_loops import to_records, screen_loops

    records = to_records(universe)                  # one dict per company, None where a value is undefined
    ranked = screen_loops(records, ["pe", "roe"], max_pe=20)
    # [("FNM", 1.108...), ("ALD", 0.692...), ..., ("ELB", None), ...]

`screen_loops` returns (ticker, score) pairs in ranked order: highest score first, ties by ticker, then
the companies with no score, by ticker. Converting a DataFrame with `to_records` is slow in its own right;
the benchmark times `screen_loops` alone.
"""

import math

LOWER_IS_BETTER = ["pe", "pb", "ev_ebitda", "debt_to_equity"]
HIGHER_IS_BETTER = ["fcf_yield", "dividend_yield", "roe"]
MAXIMA = {"max_pe": "pe", "max_pb": "pb", "max_ev_ebitda": "ev_ebitda", "max_debt_to_equity": "debt_to_equity"}
MINIMA = {"min_fcf_yield": "fcf_yield", "min_dividend_yield": "dividend_yield", "min_roe": "roe"}


def to_records(universe):
    """A universe DataFrame as v0 records: a list of dicts with a "ticker" key and None for NaN."""
    records = []
    for ticker, row in universe.iterrows():
        record = {"ticker": ticker, "name": row["name"], "sector": row["sector"]}
        for metric in LOWER_IS_BETTER + HIGHER_IS_BETTER:
            value = float(row[metric])
            record[metric] = None if math.isnan(value) else value
        records.append(record)
    return records


def quantile(values, q):
    """The q quantile of a list of numbers, by linear interpolation between the two nearest ranks."""
    ordered = sorted(values)
    position = q * (len(ordered) - 1)
    low = math.floor(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def sector_zscores_loops(records, metric, limits):
    """{ticker: z or None}: winsorised across all records, then standardised within each sector."""
    defined = [record[metric] for record in records if record[metric] is not None]
    if not defined:
        return {record["ticker"]: None for record in records}
    low, high = quantile(defined, limits[0]), quantile(defined, limits[1])

    by_sector = {}
    for record in records:
        if record[metric] is not None:
            clipped = min(max(record[metric], low), high)
            by_sector.setdefault(record["sector"], []).append(clipped)
    statistics = {}
    for sector, values in by_sector.items():
        if len(values) < 2 or min(values) == max(values):
            statistics[sector] = None  # no spread to measure against
            continue
        mean = sum(values) / len(values)
        spread = math.sqrt(sum((value - mean) ** 2 for value in values) / (len(values) - 1))
        statistics[sector] = (mean, spread)

    zscores = {}
    for record in records:
        value = record[metric]
        if value is None or statistics[record["sector"]] is None:
            zscores[record["ticker"]] = None
        else:
            mean, spread = statistics[record["sector"]]
            zscores[record["ticker"]] = (min(max(value, low), high) - mean) / spread
    return zscores


def passes(record, criteria, sectors):
    """True if one record meets every criterion that was given."""
    for argument, metric in MAXIMA.items():
        limit = criteria[argument]
        if limit is not None and (record[metric] is None or record[metric] > limit):
            return False
    for argument, metric in MINIMA.items():
        limit = criteria[argument]
        if limit is not None and (record[metric] is None or record[metric] < limit):
            return False
    if sectors is not None and record["sector"] not in sectors:
        return False
    return True


def screen_loops(records, rank_by, *, max_pe=None, max_pb=None, max_ev_ebitda=None, max_debt_to_equity=None,
                 min_fcf_yield=None, min_dividend_yield=None, min_roe=None, sectors=None, top=None,
                 limits=(0.05, 0.95)):
    """Rank the records that pass every criterion by their sector-relative score: [(ticker, score), ...]."""
    rank_by = list(rank_by)
    known = LOWER_IS_BETTER + HIGHER_IS_BETTER
    if not rank_by or any(metric not in known for metric in rank_by):
        raise ValueError(f"rank_by must name one or more of {known}, not {rank_by!r}")
    criteria = {
        "max_pe": max_pe, "max_pb": max_pb, "max_ev_ebitda": max_ev_ebitda,
        "max_debt_to_equity": max_debt_to_equity, "min_fcf_yield": min_fcf_yield,
        "min_dividend_yield": min_dividend_yield, "min_roe": min_roe,
    }

    # Scores come from the whole universe, before any criterion is applied.
    zscores = {metric: sector_zscores_loops(records, metric, limits) for metric in rank_by}
    scored, unscored = [], []
    for record in records:
        if not passes(record, criteria, sectors):
            continue
        ticker = record["ticker"]
        parts = []
        for metric in rank_by:
            z = zscores[metric][ticker]
            if z is None:
                parts = None
                break
            parts.append(-z if metric in LOWER_IS_BETTER else z)
        if parts is None:
            unscored.append((ticker, None))
        else:
            scored.append((ticker, sum(parts) / len(parts)))

    # sorted() is stable: order by ticker first, then by score, and equal scores keep ticker order.
    scored = sorted(sorted(scored), key=lambda pair: pair[1], reverse=True)
    ranked = scored + sorted(unscored)
    return ranked if top is None else ranked[:top]

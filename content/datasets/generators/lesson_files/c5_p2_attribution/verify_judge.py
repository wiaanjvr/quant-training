"""Run alternative correct and plausible incorrect C5.P2 submissions through assessment.judge."""

from __future__ import annotations

from app.content.loader import get_store
from app.engine import assessment
from app.engine.executor import get_executor


PART1_ALT = r'''

def _loop_brinson(rows):
    required = {"sector", "portfolio_weight", "benchmark_weight", "portfolio_local_return", "benchmark_local_return"}
    if not required <= set(rows.columns):
        raise ValueError("missing columns")
    if abs(float(rows["portfolio_weight"].sum()) - 1.0) > 1e-9:
        raise ValueError("portfolio weights must sum to one")
    if abs(float(rows["benchmark_weight"].sum()) - 1.0) > 1e-9:
        raise ValueError("benchmark weights must sum to one")
    sectors = sorted(set(rows["sector"]))
    data = {}
    for sector in sectors:
        group = rows.loc[rows["sector"] == sector]
        wp = float(group["portfolio_weight"].sum())
        wb = float(group["benchmark_weight"].sum())
        if wp <= 0 or wb <= 0:
            raise ValueError("every group needs positive weights")
        rp = float((group["portfolio_weight"] * group["portfolio_local_return"]).sum() / wp)
        rb = float((group["benchmark_weight"] * group["benchmark_local_return"]).sum() / wb)
        data[sector] = (wp, wb, rp, rb)
    benchmark = sum(v[1] * v[3] for v in data.values())
    portfolio = sum(v[0] * v[2] for v in data.values())
    values = {"allocation": [], "selection": [], "interaction": []}
    for sector in sectors:
        wp, wb, rp, rb = data[sector]
        values["allocation"].append((wp - wb) * (rb - benchmark))
        values["selection"].append(wb * (rp - rb))
        values["interaction"].append((wp - wb) * (rp - rb))
    return {
        "portfolio_return": portfolio,
        "benchmark_return": benchmark,
        "active_return": portfolio - benchmark,
        "effects": pd.DataFrame(values, index=sectors),
    }


def brinson_attribution(rows):
    return _loop_brinson(rows)
'''


PART2_ALT = r'''

def _loop_base(rows, fx):
    local = brinson_attribution(rows)
    if fx["currency"].duplicated().any():
        raise ValueError("duplicate FX currency")
    if (fx[["start_usd_per_unit", "end_usd_per_unit"]] <= 0).any().any():
        raise ValueError("positive rates required")
    moves = {}
    for row in fx.itertuples():
        moves[row.currency] = row.end_usd_per_unit / row.start_usd_per_unit - 1
    if "USD" in moves and abs(moves["USD"]) > 1e-12:
        raise ValueError("USD must not move")
    if not set(rows["currency"]) <= set(moves):
        raise ValueError("missing FX")
    converted = []
    for row in rows.itertuples():
        move = moves[row.currency]
        converted.append((
            row.sector,
            row.portfolio_weight * ((1 + row.portfolio_local_return) * (1 + move) - 1),
            row.benchmark_weight * ((1 + row.benchmark_local_return) * (1 + move) - 1),
            row.portfolio_weight * row.portfolio_local_return,
            row.benchmark_weight * row.benchmark_local_return,
        ))
    p_total = sum(x[1] for x in converted)
    b_total = sum(x[2] for x in converted)
    effects = local["effects"].copy()
    currency = {}
    for sector in sorted(set(rows["sector"])):
        mine = [x for x in converted if x[0] == sector]
        base_active = sum(x[1] - x[2] for x in mine)
        local_active = sum(x[3] - x[4] for x in mine)
        currency[sector] = base_active - local_active
    effects["currency"] = pd.Series(currency)
    return {
        "portfolio_return": p_total,
        "benchmark_return": b_total,
        "active_return": p_total - b_total,
        "effects": effects,
        "fx_returns": pd.Series(moves).sort_index(),
    }


def base_attribution(rows, fx):
    return _loop_base(rows, fx)
'''


PART3_ALT = r'''

def _reference_link(periods, columns):
    if not columns:
        raise ValueError("at least one effect")
    frame = periods.sort_index()
    if any(abs(frame[list(columns)].sum(axis=1) - frame["active_return"]) > 1e-10):
        raise ValueError("effects do not reconcile")
    cumulative = np.zeros((len(frame), len(columns)))
    portfolio_growth = 1.0
    previous = np.zeros(len(columns))
    for i, (_, row) in enumerate(frame.iterrows()):
        previous = previous * (1 + row["benchmark_return"]) + portfolio_growth * row[list(columns)].to_numpy(float)
        cumulative[i] = previous
        portfolio_growth *= 1 + row["portfolio_return"]
    return pd.DataFrame(cumulative, index=frame.index, columns=columns)


def link_effects(periods, columns):
    return _reference_link(periods, columns)
'''


REVIEW_ALT = r'''

def quick_brinson(portfolio_weights, benchmark_weights, portfolio_returns, benchmark_returns):
    wp = list(map(float, portfolio_weights))
    wb = list(map(float, benchmark_weights))
    rp = list(map(float, portfolio_returns))
    rb = list(map(float, benchmark_returns))
    total = sum(w * r for w, r in zip(wb, rb))
    allocation = sum((p - b) * (r - total) for p, b, r in zip(wp, wb, rb))
    selection = sum(b * (p - r) for b, p, r in zip(wb, rp, rb))
    interaction = sum((p - b) * (pr - br) for p, b, pr, br in zip(wp, wb, rp, rb))
    return {"allocation": allocation, "selection": selection, "interaction": interaction}
'''


def judged(store, executor, challenge, code, label, should_pass):
    report = assessment.judge(store, executor, challenge, code)
    passed = bool(report["passed"])
    status = report["execution"]["status"]
    failures = [item["id"] for item in report["checks"] if not item["passed"]]
    print(f"{label}: {'PASS' if passed else 'FAIL'} status={status} failed={','.join(failures) or '-'}")
    if report["internal_error"]:
        raise AssertionError(f"{label}: internal error {report['internal_error']}")
    if status != "ok" and should_pass:
        raise AssertionError(f"{label}: execution error {report['execution']['error']}")
    if passed != should_pass:
        raise AssertionError(f"{label}: expected passed={should_pass}, got {passed}")


def main() -> None:
    store = get_store()
    executor = get_executor()
    executor.warm()
    challenges = {
        key: store.challenges[key]
        for key in (
            "C5.P2.part1",
            "C5.P2.part2",
            "C5.P2.part3",
            "R.c5_p2_brinson_lunch_brief",
        )
    }

    alternatives = {
        "C5.P2.part1": PART1_ALT,
        "C5.P2.part2": PART2_ALT,
        "C5.P2.part3": PART3_ALT,
        "R.c5_p2_brinson_lunch_brief": REVIEW_ALT,
    }
    for challenge_id, snippet in alternatives.items():
        judged(store, executor, challenges[challenge_id], challenges[challenge_id].solution + snippet,
               f"{challenge_id} alternative", True)

    p1 = challenges["C5.P2.part1"].solution + PART1_ALT
    wrong_part1 = [
        (
            "drops interaction",
            p1 + r'''
def brinson_attribution(rows):
    got = _loop_brinson(rows)
    got["effects"]["interaction"] = 0.0
    return got
''',
        ),
        (
            "uses portfolio returns for allocation",
            p1 + r'''
def brinson_attribution(rows):
    got = _loop_brinson(rows)
    group = rows.groupby("sector")["portfolio_weight"].sum().sort_index()
    benchmark = rows.groupby("sector").apply(lambda g: (g.portfolio_weight * g.portfolio_local_return).sum() / g.portfolio_weight.sum())
    got["effects"]["allocation"] = (group - rows.groupby("sector")["benchmark_weight"].sum().sort_index()) * (benchmark - got["benchmark_return"])
    return got
''',
        ),
        (
            "accepts unbudgeted weights",
            p1 + r'''
_strict_brinson = brinson_attribution
def brinson_attribution(rows):
    clean = rows.copy()
    clean["portfolio_weight"] = clean["portfolio_weight"] / clean["portfolio_weight"].sum()
    return _strict_brinson(clean)
''',
        ),
    ]

    p2 = challenges["C5.P2.part2"].solution + PART2_ALT
    wrong_part2 = [
        (
            "adds local and FX returns",
            p2 + r'''
def base_attribution(rows, fx):
    got = _loop_base(rows, fx)
    moves = got["fx_returns"]
    p = float((rows["portfolio_weight"] * (rows["portfolio_local_return"] + rows["currency"].map(moves))).sum())
    b = float((rows["benchmark_weight"] * (rows["benchmark_local_return"] + rows["currency"].map(moves))).sum())
    gap = got["active_return"] - (p - b)
    got.update(portfolio_return=p, benchmark_return=b, active_return=p-b)
    got["effects"].loc["Financials", "currency"] -= gap
    return got
''',
        ),
        (
            "omits the currency line",
            p2 + r'''
def base_attribution(rows, fx):
    got = _loop_base(rows, fx)
    got["effects"]["currency"] = 0.0
    return got
''',
        ),
        (
            "silently deduplicates FX",
            p2 + r'''
def base_attribution(rows, fx):
    return _loop_base(rows, fx.drop_duplicates("currency"))
''',
        ),
    ]

    p3 = challenges["C5.P2.part3"].solution + PART3_ALT
    wrong_part3 = [
        (
            "adds components without compounding",
            p3 + r'''
def link_effects(periods, columns):
    data = periods.sort_index()
    return data[columns].cumsum()
''',
        ),
        (
            "hides residual in alpha",
            p3 + r'''
_correct_factor = factor_attribution
def factor_attribution(periods, factors):
    got = _correct_factor(periods, factors)
    got["period_effects"]["alpha"] += got["period_effects"]["residual"]
    got["period_effects"]["residual"] = 0.0
    return got
''',
        ),
        (
            "returns months in input order",
            p3 + r'''
_correct_timeline = attribute_timeline
def attribute_timeline(rows, fx):
    return _correct_timeline(rows.iloc[::-1], fx.iloc[::-1]).sort_index(ascending=False)
''',
        ),
    ]

    review = challenges["R.c5_p2_brinson_lunch_brief"].solution + REVIEW_ALT
    wrong_review = [
        (
            "drops interaction",
            review + r'''
def quick_brinson(portfolio_weights, benchmark_weights, portfolio_returns, benchmark_returns):
    wp, wb = np.asarray(portfolio_weights, float), np.asarray(benchmark_weights, float)
    rp, rb = np.asarray(portfolio_returns, float), np.asarray(benchmark_returns, float)
    total = wb @ rb
    return {"allocation": float(((wp-wb)*(rb-total)).sum()), "selection": float((wb*(rp-rb)).sum()), "interaction": 0.0}
''',
        ),
        (
            "uses portfolio weights for selection",
            review + r'''
def quick_brinson(portfolio_weights, benchmark_weights, portfolio_returns, benchmark_returns):
    wp, wb = np.asarray(portfolio_weights, float), np.asarray(benchmark_weights, float)
    rp, rb = np.asarray(portfolio_returns, float), np.asarray(benchmark_returns, float)
    total = wb @ rb
    return {"allocation": float(((wp-wb)*(rb-total)).sum()), "selection": float((wp*(rp-rb)).sum()),
            "interaction": float(((wp-wb)*(rp-rb)).sum())}
''',
        ),
        (
            "uses portfolio returns rather than the difference for selection",
            review + r'''
def quick_brinson(portfolio_weights, benchmark_weights, portfolio_returns, benchmark_returns):
    wp, wb = np.asarray(portfolio_weights, float), np.asarray(benchmark_weights, float)
    rp, rb = np.asarray(portfolio_returns, float), np.asarray(benchmark_returns, float)
    total = wb @ rb
    return {"allocation": float(((wp-wb)*(rb-total)).sum()), "selection": float((wb*rp).sum()),
            "interaction": float(((wp-wb)*(rp-rb)).sum())}
''',
        ),
    ]

    for challenge_id, cases in (
        ("C5.P2.part1", wrong_part1),
        ("C5.P2.part2", wrong_part2),
        ("C5.P2.part3", wrong_part3),
        ("R.c5_p2_brinson_lunch_brief", wrong_review),
    ):
        for label, code in cases:
            judged(store, executor, challenges[challenge_id], code, f"{challenge_id} wrong: {label}", False)


if __name__ == "__main__":
    main()

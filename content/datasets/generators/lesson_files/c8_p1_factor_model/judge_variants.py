"""Run one alternative correct and three plausible wrong C8.P1 submissions per assessment.

Run from the backend:
    uv run python ../content/datasets/generators/lesson_files/c8_p1_factor_model/judge_variants.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("QUANTUM_DEBUG", "1")

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "backend"))

from app.content.loader import get_store  # noqa: E402
from app.engine import assessment  # noqa: E402
from app.engine.executor import get_executor  # noqa: E402


IDS = [
    "C8.P1.part1",
    "C8.P1.part2",
    "C8.P1.part3",
    "R.c8_p1_publication_cut",
    "R.c8_p1_costed_active",
    "R.c8_p1_test_windows",
]


def must_replace(source, old, new, label):
    if old not in source:
        raise RuntimeError(f"{label}: replacement target not found: {old!r}")
    return source.replace(old, new)


def alternatives():
    return {
        "C8.P1.part1": r'''
# Alternative point-in-time join: per-date left joins and group transforms rather than
# accumulating explicit sector loops.
def point_in_time_score(panel, founders):
    output = []
    for day in sorted(pd.to_datetime(panel["date"].unique())):
        base = panel.loc[pd.to_datetime(panel["date"]) == day, ["date", "company_id", "sector"]].copy()
        known = founders.loc[pd.to_datetime(founders["published_on"]) <= day].copy()
        known = known.sort_values(["effective_on", "published_on"]).drop_duplicates("company_id", keep="last")
        family = base.merge(
            known[["company_id", "founder_stake"]], on="company_id", how="left"
        )
        family = family[family["founder_stake"].gt(0)].copy()
        clipped = family.groupby("date")["founder_stake"].transform(
            lambda x: x.clip(np.percentile(x, 1), np.percentile(x, 99))
        )
        family["x"] = clipped
        family["score"] = family.groupby(["date", "sector"])["x"].transform(
            lambda x: (x - x.mean()) / x.std(ddof=1) if len(x) >= 5 else np.nan
        )
        output.append(family.loc[family["score"].notna(), ["date", "company_id", "score"]])
    return pd.concat(output).sort_values(["date", "company_id"]).reset_index(drop=True)
''',
        "C8.P1.part2": r'''
# Alternative quintile boundary: integer bins from first-ranked positions.
def factor_targets(panel):
    data = panel.loc[panel["score"].notna(), ["date", "company_id", "score"]].sort_values(
        ["date", "company_id"]
    ).copy()
    rank = data.groupby("date")["score"].rank(method="first")
    data["quintile"] = data.groupby("date")["score"].transform(
        lambda score: np.searchsorted(
            np.quantile(score.rank(method="first"), [0.2, 0.4, 0.6, 0.8]),
            score.rank(method="first").to_numpy(),
            side="left",
        ) + 1
    )
    selected = data.loc[data["quintile"] == 5].copy()
    selected["weight"] = 1 / selected.groupby("date")["company_id"].transform("count")
    return selected[["date", "company_id", "weight"]].reset_index(drop=True)
''',
        "C8.P1.part3": r'''
# Alternative p-value form, using the t CDF instead of its survival function.
def adjust_p(active_t, n, trials=1):
    if n <= 2:
        raise ValueError("At least three observations are required.")
    if not isinstance(trials, int) or isinstance(trials, bool) or trials < 1:
        raise ValueError("trials must be a positive integer.")
    probability = 2 * (1 - stats.t.cdf(abs(active_t), n - 1))
    return float(min(1.0, probability * trials))
''',
        "R.c8_p1_publication_cut": r'''
# Alternative tie-breaking: a stable lexicographic sort followed by drop_duplicates.
def stake_in_force(founders, as_of):
    known = pd.DataFrame(founders[pd.to_datetime(founders["published_on"]) <= pd.to_datetime(as_of)])
    state = known.sort_values(
        ["company_id", "effective_on", "published_on"], kind="stable"
    ).drop_duplicates("company_id", keep="last")
    return state.set_index("company_id")["founder_stake"].sort_index().rename("founder_stake")
''',
        "R.c8_p1_costed_active": r'''
# Alternative alignment: rename and join the dated inputs explicitly.
def costed_active(portfolio_gross, benchmark_gross, portfolio_turnover, benchmark_turnover, cost_bps=25.0):
    if cost_bps < 0:
        raise ValueError("Trading costs cannot be negative.")
    table = pd.concat(
        [portfolio_gross.rename("pg"), benchmark_gross.rename("bg"),
         portfolio_turnover.rename("pt"), benchmark_turnover.rename("bt")], axis=1
    ).dropna().sort_index()
    table["pn"] = table["pg"] - table["pt"] * (cost_bps / 10000)
    table["bn"] = table["bg"] - table["bt"] * (cost_bps / 10000)
    return (table["pn"] - table["bn"]).rename("active_net")
''',
        "R.c8_p1_test_windows": r'''
# Alternative loop: a while loop over a sorted unique DatetimeIndex.
def test_windows(dates, train=24, test=6):
    if (
        not isinstance(train, int) or isinstance(train, bool)
        or not isinstance(test, int) or isinstance(test, bool)
        or train < 1 or test < 1
    ):
        raise ValueError("train and test must be positive integers.")
    ordered = pd.Index(pd.to_datetime(dates)).drop_duplicates().sort_values()
    start = 0
    result = []
    while start + train + test <= len(ordered):
        result.append((ordered[start:start + train], ordered[start + train:start + train + test]))
        start += test
    return result
''',
    }


def wrong_variants(solution, challenge_id):
    if challenge_id == "C8.P1.part1":
        return [
            must_replace(
                solution,
                'founders.loc[founders["published_on"] <= day]',
                'founders.loc[founders["effective_on"] <= day]',
                "part1 effective-date trap",
            ),
            must_replace(
                solution,
                'one_day["founder_stake"].quantile([0.01, 0.99])',
                "pd.Series([0.0, 1.0])",
                "part1 unwinsorised",
            ),
            must_replace(
                solution,
                "values.std(ddof=1)",
                "values.std(ddof=0)",
                "part1 population standard deviation",
            ),
        ]
    if challenge_id == "C8.P1.part2":
        return [
            must_replace(
                solution,
                "cost_bps=cost_bps,",
                "cost_bps=0.0,",
                "part2 ignored costs",
            ),
            must_replace(
                solution,
                'pd.qcut(\n            score.rank(method="first"), 5, labels=False\n        )',
                'pd.qcut(\n            score.rank(method="first"), 4, labels=False\n        )',
                "part2 wrong quantile count",
            ),
            must_replace(
                solution,
                "periods_per_year=12,",
                "periods_per_year=252,",
                "part2 daily annualisation",
            ),
        ]
    if challenge_id == "C8.P1.part3":
        return [
            must_replace(
                solution,
                "range(0, len(data) - train - test + 1, test)",
                "range(0, len(data) - train - test + 1, 1)",
                "part3 overlapping tests",
            ),
            must_replace(
                solution,
                "data.iloc[-months:]",
                "data.iloc[:months]",
                "part3 development as holdout",
            ),
            must_replace(
                solution,
                "min(1.0, trials * raw)",
                "raw",
                "part3 multiple testing ignored",
            ),
        ]
    if challenge_id == "R.c8_p1_publication_cut":
        return [
            must_replace(
                solution,
                'pd.to_datetime(founders["published_on"]) <= pd.to_datetime(as_of)',
                'pd.to_datetime(founders["effective_on"]) <= pd.to_datetime(as_of)',
                "review1 effective-date trap",
            ),
            must_replace(
                solution,
                ".tail(1)",
                ".head(1)",
                "review1 oldest state",
            ),
            must_replace(
                solution,
                'known.sort_values(["effective_on", "published_on"])\n        .groupby("company_id", sort=False)',
                'known\n        .groupby("company_id", sort=False)',
                "review1 row-order-dependent state",
            ),
        ]
    if challenge_id == "R.c8_p1_costed_active":
        return [
            must_replace(solution, "10_000", "100", "review2 percentage costs"),
            must_replace(
                solution,
                'return (portfolio_net - benchmark_net).rename("active_net")',
                'return (portfolio_net - rows["benchmark"]).rename("active_net")',
                "review2 gross benchmark",
            ),
            must_replace(
                solution,
                'if cost_bps < 0:\n        raise ValueError',
                'if False and cost_bps < 0:\n        raise ValueError',
                "review2 negative cost",
            ),
        ]
    if challenge_id == "R.c8_p1_test_windows":
        return [
            must_replace(
                solution,
                ".drop_duplicates().sort_values()",
                ".sort_values()",
                "review3 duplicate dates counted",
            ),
            must_replace(
                solution,
                "len(ordered) - train - test + 1, test)",
                "len(ordered) - train - test + 1, 1)",
                "review3 overlapping blocks",
            ),
            must_replace(
                solution,
                "ordered[start : start + train]",
                "ordered[: start + train]",
                "review3 expanding window",
            ),
        ]
    raise KeyError(challenge_id)


def failed_ids(report):
    return [
        str(check["id"])
        for check in report["checks"]
        if not check["passed"]
    ]


def main():
    store = get_store()
    problems = [
        problem
        for problem in store.problems
        if "C8.P1" in problem or "c8_p1" in problem
    ]
    if problems:
        raise SystemExit("\n".join(problems))
    executor = get_executor()
    executor.warm()
    alt = alternatives()
    total_correct = 0
    total_wrong = 0
    for challenge_id in IDS:
        challenge = store.challenges[challenge_id]
        alternative = challenge.solution + "\n\n" + alt[challenge_id]
        report = assessment.judge(store, executor, challenge, alternative)
        if report["internal_error"] is not None:
            raise RuntimeError(f"{challenge_id} alternative internal error: {report['internal_error']}")
        if not report["passed"]:
            raise AssertionError(
                f"{challenge_id} alternative rejected: {failed_ids(report)}"
            )
        total_correct += 1
        print(f"PASS alternative {challenge_id}")

        for number, source in enumerate(
            wrong_variants(challenge.solution, challenge_id), start=1
        ):
            wrong = assessment.judge(store, executor, challenge, source)
            if wrong["internal_error"] is not None:
                raise RuntimeError(
                    f"{challenge_id} wrong {number} internal error: "
                    f"{wrong['internal_error']}"
                )
            if wrong["passed"]:
                raise AssertionError(
                    f"{challenge_id} wrong variant {number} unexpectedly passed"
                )
            total_wrong += 1
            print(
                f"REJECT wrong {number} {challenge_id}: "
                + ",".join(failed_ids(wrong))
            )
    print(
        f"VERIFIED {total_correct} alternative correct and "
        f"{total_wrong} plausible wrong submissions through assessment.judge."
    )


if __name__ == "__main__":
    main()

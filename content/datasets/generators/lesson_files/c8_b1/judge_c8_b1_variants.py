"""Run one alternative correct solution and three plausible wrong submissions per C8.B1 part."""
from __future__ import annotations

import os
from pathlib import Path
import sys

os.environ.setdefault("QUANTUM_DEBUG", "1")

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "backend"))

from app.content.loader import get_store  # noqa: E402
from app.engine import assessment  # noqa: E402
from app.engine.executor import get_executor  # noqa: E402


store = get_store()
executor = get_executor()
executor.warm()


def challenge_source(challenge_id: str) -> str:
    return store.challenges[challenge_id].solution


def replaced(source: str, old: str, new: str, label: str) -> str:
    if old not in source:
        raise AssertionError(f"{label}: replacement anchor missing")
    changed = source.replace(old, new, 1)
    if changed == source:
        raise AssertionError(f"{label}: replacement made no change")
    return changed


def alt_part1() -> str:
    source = challenge_source("C8.B1.part1")
    old = '''        low, high = family["founder_stake"].quantile([0.01, 0.99])
        family["raw"] = family["founder_stake"].clip(low, high)
        raw = family.groupby("sector", sort=False)["raw"]
        enough = raw.transform("size") >= 5
        family["score"] = ((family["raw"] - raw.transform("mean")) / raw.transform("std")).where(enough)
'''
    new = '''        bounds = family["founder_stake"].quantile([0.01, 0.99])
        family["raw"] = family["founder_stake"].clip(bounds.iloc[0], bounds.iloc[1])
        family["score"] = float("nan")
        for sector, positions in family.groupby("sector", sort=False).groups.items():
            values = family.loc[positions, "raw"]
            if len(values) >= 5:
                family.loc[positions, "score"] = (
                    (values - values.mean()) / values.std(ddof=1)
                ).to_numpy()
'''
    return replaced(source, old, new, "Part 1 alternative")


def alt_part2() -> str:
    source = challenge_source("C8.B1.part2")
    old = '''    quintile = scored.groupby("date")["score"].transform(
        lambda values: pd.qcut(values.rank(method="first"), 5, labels=False) + 1
    )
    chosen = scored.loc[quintile == 5, ["date", "company_id"]].copy()
'''
    new = '''    chosen_rows = []
    for _, block in scored.groupby("date", sort=True):
        ranked = block["score"].rank(method="first")
        fifth = pd.qcut(ranked, 5, labels=False) + 1
        chosen_rows.append(block.loc[fifth == 5, ["date", "company_id"]])
    chosen = pd.concat(chosen_rows, ignore_index=True)
'''
    return replaced(source, old, new, "Part 2 alternative")


def alt_part3() -> str:
    source = challenge_source("C8.B1.part3")
    start = source.index("def _earned(")
    end = source.index("\n\ndef walk_forward", start)
    replacement = '''def _earned(values, train, test, periods_per_year):
    if train < 2 or test < 1 or periods_per_year <= 0 or len(values) < train + test:
        raise ValueError("A complete training and test split is required.")
    frame = pd.DataFrame(values)
    rows = []
    for start in range(0, len(frame) - train - test + 1, test):
        block = frame.iloc[start:start + train]
        sd = block.std(ddof=1)
        score = block.mean() / sd
        eligible = score[np.isfinite(score) & (sd > 1e-14)]
        if eligible.empty:
            raise ValueError("No training window contains an eligible strategy.")
        choice = int(eligible.idxmax())
        rows.append(frame.iloc[start + train:start + train + test, choice].to_numpy(float))
    earned = np.concatenate(rows)
    return float(earned.mean() / earned.std(ddof=1) * math.sqrt(periods_per_year))
'''
    return source[:start] + replacement + source[end:]


def alt_published_state() -> str:
    source = challenge_source("R.c8_b1_published_state")
    old = '''    rows = []
    for date, block in panel.sort_values(["date", "company_id"]).groupby("date"):
        known = (
            facts.loc[facts["published_on"] <= date]
            .sort_values(["effective_on", "published_on"])
            .drop_duplicates("company_id", keep="last")
            .set_index("company_id")["founder_stake"]
        )
        rows.append(
            block[["date", "company_id"]]
            .assign(founder_stake=block["company_id"].map(known))
            .sort_values("company_id")
        )
    return pd.concat(rows, ignore_index=True)[["date", "company_id", "founder_stake"]]
'''
    new = '''    output = panel[["date", "company_id"]].copy()
    output["founder_stake"] = pd.NA
    for day in sorted(pd.to_datetime(panel["date"]).unique()):
        mask = pd.to_datetime(panel["date"]) == day
        state = facts.loc[facts["published_on"] <= day].sort_values(
            ["company_id", "effective_on", "published_on"], kind="stable"
        ).drop_duplicates("company_id", keep="last")
        values = state.set_index("company_id")["founder_stake"]
        output.loc[mask, "founder_stake"] = output.loc[mask, "company_id"].map(values)
    return output.sort_values(["date", "company_id"]).reset_index(drop=True)
'''
    return replaced(source, old, new, "published state alternative")


def alt_search_luck() -> str:
    source = challenge_source("R.c8_b1_search_luck")
    old = '''    result = np.empty(trials)
    scale = math.sqrt(periods_per_year)
    for trial in range(trials):
        returns = rng.standard_normal((n_periods, n_strategies))
        result[trial] = np.max(
            returns.mean(axis=0) / returns.std(axis=0, ddof=1) * scale
        )
    return result
'''
    new = '''    sampled = []
    for _ in range(trials):
        matrix = rng.standard_normal((n_periods, n_strategies))
        means = matrix.mean(axis=0)
        deviations = matrix.std(axis=0, ddof=1)
        sampled.append(float((means / deviations).max() * np.sqrt(periods_per_year)))
    return np.asarray(sampled, dtype=float)
'''
    return replaced(source, old, new, "search luck alternative")


def variants() -> dict[str, list[tuple[str, str]]]:
    part1 = challenge_source("C8.B1.part1")
    part2 = challenge_source("C8.B1.part2")
    part3 = challenge_source("C8.B1.part3")
    return {
        "C8.B1.part1": [
            (
                "effective-date state",
                part1.replace(
                    'state = _state(facts, date, "published_on")',
                    'state = _state(facts, date, "effective_on")',
                    1,
                ),
            ),
            (
                "survivor-only universe",
                replaced(
                    part1,
                    "ordered = panel.sort_values([\"date\", \"company_id\"], kind=\"stable\")",
                    'ordered = panel.loc[panel["survivor"]].sort_values(["date", "company_id"], kind="stable")',
                    "Part 1 survivor wrong",
                ),
            ),
            (
                "pooled history standardisation",
                replaced(
                    part1,
                    'family["raw"] = family["founder_stake"].clip(low, high)',
                    'family["raw"] = family["founder_stake"]',
                    "Part 1 pooled wrong",
                ),
            ),
        ],
        "C8.B1.part2": [
            (
                "same-row timing",
                replaced(
                    part2,
                    "run = backtest(weights, returns, risk_free=risk_free, periods_per_year=12)",
                    "run = backtest(weights, returns, lag=0, risk_free=risk_free, periods_per_year=12)",
                    "Part 2 timing wrong",
                ),
            ),
            (
                "ignore costs",
                replaced(
                    part2,
                    "net = run[\"gross\"].sub(cost_at_return, fill_value=0.0)",
                    'net = run["gross"].copy()',
                    "Part 2 cost wrong",
                ),
            ),
            (
                "bottom quintile",
                replaced(
                    part2,
                    "quintile == 5,",
                    "quintile == 1,",
                    "Part 2 target wrong",
                ),
            ),
        ],
        "C8.B1.part3": [
            (
                "independent candidate permutations",
                replaced(
                    part3,
                    "values[rng.permutation(len(values))]",
                    'np.column_stack([rng.permutation(values[:, column]) for column in range(values.shape[1])])',
                    "Part 3 dependent permutations wrong",
                ),
            ),
            (
                "reuse the holdout",
                replaced(
                    part3,
                    "development = variations.iloc[:53].mean() / variations.iloc[:53].std(ddof=1)\nholdout = variations[development.idxmax()].iloc[53:]",
                    "development = variations.mean() / variations.std(ddof=1)\nholdout = variations[development.idxmax()].iloc[53:]",
                    "Part 3 holdout wrong",
                ),
            ),
            (
                "unadjusted selected probability",
                replaced(
                    part3,
                    "return float(stats.norm.cdf(z))",
                    "return 0.999999",
                    "Part 3 DSR wrong",
                ),
            ),
        ],
        "R.c8_b1_published_state": [
            (
                "effective-date cutoff",
                challenge_source("R.c8_b1_published_state").replace(
                    'facts.loc[facts["published_on"] <= date]',
                    'facts.loc[facts["effective_on"] <= date]',
                    1,
                ),
            ),
            (
                "oldest state",
                challenge_source("R.c8_b1_published_state").replace(
                    '.drop_duplicates("company_id", keep="last")',
                    '.drop_duplicates("company_id", keep="first")',
                    1,
                ),
            ),
            (
                "late fact as zero",
                challenge_source("R.c8_b1_published_state").replace(
                    '.assign(founder_stake=block["company_id"].map(known))',
                    '.assign(founder_stake=block["company_id"].map(known).fillna(0.0))',
                    1,
                ),
            ),
        ],
        "R.c8_b1_search_luck": [
            (
                "population deviation",
                challenge_source("R.c8_b1_search_luck").replace(
                    "returns.std(axis=0, ddof=1)",
                    "returns.std(axis=0, ddof=0)",
                    1,
                ),
            ),
            (
                "unannualised maximum",
                challenge_source("R.c8_b1_search_luck").replace(
                    "* scale",
                    "",
                    1,
                ),
            ),
            (
                "global random state",
                challenge_source("R.c8_b1_search_luck").replace(
                    "returns = rng.standard_normal((n_periods, n_strategies))",
                    "returns = np.random.standard_normal((n_periods, n_strategies))",
                    1,
                ),
            ),
        ],
    }


alternatives = {
    "C8.B1.part1": alt_part1(),
    "C8.B1.part2": alt_part2(),
    "C8.B1.part3": alt_part3(),
    "R.c8_b1_published_state": alt_published_state(),
    "R.c8_b1_search_luck": alt_search_luck(),
}
for challenge_id, source in alternatives.items():
    report = assessment.judge(store, executor, store.challenges[challenge_id], source)
    assert report["execution"]["status"] == "ok", report["execution"]
    assert report["internal_error"] is None, report["internal_error"]
    assert report["passed"], [
        (check["id"], check["message"])
        for check in report["checks"]
        if not check["passed"]
    ]
    print(f"PASS alternative {challenge_id}")

for challenge_id, submissions in variants().items():
    for label, source in submissions:
        report = assessment.judge(store, executor, store.challenges[challenge_id], source)
        assert report["execution"]["status"] == "ok", report["execution"]
        assert report["internal_error"] is None, report["internal_error"]
        assert not report["passed"], f"{challenge_id}: {label} unexpectedly passed"
        failed = [check["id"] for check in report["checks"] if not check["passed"]]
        print(f"REJECT {challenge_id} {label}: {len(failed)} failed checks")

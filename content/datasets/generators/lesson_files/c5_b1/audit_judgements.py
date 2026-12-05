"""Exercise independent correct routes and plausible wrong submissions through assessment.judge."""

from __future__ import annotations

import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "backend"))

from app.content.loader import get_store  # noqa: E402
from app.engine import assessment  # noqa: E402
from app.engine.executor import get_executor  # noqa: E402


def replace_once(source: str, old: str, new: str) -> str:
    if old not in source:
        raise AssertionError(f"expected source fragment not found: {old[:80]!r}")
    return source.replace(old, new, 1)


def swap_function(source: str, name: str, body: str) -> str:
    pattern = rf"(?ms)^def {re.escape(name)}\(.*?\n(?=def |^[a-zA-Z_].*=|^universe =)"
    changed, count = re.subn(pattern, body.rstrip() + "\n\n", source, count=1)
    if count != 1:
        raise AssertionError(f"could not replace {name}")
    return changed


def outcomes(challenge, sources, correct: bool, executor, store) -> list[tuple[str, list[str]]]:
    rows = []
    for label, source in sources:
        report = assessment.judge(store, executor, challenge, source)
        failures = [f"{item['id']}: {item['message']}" for item in report["checks"] if not item["passed"]]
        if correct and not report["passed"]:
            raise AssertionError(f"{challenge.id} correct alternative {label} failed: {failures}")
        if not correct and report["passed"]:
            raise AssertionError(f"{challenge.id} wrong submission {label} passed")
        rows.append((label, failures[:4]))
    return rows


def main() -> None:
    store = get_store()
    executor = get_executor()
    executor.warm()

    part1 = store.challenges["C5.B1.part1"]
    p1 = part1.solution
    p1_precision = replace_once(
        p1,
        """        posterior += tau * S @ P.T @ np.linalg.solve(
            P @ (tau * S) @ P.T + omega,
            views["q"].to_numpy(float) - P @ prior,
        )""",
        """        precision = np.linalg.solve(tau * S, np.eye(len(S))) + P.T @ np.linalg.solve(omega, P)
        right = np.linalg.solve(tau * S, prior) + P.T @ np.linalg.solve(
            omega, views["q"].to_numpy(float)
        )
        posterior = np.linalg.solve(precision, right)""",
    )
    p1_alternative = outcomes(
        part1, [("posterior precision form", p1_precision)], True, executor, store
    )
    p1_wrong = [
        ("no exclusions in equal weight", p1.replace("equal.loc[allowed] = 1 / sum(allowed)", "equal.iloc[:] = 1 / len(tickers)")),
        ("resampling repeats day zero", p1.replace("rows = rng.integers(0, len(values), len(values))",
                                                  "rows = np.zeros(len(values), dtype=int)")),
        ("views counted twice", p1.replace("posterior += tau * S @ P.T", "posterior += 2 * tau * S @ P.T")),
    ]
    p1_judgements = outcomes(part1, p1_wrong, False, executor, store)

    part2 = store.challenges["C5.B1.part2"]
    p2 = part2.solution
    kelly_root = """def fractional_kelly(win_probability, upside_ratio, downside_ratio, fraction=0.25, cap=0.10):
    \"\"\"Fractional log-growth size found from the derivative's root.\"\"\"
    p, up, down = float(win_probability), float(upside_ratio), float(downside_ratio)
    q = 1 - p
    full = p / down - q / up
    if full <= 0 or fraction <= 0:
        return 0.0
    from scipy.optimize import brentq
    derivative = lambda f: p * up / (1 + f * up) - q * down / (1 - f * down)
    upper = min(1 / down * (1 - 1e-10), 1.0)
    root = brentq(derivative, 0.0, upper)
    return float(min(fraction * root, cap))
"""
    p2_root = swap_function(p2, "fractional_kelly", kelly_root)
    p2_alternative = outcomes(part2, [("Kelly root finding", p2_root)], True, executor, store)
    p2_wrong = [
        ("full Kelly instead of a fraction", p2.replace(
            "return float(min(max(full, 0.0) * fraction, cap))",
            "return float(min(max(full, 0.0), cap))",
        )),
        ("tax ignored in the lot objective", p2.replace("rate[owners] + mandate.get(\"tax_rate\", 0.0) * gain",
                                                     "rate[owners] + 0.0 * gain")),
        ("one-off costs ignored", p2.replace("tracking_utility - one_off / float(horizon)", "tracking_utility")),
    ]
    p2_judgements = outcomes(part2, p2_wrong, False, executor, store)

    part3 = store.challenges["C5.B1.part3"]
    p3 = part3.solution
    loop_choice = """def choose_path(paths, mandate, cost_weight=0.40):
    if not 0 <= cost_weight <= 1:
        raise ValueError("cost_weight must be between zero and one")
    rows = [(float(index), row) for index, row in paths.iterrows() if row["one_off"] <= mandate["one_off_budget"]]
    if not rows:
        raise ValueError("infeasible: no transition fits the one-off budget")
    max_cost = max(row["one_off"] for _, row in rows) or 1.0
    max_risk = max(row["tracking_error"] for _, row in rows) or 1.0
    scores = [(cost_weight * row["one_off"] / max_cost
               + (1 - cost_weight) * row["tracking_error"] / max_risk, horizon)
              for horizon, row in rows]
    return float(min(scores)[1])
"""
    p3_loop = swap_function(p3, "choose_path", loop_choice)
    p3_alternative = outcomes(part3, [("scalarisation by explicit loop", p3_loop)], True, executor, store)
    p3_wrong = [
        ("budget applied after selection", p3.replace(
            'eligible = paths[paths["one_off"] <= mandate["one_off_budget"]].copy()', "eligible = paths.copy()"
        )),
        ("risk-free rate omitted", p3.replace("float(risk_free + w @ posterior.reindex(universe.index))",
                                             "float(w @ posterior.reindex(universe.index))")),
        ("always chooses shortest", p3.replace(
            "return float(ranked.index[0])",
            "return float(eligible.index.min())",
        )),
    ]
    p3_judgements = outcomes(part3, p3_wrong, False, executor, store)

    review_kkt = store.challenges["R.c5_b1_kkt_mandate"]
    k = review_kkt.solution
    k_wrong = [
        ("equal weights", k.replace("return pd.Series(w.value, index=cov.index)",
                                    "return pd.Series([1 / n] * n, index=cov.index)")),
        ("cap omitted", k.replace("w >= 0, w <= cap", "w >= 0")),
        ("infeasibility hidden", k.replace('raise ValueError("infeasible: n assets cannot sum to one under this cap")',
                                            "return pd.Series([0.0] * n, index=cov.index)")),
    ]
    k_judgements = outcomes(review_kkt, k_wrong, False, executor, store)

    review_tax = store.challenges["R.c5_b1_tax_lots"]
    tax = review_tax.solution
    tax_wrong = [
        ("FIFO", tax.replace('lots.sort_values("cost", ascending=False)', 'lots.sort_values("acquired")')),
        ("tax on negative gains", tax.replace('(price - keyed["cost"]).clip(lower=0)', '(price - keyed["cost"])')),
        ("short book accepted", tax.replace(
            'raise ValueError("infeasible: the lots do not hold enough shares")', "pass"
        )),
    ]
    tax_judgements = outcomes(review_tax, tax_wrong, False, executor, store)

    print("CORRECT ALTERNATIVES")
    for rows in (p1_alternative, p2_alternative, p3_alternative):
        print(rows)
    print("WRONG SUBMISSIONS")
    for challenge, rows in (
        (part1.id, p1_judgements),
        (part2.id, p2_judgements),
        (part3.id, p3_judgements),
        (review_kkt.id, k_judgements),
        (review_tax.id, tax_judgements),
    ):
        print(challenge, [label for label, _ in rows], [failures[0].split(":")[0] for _, failures in rows if failures])


if __name__ == "__main__":
    main()

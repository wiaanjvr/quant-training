import csv
import random

import numpy as np
from qcheck import CheckFailed, check, expect, short


def account_ids():
    with open("accounts.csv", encoding="utf-8", newline="") as handle:
        return [row["account_id"] for row in csv.DictReader(handle)]


def expected(ids, n, seed):
    pool = sorted(set(ids))
    positions = np.random.default_rng(seed).choice(len(pool), size=n, replace=False)
    return sorted(pool[i] for i in positions)


def sample(s, ids, n, seed, what):
    result = s.call("review_sample", ids, n, seed)
    expect.true(isinstance(result, list), f"`{what}` should return a list, but it returned {short(result)}.")
    expect.true(
        all(type(item) is str for item in result),
        f"`{what}` should hold plain Python strings; it holds {short([type(item).__name__ for item in result][:3])}.",
    )
    return result


@check(
    "The sample follows the recipe on the real account list",
    concept="ds.numpy_random",
    feedback="Distinct ids, sorted; one `np.random.default_rng(seed).choice(pool, size=n, replace=False)`; "
    "the draw sorted. Any other route through the generator picks different accounts from the same seed.",
)
def recipe(s):
    ids = account_ids()
    result = sample(s, ids, 8, 2026, "review_sample(account_ids, 8, 2026)")
    expect.equal(result, expected(ids, 8, 2026), what="review_sample(account_ids, 8, 2026)")


@check(
    "The auditor's copy, in another order and with a repeat, gives the same sample",
    category="edge",
    concept="se.reproducibility",
    feedback="A seed fixes which positions are drawn, not which accounts sit there. Put the distinct ids "
    "into one canonical order, sorted, before drawing.",
)
def auditor_copy(s):
    ids = account_ids()
    theirs = list(ids)
    random.Random(4).shuffle(theirs)
    theirs.append(theirs[10])
    ours = sample(s, ids, 6, 77, "review_sample(our_list, 6, 77)")
    audit = sample(s, theirs, 6, 77, "review_sample(auditor_list, 6, 77)")
    expect.equal(audit, ours, what="the auditor's sample")
    expect.equal(len(set(ours)), 6, what="the number of different accounts in the sample")


@check(
    "Too large a sample is refused, and nothing outside the function is disturbed",
    category="edge",
    concept="se.reproducibility",
    feedback="Raise `ValueError` when `n` is more than the number of distinct accounts. Use a generator made "
    "from the seed rather than `np.random.seed` or `np.random.choice`, which move the global state other "
    "code relies on, and do not sort or deduplicate the caller's list in place.",
)
def refusals_and_state(s):
    expect.raises(ValueError, s.fn("review_sample"), ["ACC0001", "ACC0002", "ACC0001"], 3, 1,
                  what='review_sample(["ACC0001", "ACC0002", "ACC0001"], 3, 1)')
    ids = account_ids()[::-1]
    np.random.seed(5)
    _, keys, position, *_ = np.random.get_state()
    s.expect_no_mutation("review_sample", ids, 5, 9)
    _, keys_after, position_after, *_ = np.random.get_state()
    if not (np.array_equal(keys, keys_after) and position == position_after):
        raise CheckFailed("`review_sample` moved NumPy's global random state.")

import math

import numpy as np
from scipy import stats

from qcheck import check, expect, short

OLD = [7, 5, 9, 6, 8, 4, 7, 10, 6, 5, 8, 7, 9, 6, 5, 7, 8, 6, 9, 7]
NEW = [6, 6, 4, 8, 5, 7, 6, 5, 4, 7, 5, 8, 6, 5, 7]


def welch_p(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    a, b = x.var(ddof=1) / len(x), y.var(ddof=1) / len(y)
    t = (x.mean() - y.mean()) / math.sqrt(a + b)
    df = (a + b) ** 2 / (a**2 / (len(x) - 1) + b**2 / (len(y) - 1))
    return 2 * stats.t.sf(abs(t), df)


def result(s, old, new, label):
    got = s.call("feed_test", old, new)
    expect.true(isinstance(got, tuple) and len(got) == 3,
                f"`feed_test({label})` should return (difference, p_value, significant), but it returned {short(got)}.")
    return got


@check("Three weeks of the new feed against four of the old", concept="stat.t_tests",
       feedback="Welch's test uses each group's own variance; the difference is the new feed's mean minus the old "
       "feed's, and the p-value counts both tails.")
def feeds(s):
    got = result(s, OLD, NEW, "old, new")
    expect.close(got[0], np.mean(NEW) - np.mean(OLD), kind="closed_form", what="feed_test(old, new)[0]")
    expect.close(got[1], welch_p(NEW, OLD), kind="closed_form", what="feed_test(old, new)[1]")
    expect.true(bool(got[2]) is True, "`feed_test(old, new)[2]`: is the p-value below 0.05?")


@check("A feed that made things worse is detected too", category="edge", concept="stat.p_values",
       feedback="A two-sided p-value does not depend on which direction the difference runs: swapping the two feeds "
       "flips the sign of the difference and leaves the p-value unchanged.")
def worse(s):
    got = result(s, NEW, OLD, "new, old")
    expect.close(got[0], np.mean(OLD) - np.mean(NEW), kind="closed_form", what="feed_test(new, old)[0]")
    expect.close(got[1], welch_p(NEW, OLD), kind="closed_form", what="feed_test(new, old)[1]")


@check("No difference is not significant", category="edge", concept="stat.p_values",
       feedback="Two samples with the same mean give t = 0 and a p-value of 1: nothing at all to reject.")
def same(s):
    got = result(s, [4, 6, 5, 7, 3], [5, 5, 6, 4, 5], "[4, 6, 5, 7, 3], [5, 5, 6, 4, 5]")
    expect.close(got[1], 1.0, kind="closed_form", what="feed_test(same means)[1]")
    expect.true(bool(got[2]) is False, "`feed_test(same means)[2]` should be False.")

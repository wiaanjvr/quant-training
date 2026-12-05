import math

from qcheck import check, expect, short

WEEK = [0.0042, -0.0118, 0.0213, -0.0035, 0.0009]


def reference(vol, r, lam=0.94):
    """Annual variance form: lam x vol^2 + (1 - lam) x 252 r^2, the same update written in annual units."""
    return math.sqrt(lam * vol * vol + (1 - lam) * 252 * r * r)


@check("One morning's update", concept="risk.ewma",
       feedback="Put yesterday's annual figure into daily variance (vol^2 / 252) before mixing it with today's squared "
       "return, then annualise the result again.")
def one_day(s):
    expect.close(s.call("ewma_update", 0.147, 0.0042), reference(0.147, 0.0042), rel=1e-12,
                 what="ewma_update(0.147, 0.0042)")


@check("A large day raises the estimate", concept="risk.volatility_estimation",
       feedback="A return of 2.13% in a day is about 2.3 daily standard deviations at 14.7% a year, so the estimate must rise, "
       "by almost two points. If it fell, the units are mixed.")
def big_day(s):
    got = s.call("ewma_update", 0.1427, 0.0213)
    expect.close(got, reference(0.1427, 0.0213), rel=1e-12, what="ewma_update(0.1427, 0.0213)")


@check("The week, and another decay factor", concept="risk.ewma",
       feedback="Feed each day's result into the next update, return one value per return, and use the lam you are given.")
def path(s):
    got = s.call("ewma_path", 0.147, WEEK)
    expect.true(isinstance(got, list) and len(got) == len(WEEK),
                f"`ewma_path(0.147, week)` should return a list of {len(WEEK)} volatilities; it returned {short(got)}.")
    vol, expected = 0.147, []
    for r in WEEK:
        vol = reference(vol, r)
        expected.append(vol)
    expect.seq_close(got, expected, tol=1e-12, what="ewma_path(0.147, week)")
    vol = 0.147
    for r in WEEK:
        vol = reference(vol, r, 0.97)
    expect.close(s.call("ewma_path", 0.147, WEEK, 0.97)[-1], vol, rel=1e-12, what="ewma_path(0.147, week, 0.97)[-1]")


@check("An empty week changes nothing", category="edge", concept="risk.ewma",
       feedback="With no returns there is nothing to update: the path is an empty list.")
def empty(s):
    expect.equal(s.call("ewma_path", 0.147, []), [], what="ewma_path(0.147, [])")

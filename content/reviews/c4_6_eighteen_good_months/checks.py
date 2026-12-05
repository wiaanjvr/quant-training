import math

from scipy import stats

from qcheck import check, expect, short


def ref(s_, years, level=0.95):
    se = math.sqrt((252 + s_**2 / 2) / (252 * years))
    z = stats.norm.ppf(0.5 + level / 2)
    return s_ - z * se, s_ + z * se


def interval(s, *args):
    got = s.call("sharpe_interval", *args)
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`sharpe_interval{args}` should return a tuple (low, high); it returned {short(got)}.")
    return got


@check("Eighteen months at 1.2", concept="port.sharpe",
       feedback="n = 252 x years daily returns; SE = sqrt((252 + S^2 / 2) / n); the interval is S plus and minus 1.96 SE.")
def client(s):
    got = interval(s, 1.2, 1.5)
    lo, hi = ref(1.2, 1.5)
    expect.close(got[0], lo, rel=1e-9, what="sharpe_interval(1.2, 1.5)[0]")
    expect.close(got[1], hi, rel=1e-9, what="sharpe_interval(1.2, 1.5)[1]")


@check("Other levels and lengths", concept="port.sharpe",
       feedback="A 90% interval uses the 95th percentile of the normal; more years shrink the standard error with their square root.")
def others(s):
    for args in ((0.5, 10, 0.90), (-0.3, 3, 0.99)):
        got = interval(s, *args)
        lo, hi = ref(*args)
        expect.close(got[0], lo, rel=1e-9, what=f"sharpe_interval{args}[0]")
        expect.close(got[1], hi, rel=1e-9, what=f"sharpe_interval{args}[1]")


@check("Four times the years, about half the width", category="edge", concept="port.sharpe",
       feedback="Precision comes from years: the standard error falls with the square root of the record's length.")
def width(s):
    a, b = interval(s, 0.0, 2), interval(s, 0.0, 8)
    expect.close((b[1] - b[0]) / (a[1] - a[0]), 0.5, rel=1e-9, what="width over 8 years / width over 2 years")

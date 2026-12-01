import math
import statistics

from qcheck import check, expect

MWEI = [58.5774, 58.7489, 58.5843, 58.4765, 58.7097, 58.816, 59.1474, 59.6677, 59.3915]
INDEX = [1123.8, 1127.07, 1124.06, 1122.09, 1126.54, 1128.65, 1135.13, 1145.13, 1139.57]


@check("thirty years of two charges")
def e1(s):
    expect.close(s.var("cheap"), 1_000_000 * (1.06 * 0.999) ** 30, tol=0.01, what="cheap")
    expect.close(s.var("dear"), 1_000_000 * (1.06 * 0.991) ** 30, tol=0.01, what="dear")


@check("a premium and a discount")
def e2(s):
    expect.close(s.var("mwei_premium"), 59.3639 / 59.3915 - 1, tol=1e-12, what="mwei_premium")
    expect.close(s.var("cpit_premium"), 1.2710 / 1.3793 - 1, tol=1e-12, what="cpit_premium")


@check("an open-ended fund has no market price")
def e3(s):
    expect.true(s.error is not None and s.error["type"] == "TypeError", "Run a premium calculation on MWEF's (NAV, None) and let the TypeError happen.")


@check("tracking error from daily differences")
def e4(s):
    diffs = [(MWEI[k] / MWEI[k - 1] - 1) - (INDEX[k] / INDEX[k - 1] - 1) for k in range(1, len(MWEI))]
    expect.seq_close(list(s.var("differences")), diffs, tol=1e-12, what="differences")
    expect.close(s.var("tracking_error"), statistics.stdev(diffs) * math.sqrt(252), tol=1e-12, what="tracking_error")

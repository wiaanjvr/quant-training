import numpy as np

from qcheck import check, expect, short

FEES = [84_000, 88_000, 92_000, 96_000, 64_000, 32_000]


def durations(payments, rate):
    t = np.arange(1, len(payments) + 1)
    pv = np.asarray(payments, dtype=float) * (1 + rate) ** -t
    mac = float((t * pv).sum() / pv.sum())
    return mac, mac / (1 + rate)


def pair(s, payments, rate, label):
    got = s.call("liability_durations", payments, rate)
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`liability_durations({label})` should return (macaulay, modified), but it returned {short(got)}.")
    return got


@check("A single payment's duration is its date", concept="fi.macaulay_duration",
       feedback="With one payment, the weighted average time is that payment's time, whatever the rate.")
def single(s):
    mac, mod = pair(s, [0, 0, 0, 0, 50_000], 0.05, "[0, 0, 0, 0, 50000], 0.05")
    expect.close(mac, 5.0, tol=1e-12, what="liability_durations([0, 0, 0, 0, 50000], 0.05)[0]")
    expect.close(mod, 5.0 / 1.05, tol=1e-12, what="liability_durations([0, 0, 0, 0, 50000], 0.05)[1]")


@check("The Baloguns' school fees", concept="fi.macaulay_duration",
       feedback="Weight each year by the present value of that year's payment, discounted at (1 + rate) ** year, and divide "
       "by the total present value. Modified duration divides by 1 + rate.")
def fees(s):
    mac, mod = pair(s, FEES, 0.036, "fees, 0.036")
    ref = durations(FEES, 0.036)
    expect.close(mac, ref[0], tol=1e-9, what="liability_durations(fees, 0.036)[0]")
    expect.close(mod, ref[1], tol=1e-9, what="liability_durations(fees, 0.036)[1]")


@check("At a zero rate the weights are the payments themselves; the list is unchanged", category="edge",
       concept="fi.macaulay_duration",
       feedback="At 0% nothing is discounted: two equal payments in years 1 and 2 average 1.5 years. Read the list without "
       "changing it.")
def zero_rate(s):
    mac, mod = pair(s, [1000, 1000], 0.0, "[1000, 1000], 0.0")
    expect.close(mac, 1.5, tol=1e-12, what="liability_durations([1000, 1000], 0.0)[0]")
    s.expect_no_mutation("liability_durations", list(FEES), 0.036)

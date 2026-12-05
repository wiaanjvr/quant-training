import numpy as np
import pandas as pd
from scipy import optimize, stats

from qcheck import check, expect, short

_p = pd.read_csv("prices.csv", parse_dates=["date"])
_h = pd.read_csv("holdings.csv")
_b = _h[_h["account_id"] == "ACC0053"].set_index("ticker")["market_value"]
_w = _b / _b.sum()
OKAFOR = (_p.pivot(index="date", columns="ticker", values="close")[_w.index].pct_change().dropna() @ _w).to_numpy()
POINTS = np.linspace(-0.05, 0.05, 41)[::-1]          # descending, so that order matters


def scipy_kde(data, h):
    """scipy's estimator at bandwidth h: its bw_method is a factor on the sample standard deviation."""
    data = np.asarray(data, dtype=float)
    return stats.gaussian_kde(data, bw_method=h / data.std(ddof=1))


def silverman(data):
    """Independent route: the quartiles from sorted values by hand (numpy's default linear interpolation)."""
    x = np.sort(np.asarray(data, dtype=float))
    n = len(x)

    def quantile(q):
        pos = q * (n - 1)
        lo = int(np.floor(pos))
        return x[lo] + (pos - lo) * (x[min(lo + 1, n - 1)] - x[lo])

    sd = np.sqrt(((x - x.mean()) ** 2).sum() / (n - 1))
    return 0.9 * min(sd, (quantile(0.75) - quantile(0.25)) / 1.34) * n ** -0.2


H = silverman(OKAFOR)


def array_of(s, value, n, label):
    expect.true(isinstance(value, np.ndarray), f"`{label}` should return a NumPy array, but it returned {short(value)}.")
    expect.true(value.shape == (n,), f"`{label}` should hold {n} values, one per point, but its shape is {value.shape}.")
    return value


@check("kde agrees with scipy's gaussian_kde at the same bandwidth", concept="stat.kde",
       feedback="Average, over the observations, the normal density of (point - observation) / h, and divide by h: "
       "the sum over observations divided by n h.")
def density(s):
    got = array_of(s, s.call("kde", OKAFOR, POINTS, H), len(POINTS), "kde(okafor, points, h)")
    want = scipy_kde(OKAFOR, H)(POINTS)
    for i in (0, 10, 20, 25, 40):
        expect.close(got[i], want[i], rel=1e-9, tol=1e-12, what=f"kde(okafor, points, h)[{i}]")


@check("kde_cdf agrees with scipy's integral of the same density", concept="prob.pmf_pdf_cdf",
       feedback="The cdf of a mixture is the average of the components' cdfs: the mean over observations of the "
       "normal cdf of (point - observation) / h.")
def cdf(s):
    got = array_of(s, s.call("kde_cdf", OKAFOR, POINTS, H), len(POINTS), "kde_cdf(okafor, points, h)")
    k = scipy_kde(OKAFOR, H)
    for i in (0, 15, 20, 30, 40):
        expect.close(got[i], k.integrate_box_1d(-np.inf, POINTS[i]), rel=1e-9, tol=1e-12, what=f"kde_cdf(okafor, points, h)[{i}]")


@check("Silverman's bandwidth for the Okafor returns", concept="stat.bandwidth",
       feedback="0.9 times the smaller of the sample standard deviation (ddof=1) and the interquartile range over "
       "1.34, times n to the power -1/5. The quartiles come from np.quantile with its default interpolation.")
def bandwidth(s):
    expect.close(s.call("silverman_bandwidth", OKAFOR), H, kind="closed_form", what="silverman_bandwidth(okafor)")


@check("Silverman's rule takes the smaller scale", category="edge", concept="stat.bandwidth",
       feedback="When the data has two clusters, the interquartile range is wide and the standard deviation is the "
       "smaller scale; with a few extreme days it is the other way round. The rule takes whichever is smaller.")
def smaller_scale(s):
    split = np.concatenate([np.linspace(-1.0, -0.8, 50), np.linspace(0.8, 1.0, 50)])
    fat = stats.t.ppf(np.linspace(0.005, 0.995, 200), 2)
    for data, label in ((split, "two clusters"), (fat, "a few extreme values")):
        expect.close(s.call("silverman_bandwidth", data), silverman(data), kind="closed_form", what=f"silverman_bandwidth({label})")


@check("kde_quantile inverts the cdf", category="numerical", concept="stat.quantiles",
       feedback="Find the root of kde_cdf(data, [x], h)[0] - q with a bracketing method such as brentq, starting from "
       "an interval wide enough that the cdf is below q at one end and above it at the other, with a tight xtol.")
def quantile(s):
    k = scipy_kde(OKAFOR, H)
    for q in (0.01, 0.5, 0.999):
        got = s.call("kde_quantile", OKAFOR, q, H)
        expect.true(isinstance(got, (float, np.floating)), f"`kde_quantile(okafor, {q}, h)` should return a float, but it returned {short(got)}.")
        want = optimize.brentq(lambda x: k.integrate_box_1d(-np.inf, x) - q, -1, 1, xtol=1e-14)
        expect.close(got, want, tol=1e-10, what=f"kde_quantile(okafor, {q}, h)")


@check("One observation is a single normal curve", category="edge", concept="stat.kde",
       feedback="With one observation the estimate is a normal density centred on it with standard deviation h; "
       "check that nothing divides by n - 1 or assumes several observations.")
def single(s):
    pts = np.array([-0.3, 0.0, 0.2, 0.5])
    got = array_of(s, s.call("kde", [0.2], pts, 0.1), 4, "kde([0.2], points, 0.1)")
    for i, v in enumerate(stats.norm.pdf(pts, 0.2, 0.1)):
        expect.close(got[i], v, rel=1e-9, what=f"kde([0.2], points, 0.1)[{i}]")
    got = array_of(s, s.call("kde_cdf", [0.2], pts, 0.1), 4, "kde_cdf([0.2], points, 0.1)")
    for i, v in enumerate(stats.norm.cdf(pts, 0.2, 0.1)):
        expect.close(got[i], v, rel=1e-9, tol=1e-12, what=f"kde_cdf([0.2], points, 0.1)[{i}]")


@check("Lists are accepted and nothing is changed", category="quality", concept="stat.kde",
       feedback="Convert the inputs into new float arrays and leave the caller's data as it was.")
def inputs(s):
    data, pts = [0.01, -0.02, 0.005, 0.0, 0.03], [0.0, 0.01]
    array_of(s, s.call("kde", data, pts, 0.01), 2, "kde(a list, a list, 0.01)")
    s.expect_no_mutation("kde", np.array(data), np.array(pts), 0.01)
    s.expect_no_mutation("kde_cdf", np.array(data), np.array(pts), 0.01)
    s.expect_no_mutation("silverman_bandwidth", np.array(data))


@check("Thousands of points at once", category="efficiency", concept="stat.kde",
       feedback="Build the (points, observations) table of differences with broadcasting and apply the normal density "
       "to all of it in one call; a Python loop over every point and every observation is millions of steps.")
def fast(s):
    pts = np.linspace(-0.06, 0.06, 5000)
    seconds = s.seconds("kde", OKAFOR, pts, H)
    expect.true(seconds < 0.25, f"`kde` took {seconds:.2f} s for 782 observations and 5,000 points; a vectorised version takes a few hundredths of a second.")


@check("Hidden check", hidden=True, category="numerical", concept="stat.quantiles",
       feedback="A quantile is any probability strictly between 0 and 1. Extend the initial root bracket until the "
       "cdf is below q at one end and above it at the other, rather than assuming ten bandwidths always suffice.")
def deep_tail_quantile(s):
    data = np.array([-0.02, -0.01, 0.0, 0.01, 0.02])
    got = s.call("kde_quantile", data, 1e-30, 0.001)
    want = optimize.brentq(lambda x: stats.norm.cdf((x - data) / 0.001).mean() - 1e-30,
                           -1.0, 1.0, xtol=1e-14)
    expect.close(got, want, tol=1e-12, what="kde_quantile(..., q=1e-30, h=0.001)")

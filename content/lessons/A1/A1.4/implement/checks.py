from qcheck import check, expect

BOUNDARY = (
    "The brief says 'at least', which includes the threshold itself. `>` and `>=` differ for exactly one "
    "value, and it is the one sitting on the line."
)
NOT_MEANINGFUL = (
    "A P/E built on zero or negative earnings is not a small number or a negative number: it is not "
    "meaningful. Return None on purpose, before dividing."
)


@check('A 25,000 million company is "large"', concept="py.conditionals")
def bucket_large(s):
    s.expect_call("size_bucket", 25_000, returns="large")


@check('A 5,000 million company is "mid"', concept="py.conditionals")
def bucket_mid(s):
    s.expect_call("size_bucket", 5_000, returns="mid")


@check('A 750 million company is "small"', concept="py.conditionals")
def bucket_small(s):
    s.expect_call("size_bucket", 750, returns="small")


@check("A company exactly on a threshold belongs to the larger bucket", category="edge", concept="py.conditionals", feedback=BOUNDARY)
def bucket_boundaries(s):
    s.expect_call("size_bucket", 10_000, returns="large")
    s.expect_call("size_bucket", 2_000, returns="mid")


@check("A price of 84 on earnings of 7 is a P/E of 12", concept="py.conditionals")
def pe_basic(s):
    s.expect_call("price_to_earnings", 84.0, 7.0, returns=12.0)


@check("Zero or negative earnings give None, not a number", category="edge", concept="py.conditionals", feedback=NOT_MEANINGFUL)
def pe_not_meaningful(s):
    s.expect_call("price_to_earnings", 40.0, -2.5, returns=None)
    s.expect_call("price_to_earnings", 40.0, 0.0, returns=None)


@check("count_passing counts the ratios at or under the limit", concept="py.accumulators")
def count_basic(s):
    s.expect_call("count_passing", [12.0, 31.5, 18.0, 9.5], 20.0, returns=3)


@check(
    "count_passing steps over None",
    category="edge",
    concept="py.loops",
    feedback="None marks a ratio that is not meaningful. It cannot be compared with a number and it "
    "should not be counted: test for it first and move on to the next item.",
)
def count_skips_none(s):
    s.expect_call("count_passing", [14.0, None, 22.0, None, 8.0], 15.0, returns=2)
    s.expect_call("count_passing", [None, None], 15.0, returns=0)


@check("An empty list of ratios gives a count of 0", category="edge", concept="py.accumulators")
def count_empty(s):
    s.expect_call("count_passing", [], 15.0, returns=0)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.conditionals",
    feedback="A hidden case sits exactly on a limit, and a hair either side of one. 'At least' and "
    "'at most' include the limit itself; a value just beyond it is outside, however close.",
)
def on_the_line(s):
    s.expect_call("size_bucket", 1_999.99, returns="small")
    s.expect_call("size_bucket", 9_999.5, returns="mid")
    s.expect_call("count_passing", [15.0, 15.01, 14.99], 15.0, returns=2)
    s.expect_call("price_to_earnings", 12.0, 0.01, returns=1200.0, tol=1e-6)

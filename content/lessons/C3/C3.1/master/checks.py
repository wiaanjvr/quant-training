from qcheck import CheckFailed, check, expect


def gordon(d0, r, g):
    return d0 * (1 + g) / (r - g)


def two_stage(d0, g, years, g_terminal, r):
    """Independent valuation: a plain loop over the explicit years, then the Gordon term."""
    dividend, value = d0, 0.0
    for t in range(1, years + 1):
        dividend *= 1 + g
        value += dividend / (1 + r) ** t
    return value + dividend * (1 + g_terminal) / (r - g_terminal) / (1 + r) ** years


def bisect_growth(price, d0, r, g_terminal, years, low=-0.99, high=2.0):
    """Reference root by bisection, independent of brentq."""
    lo, hi = low, high
    for _ in range(200):
        mid = (lo + hi) / 2
        if two_stage(d0, mid, years, g_terminal, r) < price:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def number(s, name, *args, what):
    value = s.call(name, *args)
    try:
        return float(value)
    except (TypeError, ValueError):
        raise CheckFailed(f"`{what}` should be a number, but it is {value!r}.") from None


@check(
    "implied_growth: Eastmere Water at 65.26",
    concept="val.gordon_growth",
    feedback="Start from the Gordon formula with next year's dividend, D0 (1 + g), on top, and solve it for g. "
    "Using D0 alone gives a growth rate that is slightly too high.",
)
def emw_growth(s):
    expected = (65.26 * 0.07 - 3.3283) / (65.26 + 3.3283)
    got = number(s, "implied_growth", 65.26, 3.3283, 0.07, what="implied_growth(65.26, 3.3283, 0.07)")
    expect.close(got, expected, kind="rate", what="implied_growth(65.26, 3.3283, 0.07)")


@check(
    "At the implied growth rate, the Gordon value is the price",
    category="numerical",
    concept="val.gordon_growth",
    feedback="An implied rate is only right if putting it back into the model reproduces the price. If this fails "
    "while the Eastmere check passes, look at how the dividend enters your rearrangement.",
)
def gordon_round_trip(s):
    for price, d0, r in [(216.51, 7.1448, 0.1165), (102.11, 2.5017, 0.13), (83.91, 5.3954, 0.065)]:
        g = number(s, "implied_growth", price, d0, r, what=f"implied_growth({price}, {d0}, {r})")
        expect.close(gordon(d0, r, g), price, kind="money", what=f"the Gordon value at implied_growth({price}, {d0}, {r})")


@check(
    "A price below the no-growth value implies shrinking dividends",
    category="edge",
    concept="val.gordon_growth",
    feedback="If the price is less than the last dividend divided by the required return, only a dividend that "
    "shrinks every year can justify it. That is a negative growth rate, and it is a result to report.",
)
def negative_growth(s):
    got = number(s, "implied_growth", 30.0, 3.3283, 0.10, what="implied_growth(30.0, 3.3283, 0.10)")
    expected = (30.0 * 0.10 - 3.3283) / (30.0 + 3.3283)     # about -0.0099: below the no-growth value of 33.28
    expect.close(got, expected, kind="rate", what="implied_growth(30.0, 3.3283, 0.10)")


@check("implied_growth refuses a price or dividend that is not positive", category="edge", concept="fin.dividends")
def growth_guard(s):
    fn = s.fn("implied_growth")
    expect.raises(ValueError, fn, 0.0, 3.3283, 0.07, what="implied_growth(0.0, 3.3283, 0.07)")
    expect.raises(ValueError, fn, 65.26, 0.0, 0.07, what="implied_growth(65.26, 0.0, 0.07)")


@check(
    "implied_near_term_growth: Highveld at 348.23",
    concept="val.multi_stage_ddm",
    feedback="Write the multi-stage value as a function of the near-term growth rate alone, subtract the price, "
    "and search for the rate where that difference is zero. The terminal value is discounted from the end of the "
    "explicit years.",
)
def hvu_growth(s):
    expected = bisect_growth(348.23, 17.7946, 0.1165, 0.05, 5)
    got = number(s, "implied_near_term_growth", 348.23, 17.7946, 0.1165, 0.05, 5,
                 what="implied_near_term_growth(348.23, 17.7946, 0.1165, 0.05, 5)")
    expect.close(got, expected, kind="numerical", what="implied_near_term_growth(348.23, 17.7946, 0.1165, 0.05, 5)")


@check(
    "At the implied near-term growth, the multi-stage value is the price",
    category="numerical",
    concept="val.multi_stage_ddm",
    feedback="Putting the implied rate back into the multi-stage model must reproduce the price. A mismatch "
    "usually means the terminal term is discounted by the wrong number of years or grown from the wrong dividend.",
)
def two_stage_round_trip(s):
    for args in [(216.51, 7.1448, 0.1165, 0.045, 3), (342.41, 27.3243, 0.1165, 0.05, 10)]:
        price, d0, r, g_t, years = args
        g = number(s, "implied_near_term_growth", *args, what=f"implied_near_term_growth{args}")
        expect.close(two_stage(d0, g, years, g_t, r), price, kind="money", what=f"the value at implied_near_term_growth{args}")


@check(
    "Terminal growth at or above the rate is refused",
    category="edge",
    concept="val.multi_stage_ddm",
    feedback="The terminal stage lasts for ever, so its growth must be below the required return. Check that "
    "before searching.",
)
def terminal_guard(s):
    fn = s.fn("implied_near_term_growth")
    expect.raises(ValueError, fn, 348.23, 17.7946, 0.1165, 0.1165, 5, what="implied_near_term_growth(348.23, 17.7946, 0.1165, 0.1165, 5)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="val.multi_stage_ddm",
    feedback="A hidden case has a price so high that the next few years' growth must exceed the required return, "
    "and another has a single explicit year. Growth above the required return is legitimate for a finite stage; "
    "search the whole range the specification gives.",
)
def demanding_prices(s):
    for args in [(900.0, 17.7946, 0.1165, 0.05, 5), (70.0, 3.3283, 0.07, 0.02, 1)]:
        price, d0, r, g_t, years = args
        expected = bisect_growth(price, d0, r, g_t, years)
        got = number(s, "implied_near_term_growth", *args, what="implied_near_term_growth(...) on a hidden case")
        expect.close(got, expected, kind="numerical", what="implied_near_term_growth(...) on a hidden case")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="val.multi_stage_ddm",
    feedback="A hidden case asks for a price that no growth rate between -99% and +200% a year can reach. Check "
    "the sign of the gap at both ends of the range before searching, and raise ValueError when they agree.",
)
def unreachable(s):
    fn = s.fn("implied_near_term_growth")
    expect.raises(ValueError, fn, 1_000_000.0, 3.3283, 0.07, 0.02, 3, what="implied_near_term_growth on a hidden case")
    expect.raises(ValueError, fn, 0.001, 3.3283, 0.07, 0.02, 3, what="implied_near_term_growth on a hidden case")

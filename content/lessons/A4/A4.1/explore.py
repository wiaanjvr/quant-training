# Explore: three pieces of the firm's code, as Tobias found them.
# Nothing here is graded. Change something, run, and read what the safety nets say.
import inspect

from houselint import lint  # a small linter in your workspace: lint(source_text) returns its findings


# ---- 1. A limit written three times --------------------------------------------------------
def is_overweight(weight):
    """True if a position's weight (a decimal) is above the single-position limit."""
    return weight > 0.2


def excess_weight(weight):
    """How far a weight is above the single-position limit, as a decimal; 0.0 if it is within it."""
    if weight > 0.2:
        return weight - 0.2
    return 0.0


print("22% overweight?", is_overweight(0.22), "| excess:", round(excess_weight(0.22), 4))


# ---- 2. A tidy-up that passed its checks ---------------------------------------------------
def fee_rate(value):
    """Annual fee rate (a decimal) for a portfolio value in USD. The original, as written in 2019."""
    if value > 0:
        if value >= 5_000_000:
            return 0.0050
        else:
            if value >= 1_000_000:
                return 0.0075
            else:
                return 0.0100
    else:
        return 0.0


def fee_rate_tidy(value):
    """The same schedule with guard clauses. A colleague tidied it late on a Friday."""
    if value <= 0:
        return 0.0
    if value > 5_000_000:
        return 0.0050
    if value > 1_000_000:
        return 0.0075
    return 0.0100


CASES = [-50_000, 0, 250_000, 2_400_000, 12_000_000]

for value in CASES:
    assert fee_rate_tidy(value) == fee_rate(value), f"behaviour changed at a value of {value:,}"
print("The tidy version agrees with the original on", len(CASES), "cases")


# ---- 3. What a linter sees -----------------------------------------------------------------
def tot(list, min=None):
    """Total of the values that are at least `min`; all of them when `min` is None."""
    import math
    t = 0
    for i in range(len(list)):
        try:
            if min == None or list[i] >= min:
                t = t + list[i]
        except:
            pass
    return t


print("Total of the values of at least 50:", tot([120.0, 80.0, 45.5], 50))

findings = lint(inspect.getsource(tot))
print(len(findings), "lint findings for tot:")
for finding in findings:
    print("  ", finding)

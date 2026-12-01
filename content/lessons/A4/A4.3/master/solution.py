import pytest


# Wednesday's rewrite of the dividend adjustment, with both defects corrected.
def total_return_index(prices, dividends, base=100.0):
    """Total return index of a holding: `base` on the first day, then growing by each day's total return.

    prices      closing prices, oldest first: at least one, every one greater than zero
    dividends   dividend per share paid on each day: the same length as prices, 0.0 where there was
                none, never negative
    base        the value of the index on the first day

    Each later day's value is the previous day's value multiplied by
    (prices[day] + dividends[day]) / prices[day - 1].
    The first day's dividend was earned before the index begins, and is not counted.

    Returns a new list of floats, one for each price. The lists passed in are left unchanged.
    Raises ValueError for empty prices, lists of different lengths, a price that is not greater than
    zero, or a negative dividend.
    """
    if not prices:
        raise ValueError("prices is empty")
    if len(prices) != len(dividends):
        raise ValueError("prices and dividends must be the same length")
    if min(prices) <= 0:                                  # defect 2 was `< 0`: a price of zero slipped through
        raise ValueError("every price must be greater than zero")
    if min(dividends) < 0:
        raise ValueError("a dividend cannot be negative")
    index = [float(base)]
    for day in range(1, len(prices)):
        growth = (prices[day] + dividends[day]) / prices[day - 1]    # defect 1 was `dividends[day - 1]`
        index.append(index[-1] * growth)
    return index


# Tobias's reproduction of the Lindqvist holding: 50 to 52, with a dividend of 1 on the final day.
def test_dividend_on_the_final_day_is_counted():
    prices = [50.0, 52.0]
    dividends = [0.0, 1.0]
    assert total_return_index(prices, dividends) == pytest.approx([100.0, 106.0])


# ---- typical cases: long enough, and awkward enough, to use every term of the formula ----

def test_a_dividend_in_the_middle_is_carried_forward():
    # day 1: 100 * (52 + 1) / 50 = 106.  day 2: 106 * 51 / 52, worked out by hand
    result = total_return_index([50.0, 52.0, 51.0], [0.0, 1.0, 0.0])
    assert result == pytest.approx([100.0, 106.0, 106.0 * 51.0 / 52.0])


def test_without_dividends_the_index_follows_the_price():
    assert total_return_index([40.0, 44.0, 33.0], [0.0, 0.0, 0.0]) == pytest.approx([100.0, 110.0, 82.5])


def test_values_are_not_rounded():
    # 4 / 3 of 100 is 133.3333...: a value rounded to the cent would be out by a third of a cent
    assert total_return_index([3.0, 4.0], [0.0, 0.0]) == pytest.approx([100.0, 400.0 / 3.0])


# ---- boundaries ----

def test_first_day_dividend_is_not_counted():
    assert total_return_index([50.0, 55.0], [2.0, 0.0]) == pytest.approx([100.0, 110.0])


def test_a_single_price_gives_only_the_base():
    assert total_return_index([42.0], [0.5]) == pytest.approx([100.0])


def test_base_sets_the_first_value():
    assert total_return_index([50.0, 55.0], [0.0, 0.0], base=1.0) == pytest.approx([1.0, 1.1])


def test_inputs_are_left_unchanged():
    prices = [50.0, 52.0, 51.0]
    dividends = [0.0, 1.0, 0.0]
    total_return_index(prices, dividends)
    assert prices == [50.0, 52.0, 51.0]
    assert dividends == [0.0, 1.0, 0.0]


# ---- invalid input ----

def test_a_price_of_zero_is_refused():
    with pytest.raises(ValueError):
        total_return_index([50.0, 0.0, 52.0], [0.0, 0.0, 0.0])


def test_a_negative_dividend_is_refused():
    with pytest.raises(ValueError):
        total_return_index([50.0, 52.0], [0.0, -1.0])


def test_lists_of_different_lengths_are_refused():
    with pytest.raises(ValueError):
        total_return_index([50.0, 52.0], [0.0])


def test_empty_prices_are_refused():
    with pytest.raises(ValueError):
        total_return_index([], [])

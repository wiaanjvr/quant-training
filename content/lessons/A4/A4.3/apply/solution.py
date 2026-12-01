from pathlib import Path

import pytest

# The test file, as it would sit beside the code in the repository. Every expected value comes from the
# rate card in the client agreement, worked out by hand, never from running vh.fees.
TESTS = '''
import pytest
from vh.fees import annual_fee, fee_rate, household_fee


@pytest.fixture
def household():
    """The Lindqvist family's three accounts: 5,500,000 in all."""
    return {"trust": 3_000_000.0, "isa": 600_000.0, "pension": 1_900_000.0}


@pytest.mark.parametrize("assets, expected", [
    (0.0, 0.0100),
    (250_000.0, 0.0100),
    (999_999.99, 0.0100),        # just below the first boundary
    (1_000_000.0, 0.0075),       # exactly on it
    (2_500_000.0, 0.0075),
    (4_999_999.99, 0.0075),      # just below the second boundary
    (5_000_000.0, 0.0050),       # exactly on it
    (12_000_000.0, 0.0050),
])
def test_fee_rate_follows_the_rate_card(assets, expected):
    assert fee_rate(assets) == pytest.approx(expected)


def test_annual_fee_charges_the_whole_portfolio_at_its_band_rate():
    # 2,500,000 at 0.75%
    assert annual_fee(2_500_000.0) == pytest.approx(18_750.0, abs=0.005)


def test_negative_assets_are_refused():
    with pytest.raises(ValueError):
        fee_rate(-1.0)


def test_household_is_billed_on_its_combined_value(household):
    # 5,500,000 at 0.50%. Billed one account at a time it would be 22,500 + 6,000 + 14,250.
    assert household_fee(household) == pytest.approx(27_500.0, abs=0.005)


def test_household_is_not_modified(household):
    before = dict(household)
    household_fee(household)
    assert household == before
'''

Path("test_fees.py").write_text(TESTS, encoding="utf-8")
exit_code = pytest.main(["-q", "-p", "no:cacheprovider", "test_fees.py"])
print("exit code:", int(exit_code))

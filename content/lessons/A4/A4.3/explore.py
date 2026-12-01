# Explore: two small files and a real pytest run. Change them, run, read the report.
# Nothing here is graded.
from pathlib import Path

import pytest

# The code under test, as it stood on Monday.
Path("returns.py").write_text('''
def total_return(start_price, end_price, dividends):
    """Total return over a holding period, as a decimal."""
    if start_price <= 0:
        raise ValueError("start_price must be positive")
    return (end_price + dividends) / start_price - 1
''')

# Its tests. pytest collects this file because its name starts with test_.
Path("test_returns.py").write_text('''
import pytest
from returns import total_return


def test_price_gain_without_dividends():
    assert total_return(100.0, 110.0, 0.0) == pytest.approx(0.10)


def test_dividends_are_counted():
    assert total_return(100.0, 104.0, 3.0) == pytest.approx(0.07)


def test_zero_start_price_is_rejected():
    with pytest.raises(ValueError):
        total_return(0.0, 104.0, 3.0)
''')

# The same run that typing `pytest -q test_returns.py` in a terminal would start.
exit_code = pytest.main(["-q", "-p", "no:cacheprovider", "test_returns.py"])
print("exit code:", int(exit_code))

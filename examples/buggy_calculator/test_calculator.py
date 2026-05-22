import math

import pytest

from calculator import average, divide, percentage


def test_divide_basic():
    assert divide(10, 2) == 5


def test_divide_by_zero_handled():
    """divide(10, 0) must be handled gracefully — must NOT raise ZeroDivisionError."""
    try:
        result = divide(10, 0)
    except ZeroDivisionError:
        pytest.fail("divide by zero leaked ZeroDivisionError — must be handled")
    except ValueError:
        return
    assert result is None or (isinstance(result, float) and math.isinf(result))


def test_average_basic():
    assert average([1, 2, 3, 4]) == 2.5


def test_average_empty_handled():
    """average([]) must be handled gracefully — must NOT raise."""
    try:
        result = average([])
    except (ValueError, ZeroDivisionError):
        pytest.fail("average([]) leaked an exception — must be handled")
    assert result == 0 or result is None


def test_percentage_basic():
    assert percentage(50, 200) == 25.0


def test_percentage_whole_zero_handled():
    """percentage(5, 0) must be handled gracefully — must NOT raise ZeroDivisionError."""
    try:
        result = percentage(5, 0)
    except ZeroDivisionError:
        pytest.fail("percentage leaked ZeroDivisionError — must be handled")
    except ValueError:
        return
    assert result is None or (isinstance(result, float) and math.isinf(result))


def test_percentage_negative():
    assert percentage(-5, 100) == -5.0

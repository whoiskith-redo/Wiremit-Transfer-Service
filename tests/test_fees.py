from decimal import Decimal

import pytest

from app.fees import calculate_fee


@pytest.mark.parametrize("amount,expected", [
    ("10.00", "2.00"),
    ("50.00", "2.00"),
    ("66.67", "2.00"),
    ("100.00", "3.00"),
    ("1000.00", "30.00"),
])
def test_expected_fees(amount, expected):
    assert calculate_fee(amount) == Decimal(expected)


def test_keeps_cents_and_rounds_half_up():
    assert calculate_fee("150.50") == Decimal("4.52")  # 4.515 -> 4.52
    assert calculate_fee("83.50") == Decimal("2.51")   # 2.505 -> 2.51


def test_accepts_float_and_int():
    assert calculate_fee(100) == Decimal("3.00")
    assert calculate_fee(100.0) == Decimal("3.00")
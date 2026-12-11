from decimal import Decimal, ROUND_HALF_UP

FEE_RATE = Decimal("0.03")
MIN_FEE = Decimal("2.00")
CENT = Decimal("0.01")


def calculate_fee(amount) -> Decimal:
    """3% of amount, minimum 2.00, rounded half-up to 2 decimal places."""
    amt = Decimal(str(amount))
    fee = max(amt * FEE_RATE, MIN_FEE)
    return fee.quantize(CENT, rounding=ROUND_HALF_UP)
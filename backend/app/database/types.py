"""Custom column types."""
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import BigInteger
from sqlalchemy.types import TypeDecorator

_PAISE = Decimal(100)


class Money(TypeDecorator):
    """INR amount stored as an integer number of paise (1/100 rupee).

    SQLite has no exact decimal type, so Numeric would round-trip through
    float. Integer paise is exact; Python always sees `decimal.Decimal`.
    """

    impl = BigInteger
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if isinstance(value, float):
            raise TypeError("Money must be Decimal, int or str, not float")
        rupees = Decimal(str(value)) if not isinstance(value, Decimal) else value
        return int((rupees * _PAISE).quantize(Decimal(1), rounding=ROUND_HALF_UP))

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return (Decimal(value) / _PAISE).quantize(Decimal("0.01"))

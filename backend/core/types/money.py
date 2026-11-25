"""Money minor units value object implementing Banker's Rounding and penny-exact splitting."""

from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Decimal


@dataclass(frozen=True)
class Money:
    """
    Immutable value object representing monetary amounts in minor units:
    - 1 KES = 100 minor units (cents). 100,000 minor units = KES 1,000.00.
    - All calculations performed on integers or Decimals with Banker's Rounding (ROUND_HALF_EVEN).
    - Prevents floating-point precision drift across pricing, invoicing, and tax calculations.
    """

    amount_minor: int
    currency: str = "KES"

    def __post_init__(self) -> None:
        if not isinstance(self.amount_minor, int):
            type_name = type(self.amount_minor).__name__
            raise TypeError(f"amount_minor must be an integer, got {type_name}")
        if not isinstance(self.currency, str) or len(self.currency) != 3:
            raise ValueError(f"currency must be a 3-letter ISO code, got '{self.currency}'")

    @classmethod
    def from_major(cls, amount: Decimal | float | int | str, currency: str = "KES") -> "Money":
        """Converts major currency units (e.g. 1200.50) to minor integer units (120050)."""
        dec_amount = Decimal(str(amount))
        minor = int((dec_amount * 100).quantize(Decimal("1"), rounding=ROUND_HALF_EVEN))
        return cls(amount_minor=minor, currency=currency.upper())

    def to_major(self) -> Decimal:
        """Returns monetary amount in major currency units as a Decimal."""
        return (Decimal(self.amount_minor) / Decimal(100)).quantize(Decimal("0.01"))

    def __add__(self, other: "Money") -> "Money":
        self._assert_same_currency(other)
        return Money(self.amount_minor + other.amount_minor, self.currency)

    def __sub__(self, other: "Money") -> "Money":
        self._assert_same_currency(other)
        return Money(self.amount_minor - other.amount_minor, self.currency)

    def __mul__(self, factor: Decimal | float | int) -> "Money":
        """Multiplies amount by a tax rate or quantity factor with Banker's Rounding."""
        dec_factor = Decimal(str(factor))
        result = (Decimal(self.amount_minor) * dec_factor).quantize(
            Decimal("1"), rounding=ROUND_HALF_EVEN
        )
        return Money(amount_minor=int(result), currency=self.currency)

    def __rmul__(self, factor: Decimal | float | int) -> "Money":
        return self.__mul__(factor)

    def __neg__(self) -> "Money":
        return Money(-self.amount_minor, self.currency)

    def __lt__(self, other: "Money") -> bool:
        self._assert_same_currency(other)
        return self.amount_minor < other.amount_minor

    def __le__(self, other: "Money") -> bool:
        self._assert_same_currency(other)
        return self.amount_minor <= other.amount_minor

    def __gt__(self, other: "Money") -> bool:
        self._assert_same_currency(other)
        return self.amount_minor > other.amount_minor

    def __ge__(self, other: "Money") -> bool:
        self._assert_same_currency(other)
        return self.amount_minor >= other.amount_minor

    def split(self, parts: int) -> list["Money"]:
        """
        Splits amount into N parts with zero lost pennies:
        Remainder cents are distributed one-by-one to early parts.
        """
        if parts <= 0:
            raise ValueError("Parts must be greater than 0.")

        base = self.amount_minor // parts
        remainder = self.amount_minor % parts

        result: list[Money] = []
        for i in range(parts):
            extra = 1 if i < remainder else 0
            result.append(Money(base + extra, self.currency))
        return result

    def format(self) -> str:
        """Formats money as human-readable string: e.g. 'KES 1,250.00'."""
        major = self.to_major()
        return f"{self.currency} {major:,.2f}"

    def _assert_same_currency(self, other: "Money") -> None:
        if not isinstance(other, Money):
            other_type = type(other).__name__
            raise TypeError(f"Cannot perform currency operations between Money and {other_type}")
        if self.currency != other.currency:
            raise ValueError(f"Currency mismatch: {self.currency} vs {other.currency}")

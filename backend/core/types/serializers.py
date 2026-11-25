"""DRF serializer fields for Money minor units."""

from typing import Any

from rest_framework import serializers

from core.types.money import Money


class MoneyMinorField(serializers.IntegerField):
    """
    Serializer field representing monetary amounts in minor integer units:
    - Serializes directly as an integer minor value (e.g. 150000).
    - Validates that amount is an integer >= 0 (or allows negative if specified).
    """

    def __init__(self, *args: Any, allow_negative: bool = False, **kwargs: Any) -> None:
        self.allow_negative = allow_negative
        if not allow_negative:
            kwargs.setdefault("min_value", 0)
        super().__init__(*args, **kwargs)

    def to_internal_value(self, data: Any) -> int:
        val = super().to_internal_value(data)
        if not self.allow_negative and val < 0:
            raise serializers.ValidationError("Monetary amounts cannot be negative.")
        return val


class MoneyObjectField(serializers.Field[Any, Any, Any, Any]):
    """
    Serializer field representing Money as a composite structure:
    { "amountMinor": 150000, "currency": "KES", "formatted": "KES 1,500.00" }
    """

    def to_representation(self, value: Any) -> dict[str, Any]:
        if isinstance(value, Money):
            money = value
        elif isinstance(value, int):
            money = Money(amount_minor=value, currency="KES")
        else:
            return {}

        return {
            "amountMinor": money.amount_minor,
            "currency": money.currency,
            "formatted": money.format(),
        }

    def to_internal_value(self, data: Any) -> Money:
        if isinstance(data, dict):
            minor = data.get("amountMinor")
            currency = data.get("currency", "KES")
            if minor is None or not isinstance(minor, int):
                raise serializers.ValidationError("amountMinor must be an integer.")
            return Money(amount_minor=minor, currency=currency)
        if isinstance(data, int):
            return Money(amount_minor=data, currency="KES")
        raise serializers.ValidationError("Invalid money format.")

from dataclasses import dataclass
from datetime import date


ALLOWED_CATEGORIES = frozenset(
    {"grocery", "restaurant", "cafe", "retail", "transport", "other"}
)


@dataclass(frozen=True)
class ValidatedReceipt:
    receipt_date: date
    store_name: str
    store_category: str
    items: list[dict]
    total_amount: int | float


def validate_receipt(receipt: dict) -> ValidatedReceipt:
    receipt_date = _parse_date(receipt.get("receipt_date"))

    category = receipt.get("store_category")
    if category not in ALLOWED_CATEGORIES:
        raise ValueError("store_category must be an allowed category")

    items = receipt.get("items")
    if not isinstance(items, list) or not items:
        raise ValueError("items must not be empty")

    for item in items:
        quantity = item.get("quantity")
        if quantity <= 0:
            raise ValueError("quantity must be greater than zero")

        unit_price = item.get("unit_price")
        if unit_price < 0:
            raise ValueError("unit_price must not be negative")

    return ValidatedReceipt(
        receipt_date=receipt_date,
        store_name=receipt.get("store_name"),
        store_category=category,
        items=items,
        total_amount=receipt.get("total_amount"),
    )


def _parse_date(value: object) -> date:
    if not isinstance(value, str):
        raise ValueError("receipt_date must be a valid date")

    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise ValueError("receipt_date must be a valid date") from error

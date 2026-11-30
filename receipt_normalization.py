from datetime import date


ALLOWED_CATEGORIES = frozenset(
    {
        "restaurant",
        "cafe",
        "grocery",
        "clothing",
        "pharmacy",
        "beauty",
        "electronics",
        "other",
    }
)


def normalize_receipt(receipt: dict) -> dict:
    warnings = []
    normalized_items = []

    category = _normalize_category(receipt.get("store_category"))
    if receipt.get("store_category") is not None and category is None:
        warnings.append("store_category")

    receipt_date = _normalize_date(receipt.get("receipt_date"))
    if receipt.get("receipt_date") is not None and receipt_date is None:
        warnings.append("receipt_date")

    for item in receipt.get("items") or []:
        quantity = _to_int(item.get("quantity"))
        unit_price = _to_int(item.get("unit_price"))
        amount = _to_int(item.get("amount"))
        normalized_items.append(
            {
                "name": _strip_or_none(item.get("name")),
                "quantity": quantity,
                "unit_price": unit_price,
                "amount": amount,
            }
        )
        if item.get("quantity") is not None and quantity is None:
            warnings.append("quantity")
        if item.get("unit_price") is not None and unit_price is None:
            warnings.append("unit_price")
        if item.get("amount") is not None and amount is None:
            warnings.append("amount")

    total_amount = _to_int(receipt.get("total_amount"))
    if receipt.get("total_amount") is not None and total_amount is None:
        warnings.append("total_amount")

    return {
        "receipt_date": receipt_date,
        "store_name": _strip_or_none(receipt.get("store_name")),
        "store_category": category,
        "items": normalized_items,
        "total_amount": total_amount,
        "warnings": warnings,
    }


def _normalize_date(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    candidate = value.strip().replace("/", "-")
    try:
        return date.fromisoformat(candidate).isoformat()
    except ValueError:
        return None


def _normalize_category(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    candidate = value.strip().lower()
    return candidate if candidate in ALLOWED_CATEGORIES else None


def _strip_or_none(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    return value.strip()


def _to_int(value: object) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value.replace(",", "").strip())
        except ValueError:
            return None
    return None

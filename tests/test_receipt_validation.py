from datetime import date

import pytest

from receipt_validation import validate_receipt


ALLOWED_CATEGORY = "grocery"


def valid_receipt(**overrides):
    receipt = {
        "receipt_date": "2026-11-28",
        "store_name": "Example Mart",
        "store_category": ALLOWED_CATEGORY,
        "items": [
            {
                "name": "Milk",
                "quantity": 2,
                "unit_price": 2500,
                "amount": 5000,
            }
        ],
        "total_amount": 5000,
    }
    receipt.update(overrides)
    return receipt


def test_accepts_a_valid_receipt_date():
    result = validate_receipt(valid_receipt())

    assert result.receipt_date == date(2026, 11, 28)


@pytest.mark.parametrize("invalid_date", ["2026-02-30", "2026/11/28", "not-a-date"])
def test_rejects_an_invalid_receipt_date(invalid_date):
    with pytest.raises(ValueError, match="receipt_date"):
        validate_receipt(valid_receipt(receipt_date=invalid_date))


@pytest.mark.parametrize("quantity", [0, -1])
def test_rejects_item_quantity_less_than_or_equal_to_zero(quantity):
    items = [{"name": "Milk", "quantity": quantity, "unit_price": 2500, "amount": 0}]

    with pytest.raises(ValueError, match="quantity"):
        validate_receipt(valid_receipt(items=items))


def test_rejects_negative_item_price():
    items = [{"name": "Milk", "quantity": 1, "unit_price": -1, "amount": -1}]

    with pytest.raises(ValueError, match="unit_price"):
        validate_receipt(valid_receipt(items=items))


@pytest.mark.parametrize("category", ["unknown", "", None])
def test_rejects_category_outside_the_allowed_categories(category):
    with pytest.raises(ValueError, match="store_category"):
        validate_receipt(valid_receipt(store_category=category))


def test_accepts_each_supported_category():
    for category in {"grocery", "restaurant", "cafe", "retail", "transport", "other"}:
        result = validate_receipt(valid_receipt(store_category=category))

        assert result.store_category == category


def test_rejects_an_empty_item_list():
    with pytest.raises(ValueError, match="items"):
        validate_receipt(valid_receipt(items=[]))

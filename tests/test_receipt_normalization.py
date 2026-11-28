from receipt_normalization import normalize_receipt


def test_normalizes_receipt_fields_without_inventing_values():
    result = normalize_receipt(
        {
            "receipt_date": "2026/11/28",
            "store_name": "  Example Mart  ",
            "store_category": " Grocery ",
            "items": [
                {
                    "name": "Milk",
                    "quantity": "2",
                    "unit_price": "2,500",
                    "amount": "5,000",
                }
            ],
            "total_amount": "5,000",
        }
    )

    assert result == {
        "receipt_date": "2026-11-28",
        "store_name": "Example Mart",
        "store_category": "grocery",
        "items": [
            {
                "name": "Milk",
                "quantity": 2,
                "unit_price": 2500,
                "amount": 5000,
            }
        ],
        "total_amount": 5000,
        "warnings": [],
    }


def test_keeps_unreadable_unit_price_as_none():
    result = normalize_receipt(
        {
            "items": [{"name": "Unknown", "quantity": "1", "unit_price": "?", "amount": "1,000"}]
        }
    )

    assert result["items"][0]["unit_price"] is None


def test_does_not_invent_missing_or_unconvertible_values_and_marks_review():
    result = normalize_receipt(
        {
            "receipt_date": "not-a-date",
            "store_name": None,
            "store_category": "not-supported",
            "items": [{"quantity": "many", "unit_price": "unknown", "amount": "1,000"}],
            "total_amount": "unknown",
        }
    )

    assert result["receipt_date"] is None
    assert result["store_name"] is None
    assert result["store_category"] is None
    assert result["items"][0]["quantity"] is None
    assert result["items"][0]["unit_price"] is None
    assert result["total_amount"] is None
    assert result["warnings"]


def test_normalizes_allowed_category_and_marks_unknown_category_for_review():
    assert normalize_receipt({"store_category": " RESTAURANT "})["store_category"] == "restaurant"

    result = normalize_receipt({"store_category": "department store"})

    assert result["store_category"] is None
    assert "store_category" in result["warnings"]

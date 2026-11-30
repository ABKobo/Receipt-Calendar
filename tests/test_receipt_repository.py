import pytest

from receipt_repository import ReceiptRepository


def confirmed_receipt(store_name="Market One", receipt_date="2026-11-30"):
    return {
        "receipt_date": receipt_date,
        "store_name": store_name,
        "store_category": "grocery",
        "items": [
            {"name": "Milk", "quantity": 2, "unit_price": 1500, "amount": 3000},
            {"name": "Bread", "quantity": 1, "unit_price": None, "amount": 2500},
        ],
        "total_amount": 5500,
        "source": "manual",
        "status": "confirmed",
        "reason": None,
        "warnings": ["unit_price"],
    }


def draft_receipt():
    receipt = confirmed_receipt()
    receipt["status"] = "draft"
    return receipt


@pytest.fixture
def repository(tmp_path):
    return ReceiptRepository(tmp_path / "test_receipts.sqlite3")


def test_initializes_database_schema_idempotently(tmp_path):
    db_path = tmp_path / "receipts.sqlite3"

    first = ReceiptRepository(db_path)
    second = ReceiptRepository(db_path)

    assert db_path.exists()
    assert first.schema_ready()
    assert second.schema_ready()


def test_saves_and_gets_confirmed_receipt_with_id_and_created_at(repository):
    receipt = confirmed_receipt()

    receipt_id = repository.save_confirmed(receipt)
    saved = repository.get_by_id(receipt_id)

    assert receipt_id
    assert saved["id"] == receipt_id
    assert saved["created_at"]
    assert saved["receipt_date"] == "2026-11-30"
    assert saved["store_name"] == receipt["store_name"]
    assert saved["store_category"] == receipt["store_category"]
    assert saved["total_amount"] == 5500
    assert saved["source"] == "manual"
    assert saved["status"] == "confirmed"
    assert saved["reason"] is None
    assert saved["warnings"] == ["unit_price"]


def test_saves_items_in_order_and_preserves_nullable_unit_price(repository):
    receipt_id = repository.save_confirmed(confirmed_receipt())

    saved = repository.get_by_id(receipt_id)

    assert saved["items"] == [
        {"name": "Milk", "quantity": 2, "unit_price": 1500, "amount": 3000},
        {"name": "Bread", "quantity": 1, "unit_price": None, "amount": 2500},
    ]


def test_receipts_and_items_remain_independent(repository):
    first_id = repository.save_confirmed(confirmed_receipt("Market One"))
    second_id = repository.save_confirmed(confirmed_receipt("Market Two", "2026-12-01"))

    first = repository.get_by_id(first_id)
    second = repository.get_by_id(second_id)

    assert first_id != second_id
    assert first["store_name"] == "Market One"
    assert second["store_name"] == "Market Two"
    assert first["items"] == second["items"]


def test_date_only_and_amount_values_are_preserved(repository):
    receipt = confirmed_receipt(receipt_date="2026-01-02")

    saved = repository.get_by_id(repository.save_confirmed(receipt))

    assert saved["receipt_date"] == "2026-01-02"
    assert saved["total_amount"] == 5500


def test_draft_is_rejected_by_confirmed_repository_and_not_persisted(repository):
    with pytest.raises(ValueError, match="confirmed"):
        repository.save_confirmed(draft_receipt())

    assert repository.list_confirmed() == []


def test_calendar_query_excludes_drafts(repository):
    confirmed_id = repository.save_confirmed(confirmed_receipt())

    calendar_receipts = repository.list_calendar("2026-11-30")

    assert [receipt["id"] for receipt in calendar_receipts] == [confirmed_id]
    assert all(receipt["status"] == "confirmed" for receipt in calendar_receipts)


def test_repository_does_not_auto_confirm_or_merge_receipts(repository):
    first_id = repository.save_confirmed(confirmed_receipt("Market One"))
    second_id = repository.save_confirmed(confirmed_receipt("Market Two"))

    saved_first = repository.get_by_id(first_id)
    saved_second = repository.get_by_id(second_id)

    assert saved_first["status"] == "confirmed"
    assert saved_second["status"] == "confirmed"
    assert saved_first["id"] != saved_second["id"]

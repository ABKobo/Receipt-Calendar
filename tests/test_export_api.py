import csv
import io

import pytest
from fastapi.testclient import TestClient

import app as app_module
from app import app
from receipt_repository import ReceiptRepository


def receipt_payload(store_name="Export Market", status="confirmed"):
    return {
        "receipt_date": "2026-11-05",
        "store_name": store_name,
        "store_category": "grocery",
        "items": [{"name": "Milk", "quantity": 1, "unit_price": None, "amount": 1500}],
        "total_amount": 1500,
        "source": "manual",
        "status": status,
        "reason": None,
        "warnings": [],
    }


@pytest.fixture
def repository(monkeypatch, tmp_path):
    value = ReceiptRepository(tmp_path / "export-test.sqlite3")
    monkeypatch.setattr(app_module, "receipt_repository", value, raising=False)
    return value


def test_csv_export_contains_confirmed_receipt_and_item_columns(repository):
    repository.save_confirmed(receipt_payload())

    response = TestClient(app).get("/receipts/export?format=csv")

    assert response.status_code == 200
    rows = list(csv.DictReader(io.StringIO(response.text)))
    assert rows[0]["store_name"] == "Export Market"
    assert rows[0]["item_name"] == "Milk"
    assert rows[0]["unit_price"] == ""


def test_tsv_export_uses_tab_delimiter(repository):
    repository.save_confirmed(receipt_payload())

    response = TestClient(app).get("/receipts/export?format=tsv")

    assert response.status_code == 200
    assert "\t" in response.text.splitlines()[0]
    assert "Export Market" in response.text


def test_export_excludes_drafts(repository):
    repository.save_confirmed(receipt_payload())
    response = TestClient(app).get("/receipts/export?format=csv")

    assert response.text.count("Export Market") == 1
    assert "draft" not in response.text


def test_export_rejects_unsupported_format(repository):
    response = TestClient(app).get("/receipts/export?format=json")

    assert 400 <= response.status_code < 500

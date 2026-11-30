import pytest
from fastapi.testclient import TestClient

import app as app_module
from app import app
from receipt_repository import ReceiptRepository


def receipt_payload(store_name="Market One", status="draft"):
    return {
        "receipt_date": "2026-11-30",
        "store_name": store_name,
        "store_category": "grocery",
        "items": [
            {"name": "Milk", "quantity": 2, "unit_price": 1500, "amount": 3000},
            {"name": "Bread", "quantity": 1, "unit_price": None, "amount": 2500},
        ],
        "total_amount": 5500,
        "source": "manual",
        "status": status,
        "reason": None,
        "warnings": ["unit_price"],
    }


@pytest.fixture
def repository(monkeypatch, tmp_path):
    value = ReceiptRepository(tmp_path / "api-test.sqlite3")
    monkeypatch.setattr(app_module, "receipt_repository", value, raising=False)
    return value


def test_confirm_saves_receipt_and_returns_id_with_confirmed_status(repository):
    response = TestClient(app).post("/receipts/confirm", json=receipt_payload())

    assert response.status_code == 200
    body = response.json()
    assert body["id"]
    assert body["status"] == "confirmed"
    assert repository.get_by_id(body["id"])["status"] == "confirmed"


def test_confirm_preserves_items_order_nullable_unit_price_and_date(repository):
    response = TestClient(app).post("/receipts/confirm", json=receipt_payload())

    assert response.status_code == 200
    saved = repository.get_by_id(response.json()["id"])

    assert saved["receipt_date"] == "2026-11-30"
    assert saved["items"] == [
        {"name": "Milk", "quantity": 2, "unit_price": 1500, "amount": 3000},
        {"name": "Bread", "quantity": 1, "unit_price": None, "amount": 2500},
    ]


def test_confirm_server_sets_confirmed_even_when_client_sends_draft(repository):
    response = TestClient(app).post(
        "/receipts/confirm", json=receipt_payload(status="draft")
    )

    assert response.status_code == 200
    assert response.json()["status"] == "confirmed"


@pytest.mark.parametrize("payload", [{}, {"store_name": "Missing fields"}])
def test_confirm_rejects_missing_required_fields(repository, payload):
    response = TestClient(app).post("/receipts/confirm", json=payload)

    assert 400 <= response.status_code < 500


def test_confirm_failure_returns_safe_error_without_raw_exception(monkeypatch, repository):
    def fail(_receipt):
        raise RuntimeError("secret API key and receipt PII")

    monkeypatch.setattr(repository, "save_confirmed", fail)

    response = TestClient(app).post("/receipts/confirm", json=receipt_payload())

    assert response.status_code == 422
    assert "secret API key" not in response.text
    assert "receipt PII" not in response.text


def test_get_receipts_returns_empty_list_for_empty_database(repository):
    response = TestClient(app).get("/receipts")

    assert response.status_code == 200
    assert response.json() == []


def test_get_receipts_returns_independent_confirmed_receipts(repository):
    first_id = repository.save_confirmed(receipt_payload("Market One", "confirmed"))
    second_id = repository.save_confirmed(receipt_payload("Market Two", "confirmed"))

    response = TestClient(app).get("/receipts")

    assert response.status_code == 200
    values = response.json()
    assert [value["id"] for value in values] == [first_id, second_id]
    assert [value["store_name"] for value in values] == ["Market One", "Market Two"]
    assert all(value["status"] == "confirmed" for value in values)


def test_get_receipt_returns_items_for_existing_id(repository):
    receipt_id = repository.save_confirmed(receipt_payload(status="confirmed"))

    response = TestClient(app).get(f"/receipts/{receipt_id}")

    assert response.status_code == 200
    assert response.json()["id"] == receipt_id
    assert response.json()["items"][1]["name"] == "Bread"


def test_get_receipt_returns_404_for_unknown_id(repository):
    response = TestClient(app).get("/receipts/does-not-exist")

    assert response.status_code == 404


def test_get_receipt_does_not_mix_items_between_receipts(repository):
    first_id = repository.save_confirmed(receipt_payload("Market One", "confirmed"))
    repository.save_confirmed(receipt_payload("Market Two", "confirmed"))

    response = TestClient(app).get(f"/receipts/{first_id}")

    assert response.status_code == 200
    assert response.json()["store_name"] == "Market One"
    assert all(item["name"] in {"Milk", "Bread"} for item in response.json()["items"])


def test_health_and_analyze_endpoints_remain_available(repository, monkeypatch):
    health = TestClient(app).get("/health")

    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    class FakeAnalyzer:
        def analyze(self, _image):
            return {
                "receipt_date": "2026-11-30",
                "store_name": "Draft Store",
                "store_category": "grocery",
                "items": [],
                "total_amount": None,
                "source": "manual",
                "status": "draft",
                "warnings": [],
            }

    monkeypatch.setattr(app_module, "receipt_analyzer", FakeAnalyzer(), raising=False)
    monkeypatch.setattr(
        app_module,
        "analyze_receipt_workflow",
        lambda images, analyzer: [analyzer.analyze(images[0])],
        raising=False,
    )
    analyze = TestClient(app).post(
        "/receipts/analyze", files={"image": ("receipt.jpg", b"\xff\xd8\xffx", "image/jpeg")}
    )

    assert analyze.status_code == 200
    assert analyze.json()["status"] == "draft"
    assert repository.list_confirmed() == []

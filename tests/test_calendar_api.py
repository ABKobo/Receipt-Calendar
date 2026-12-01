import pytest
from fastapi.testclient import TestClient

import app as app_module
from app import app
from receipt_repository import ReceiptRepository


def receipt_payload(store_name="Market One", receipt_date="2026-11-15"):
    return {
        "receipt_date": receipt_date,
        "store_name": store_name,
        "store_category": "grocery",
        "items": [{"name": "Milk", "quantity": 1, "unit_price": None, "amount": 1500}],
        "total_amount": 1500,
        "source": "manual",
        "status": "confirmed",
        "reason": None,
        "warnings": ["unit_price"],
    }


@pytest.fixture
def repository(monkeypatch, tmp_path):
    value = ReceiptRepository(tmp_path / "calendar-test.sqlite3")
    monkeypatch.setattr(app_module, "receipt_repository", value, raising=False)
    return value


def test_calendar_returns_month_and_empty_days_for_empty_month(repository):
    response = TestClient(app).get("/calendar?month=2026-11")

    assert response.status_code == 200
    assert response.json() == {"month": "2026-11", "days": {}, "total_amount": 0}


def test_calendar_groups_confirmed_receipt_by_date(repository):
    receipt_id = repository.save_confirmed(receipt_payload())

    response = TestClient(app).get("/calendar?month=2026-11")

    assert response.status_code == 200
    body = response.json()
    assert body["month"] == "2026-11"
    assert body["days"]["2026-11-15"][0]["id"] == receipt_id
    assert body["days"]["2026-11-15"][0]["status"] == "confirmed"


def test_calendar_includes_first_and_last_day_but_excludes_adjacent_months(repository):
    first = repository.save_confirmed(receipt_payload("First", "2026-11-01"))
    last = repository.save_confirmed(receipt_payload("Last", "2026-11-30"))
    repository.save_confirmed(receipt_payload("Previous", "2026-10-31"))
    repository.save_confirmed(receipt_payload("Next", "2026-12-01"))

    response = TestClient(app).get("/calendar?month=2026-11")

    assert response.status_code == 200
    days = response.json()["days"]
    assert set(days) == {"2026-11-01", "2026-11-30"}
    assert days["2026-11-01"][0]["id"] == first
    assert days["2026-11-30"][0]["id"] == last


def test_calendar_returns_multiple_same_day_receipts_independently(repository):
    first = repository.save_confirmed(receipt_payload("First"))
    second = repository.save_confirmed(receipt_payload("Second"))

    response = TestClient(app).get("/calendar?month=2026-11")

    assert response.status_code == 200
    values = response.json()["days"]["2026-11-15"]
    assert {value["id"] for value in values} == {first, second}
    assert {value["store_name"] for value in values} == {"First", "Second"}
    assert all(len(value["items"]) == 1 for value in values)


def test_calendar_preserves_receipt_contract(repository):
    repository.save_confirmed(receipt_payload())

    response = TestClient(app).get("/calendar?month=2026-11")
    assert response.status_code == 200
    value = response.json()["days"]["2026-11-15"][0]

    assert set(value) >= {
        "id",
        "receipt_date",
        "store_name",
        "store_category",
        "items",
        "total_amount",
        "source",
        "status",
        "reason",
        "warnings",
    }
    assert value["receipt_date"] == "2026-11-15"
    assert value["warnings"] == ["unit_price"]


def test_calendar_does_not_show_analyze_draft(monkeypatch, repository):
    class FakeAnalyzer:
        def analyze(self, _image):
            return {
                "receipt_date": "2026-11-15",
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
    calendar = TestClient(app).get("/calendar?month=2026-11")
    assert calendar.status_code == 200
    assert calendar.json()["days"] == {}


@pytest.mark.parametrize("query", ["", "202611", "2026-13", "2026-00", "invalid"])
def test_calendar_rejects_invalid_month(query, repository):
    url = "/calendar" if not query else f"/calendar?month={query}"

    response = TestClient(app).get(url)

    assert 400 <= response.status_code < 500
    assert "traceback" not in response.text.lower()


def test_calendar_health_and_existing_receipt_apis_regressions(repository):
    client = TestClient(app)

    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/receipts").status_code == 200
    assert client.get("/receipts/unknown").status_code == 404

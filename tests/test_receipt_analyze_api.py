import pytest
from fastapi.testclient import TestClient

import app as app_module
from app import app


JPEG = b"\xff\xd8\xff" + b"jpeg-payload"
PNG = b"\x89PNG\r\n\x1a\n" + b"png-payload"
LIMIT = 5 * 1024 * 1024


class FakeAnalyzer:
    def __init__(self, result=None, error=None):
        self.result = result or {
            "receipt_date": "2026-11-30",
            "store_name": "Test Store",
            "store_category": "grocery",
            "items": [{"name": "Item", "quantity": 1, "unit_price": 100, "amount": 100}],
            "total_amount": 100,
            "source": "llm",
            "status": "draft",
            "warnings": [],
        }
        self.error = error
        self.images = []

    def analyze(self, image):
        self.images.append(image)
        if self.error:
            raise self.error
        return self.result


@pytest.fixture
def fake_workflow(monkeypatch):
    fake = FakeAnalyzer()
    calls = []

    def workflow(images, analyzer):
        calls.append((images, analyzer))
        return [analyzer.analyze(image) for image in images]

    monkeypatch.setattr(app_module, "receipt_analyzer", fake, raising=False)
    monkeypatch.setattr(app_module, "analyze_receipt_workflow", workflow, raising=False)
    return fake, calls


def test_analyze_accepts_jpeg_and_returns_draft(fake_workflow):
    fake, _ = fake_workflow

    response = TestClient(app).post(
        "/receipts/analyze", files={"image": ("receipt.jpg", JPEG, "image/jpeg")}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "draft"
    assert response.json()["source"] == "llm"
    assert fake.images == [JPEG]


def test_analyze_accepts_png(fake_workflow):
    response = TestClient(app).post(
        "/receipts/analyze", files={"image": ("receipt.png", PNG, "image/png")}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "draft"


def test_analyze_passes_one_image_to_workflow_and_uses_injected_analyzer(fake_workflow):
    fake, calls = fake_workflow

    response = TestClient(app).post(
        "/receipts/analyze", files={"image": ("receipt.jpg", JPEG, "text/plain")}
    )

    assert response.status_code == 200
    assert len(calls) == 1
    assert calls[0][0] == [JPEG]
    assert calls[0][1] is fake


def test_analyze_preserves_existing_receipt_dict_schema(fake_workflow):
    response = TestClient(app).post(
        "/receipts/analyze", files={"image": ("receipt.jpg", JPEG, "image/jpeg")}
    )

    assert set(response.json()) == {
        "receipt_date",
        "store_name",
        "store_category",
        "items",
        "total_amount",
        "source",
        "status",
        "warnings",
    }


@pytest.mark.parametrize(
    "payload",
    [b"", b"not-an-image", b"GIF89a"],
)
def test_invalid_upload_is_rejected_without_analyzer_call(payload, fake_workflow):
    fake, calls = fake_workflow

    response = TestClient(app).post(
        "/receipts/analyze", files={"image": ("receipt.bin", payload, "image/jpeg")}
    )

    assert 400 <= response.status_code < 500
    assert fake.images == []
    assert calls == []


def test_exactly_5mb_is_accepted(fake_workflow):
    payload = b"\xff\xd8\xff" + b"x" * (LIMIT - 3)

    response = TestClient(app).post(
        "/receipts/analyze", files={"image": ("large.jpg", payload, "image/jpeg")}
    )

    assert response.status_code == 200


def test_over_5mb_is_rejected_without_analyzer_call(fake_workflow):
    fake, calls = fake_workflow
    payload = b"\xff\xd8\xff" + b"x" * (LIMIT - 2)

    response = TestClient(app).post(
        "/receipts/analyze", files={"image": ("large.jpg", payload, "image/jpeg")}
    )

    assert response.status_code == 413
    assert fake.images == []
    assert calls == []


def test_analyzer_failure_does_not_expose_raw_exception(fake_workflow):
    fake, calls = fake_workflow
    fake.error = RuntimeError("secret API key and receipt PII")

    response = TestClient(app).post(
        "/receipts/analyze", files={"image": ("receipt.jpg", JPEG, "image/jpeg")}
    )

    assert response.status_code < 500
    assert "secret API key" not in response.text
    assert "receipt PII" not in response.text
    assert calls == [] or fake.images == [JPEG]


def test_health_endpoint_regression():
    response = TestClient(app).get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

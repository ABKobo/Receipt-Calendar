import json

from receipt_analysis_workflow import analyze_receipt_workflow
from real_receipt_analyzer import RealReceiptAnalyzer


IMAGE = b"\xff\xd8\xffreceipt"


class FakeClient:
    def __init__(self):
        self.calls = []

    def analyze(self, image_bytes, prompt, api_key):
        self.calls.append((image_bytes, prompt, api_key))
        return json.dumps(
            {
                "receipt_date": "2026-11-28",
                "store_name": "Example Store",
                "store_category": "grocery",
                "items": [{"name": "Milk", "quantity": "1", "unit_price": "2500", "amount": "2500"}],
                "total_amount": "2500",
            }
        )


def test_wrapper_exposes_analyze_image_interface_and_returns_draft():
    client = FakeClient()
    analyzer = RealReceiptAnalyzer(client=client, api_key="test-key")

    result = analyzer.analyze(IMAGE)

    assert client.calls[0][0] == IMAGE
    assert client.calls[0][2] == "test-key"
    assert result["store_name"] == "Example Store"
    assert result["source"] == "llm"
    assert result["status"] == "draft"


def test_wrapper_can_be_passed_to_existing_workflow_without_api_call():
    client = FakeClient()
    analyzer = RealReceiptAnalyzer(client=client, api_key="test-key")

    results = analyze_receipt_workflow([IMAGE], analyzer)

    assert len(results) == 1
    assert results[0]["status"] == "draft"
    assert results[0]["source"] == "llm"
    assert client.calls[0][0] == IMAGE


def test_wrapper_uses_default_openai_client_when_client_is_not_injected(monkeypatch):
    fake_client = FakeClient()

    class FakeOpenAIClient:
        def __new__(cls):
            return fake_client

    monkeypatch.setattr("real_receipt_analyzer.OpenAIVisionClient", FakeOpenAIClient)

    analyzer = RealReceiptAnalyzer(api_key="test-key")

    assert analyzer.client is fake_client

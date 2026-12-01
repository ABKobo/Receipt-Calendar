import json

from vision_receipt_analyzer import analyze_receipt_image


VALID_JPEG = b"\xff\xd8\xff" + b"receipt-image"


class FakeVisionClient:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def analyze(self, image_bytes, prompt, api_key):
        self.calls.append((image_bytes, prompt, api_key))
        return self.response


def valid_llm_response():
    return json.dumps(
        {
            "receipt_date": "2026/11/28",
            "store_name": "  Example Mart  ",
            "store_category": "grocery",
            "items": [
                {"name": "Milk", "quantity": "2", "unit_price": "2,500", "amount": "5,000"}
            ],
            "total_amount": "5,000",
        }
    )


def test_sends_image_to_client_and_returns_normalized_draft():
    client = FakeVisionClient(valid_llm_response())

    result = analyze_receipt_image(VALID_JPEG, client, api_key="test-key")

    assert client.calls[0][0] == VALID_JPEG
    assert "receipt_date" in client.calls[0][1]
    assert "total_amount" in client.calls[0][1]
    assert client.calls[0][2] == "test-key"
    assert result["receipt_date"] == "2026-11-28"
    assert result["store_name"] == "Example Mart"
    assert result["items"][0]["quantity"] == 2
    assert result["source"] == "llm"
    assert result["status"] == "draft"


def test_uses_environment_api_key_when_not_explicitly_provided(monkeypatch):
    monkeypatch.setenv("VISION_LLM_API_KEY", "environment-key")
    client = FakeVisionClient(valid_llm_response())

    analyze_receipt_image(VALID_JPEG, client)

    assert client.calls[0][2] == "environment-key"


def test_uses_baze_environment_api_key_when_baze_provider_selected(monkeypatch):
    monkeypatch.setenv("VISION_LLM_PROVIDER", "baze")
    monkeypatch.delenv("VISION_LLM_API_KEY", raising=False)
    monkeypatch.setenv("BAZE_API_KEY", "baze-environment-key")
    client = FakeVisionClient(valid_llm_response())

    analyze_receipt_image(VALID_JPEG, client)

    assert client.calls[0][2] == "baze-environment-key"


def test_prompt_constrains_category_to_supported_values():
    client = FakeVisionClient(valid_llm_response())

    analyze_receipt_image(VALID_JPEG, client, api_key="test-key")

    prompt = client.calls[0][1]
    assert "grocery, restaurant, cafe, retail, transport, other" in prompt


def test_returns_manual_fallback_when_client_fails():
    class FailingClient:
        def analyze(self, image_bytes, prompt, api_key):
            raise TimeoutError("timed out")

    result = analyze_receipt_image(VALID_JPEG, FailingClient(), api_key="test-key")

    assert result["source"] == "manual"
    assert result["status"] == "draft"
    assert result["reason"] == "llm_request_failed"


def test_returns_manual_fallback_when_response_is_not_json():
    result = analyze_receipt_image(
        VALID_JPEG,
        FakeVisionClient("not-json"),
        api_key="test-key",
    )

    assert result["source"] == "manual"
    assert result["reason"] == "llm_invalid_json"


def test_returns_manual_fallback_when_validation_fails():
    invalid = json.dumps(
        {
            "receipt_date": "2026-11-28",
            "store_name": "Example",
            "store_category": "grocery",
            "items": [{"name": "Milk", "quantity": "0", "unit_price": "1,000", "amount": "0"}],
            "total_amount": "0",
        }
    )

    result = analyze_receipt_image(VALID_JPEG, FakeVisionClient(invalid), api_key="test-key")

    assert result["source"] == "manual"
    assert result["reason"] == "validation_failed"


def test_rejects_unsupported_or_oversized_images_without_calling_client():
    client = FakeVisionClient(valid_llm_response())

    result = analyze_receipt_image(b"not-an-image", client, api_key="test-key")

    assert result["source"] == "manual"
    assert result["reason"] == "invalid_image"
    assert client.calls == []

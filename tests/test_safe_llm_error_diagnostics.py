import json
import sys
import types

from openai_vision_client import OpenAIVisionClient, OpenAIVisionClientError
from vision_receipt_analyzer import analyze_receipt_image


IMAGE = b"\xff\xd8\xffreceipt"


def test_missing_api_key_has_safe_machine_readable_code(monkeypatch):
    monkeypatch.delenv("VISION_LLM_API_KEY", raising=False)

    try:
        OpenAIVisionClient().analyze(IMAGE, "prompt")
    except OpenAIVisionClientError as error:
        assert error.code == "api_key_missing"
        assert "VISION_LLM_API_KEY" in str(error)
        assert "secret" not in str(error).lower()


def test_openai_authentication_error_is_classified_without_original_message(monkeypatch):
    class AuthenticationError(Exception):
        pass

    class FakeResponses:
        def create(self, **kwargs):
            raise AuthenticationError("invalid api key secret-value")

    class FakeOpenAI:
        def __init__(self, api_key, **kwargs):
            self.responses = FakeResponses()

    monkeypatch.setitem(sys.modules, "openai", types.SimpleNamespace(OpenAI=FakeOpenAI))

    try:
        OpenAIVisionClient().analyze(IMAGE, "prompt", "secret-value")
    except OpenAIVisionClientError as error:
        assert error.code == "authentication"
        assert "secret-value" not in str(error)
        assert "invalid api key" not in str(error).lower()


def test_analyzer_keeps_manual_fallback_and_uses_diagnostic_reason():
    class FailingClient:
        def analyze(self, image_bytes, prompt, api_key):
            raise OpenAIVisionClientError("safe diagnostic", code="rate_limit")

    result = analyze_receipt_image(IMAGE, FailingClient(), api_key="test-key")

    assert result["source"] == "manual"
    assert result["status"] == "draft"
    assert result["reason"] == "llm_rate_limit"
    assert "test-key" not in json.dumps(result)
    assert IMAGE.decode("latin1") not in json.dumps(result)


def test_diagnostic_error_does_not_log_secrets(monkeypatch, caplog):
    class FailingClient:
        def analyze(self, image_bytes, prompt, api_key):
            raise OpenAIVisionClientError("safe diagnostic", code="network")

    analyze_receipt_image(IMAGE, FailingClient(), api_key="test-key")

    assert "test-key" not in caplog.text
    assert IMAGE.decode("latin1") not in caplog.text

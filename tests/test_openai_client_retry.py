import sys
import types

import pytest

from openai_vision_client import OpenAIVisionClient, OpenAIVisionClientError
from openai_vision_client import _classify_error


def test_openai_client_disables_sdk_retries(monkeypatch):
    constructor_kwargs = {}

    class FakeOpenAI:
        def __init__(self, **kwargs):
            constructor_kwargs.update(kwargs)
            self.responses = types.SimpleNamespace(
                create=lambda **request: types.SimpleNamespace(output_text="{}")
            )

    monkeypatch.setitem(sys.modules, "openai", types.SimpleNamespace(OpenAI=FakeOpenAI))

    OpenAIVisionClient().analyze(b"\xff\xd8\xffreceipt", "prompt", "test-key")

    assert constructor_kwargs["max_retries"] == 0
    assert constructor_kwargs["api_key"] == "test-key"


def test_uses_baze_gateway_key_and_base_url_when_selected(monkeypatch):
    constructor_kwargs = {}

    class FakeOpenAI:
        def __init__(self, **kwargs):
            constructor_kwargs.update(kwargs)
            self.chat = types.SimpleNamespace(
                completions=types.SimpleNamespace(
                    create=lambda **request: types.SimpleNamespace(
                        choices=[
                            types.SimpleNamespace(
                                message=types.SimpleNamespace(content="{}")
                            )
                        ]
                    )
                )
            )

    monkeypatch.setitem(sys.modules, "openai", types.SimpleNamespace(OpenAI=FakeOpenAI))
    monkeypatch.setenv("VISION_LLM_PROVIDER", "baze")
    monkeypatch.delenv("VISION_LLM_API_KEY", raising=False)
    monkeypatch.setenv("BAZE_API_KEY", "baze-test-key")
    monkeypatch.setenv("BAZE_BASE_URL", "https://gateway.example/v1")

    OpenAIVisionClient().analyze(b"\xff\xd8\xffreceipt", "prompt")

    assert constructor_kwargs["api_key"] == "baze-test-key"
    assert constructor_kwargs["base_url"] == "https://gateway.example/v1"
    assert constructor_kwargs["max_retries"] == 0


def test_openai_provider_does_not_use_baze_key(monkeypatch):
    constructor_kwargs = {}

    class FakeOpenAI:
        def __init__(self, **kwargs):
            constructor_kwargs.update(kwargs)
            self.responses = types.SimpleNamespace(
                create=lambda **request: types.SimpleNamespace(output_text="{}")
            )

    monkeypatch.setitem(sys.modules, "openai", types.SimpleNamespace(OpenAI=FakeOpenAI))
    monkeypatch.setenv("VISION_LLM_PROVIDER", "openai")
    monkeypatch.setenv("VISION_LLM_API_KEY", "openai-test-key")
    monkeypatch.setenv("BAZE_API_KEY", "baze-test-key")

    OpenAIVisionClient().analyze(b"\xff\xd8\xffreceipt", "prompt")

    assert constructor_kwargs["api_key"] == "openai-test-key"
    assert "base_url" not in constructor_kwargs


def test_baze_uses_chat_completions_with_vision_payload(monkeypatch):
    calls = []

    class FakeOpenAI:
        def __init__(self, **kwargs):
            self.chat = types.SimpleNamespace(
                completions=types.SimpleNamespace(create=self.create)
            )

        def create(self, **request):
            calls.append(request)
            return types.SimpleNamespace(
                choices=[types.SimpleNamespace(message=types.SimpleNamespace(content='{"ok": true}'))]
            )

    monkeypatch.setitem(sys.modules, "openai", types.SimpleNamespace(OpenAI=FakeOpenAI))
    monkeypatch.setenv("VISION_LLM_PROVIDER", "baze")
    monkeypatch.setenv("BAZE_API_KEY", "baze-test-key")

    result = OpenAIVisionClient(model="gpt-4o-mini").analyze(b"\xff\xd8\xffreceipt", "prompt")

    assert result == '{"ok": true}'
    assert calls[0]["model"] == "gpt-4o-mini"
    assert calls[0]["messages"][0]["content"][1]["type"] == "image_url"


def test_classifies_provider_http_status_safely():
    class ProviderError(Exception):
        def __init__(self, status_code):
            self.status_code = status_code

    assert _classify_error(ProviderError(401)) == "authentication"
    assert _classify_error(ProviderError(403)) == "authentication"
    assert _classify_error(ProviderError(404)) == "invalid_request"
    assert _classify_error(ProviderError(429)) == "rate_limit"


def test_rejects_malformed_baze_response_without_raw_error(monkeypatch):
    class FakeOpenAI:
        def __init__(self, **kwargs):
            self.chat = types.SimpleNamespace(
                completions=types.SimpleNamespace(
                    create=lambda **request: types.SimpleNamespace(choices=[])
                )
            )

    monkeypatch.setitem(sys.modules, "openai", types.SimpleNamespace(OpenAI=FakeOpenAI))
    monkeypatch.setenv("VISION_LLM_PROVIDER", "baze")
    monkeypatch.setenv("BAZE_API_KEY", "baze-test-key")

    with pytest.raises(OpenAIVisionClientError) as error:
        OpenAIVisionClient().analyze(b"\xff\xd8\xffreceipt", "prompt")

    assert error.value.code == "provider_response_invalid"

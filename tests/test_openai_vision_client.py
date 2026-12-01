import base64
import socket
import ssl
import sys
import types

import pytest

from openai_vision_client import OpenAIVisionClient, OpenAIVisionClientError, _classify_error


IMAGE_BYTES = b"\xff\xd8\xffreceipt"


class FakeResponses:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return self.response


class FakeOpenAI:
    responses = None
    init_calls = []

    def __init__(self, api_key, **kwargs):
        self.init_calls.append(api_key)
        self.responses = type("ResponsesNamespace", (), {"create": FakeOpenAI.responses.create})()


def install_fake_openai(monkeypatch, responses):
    FakeOpenAI.responses = responses
    FakeOpenAI.init_calls = []
    monkeypatch.setitem(sys.modules, "openai", types.SimpleNamespace(OpenAI=FakeOpenAI))


def test_sends_prompt_and_image_data_url_to_responses_api(monkeypatch):
    responses = FakeResponses(response=types.SimpleNamespace(output_text='{"ok": true}'))
    install_fake_openai(monkeypatch, responses)

    result = OpenAIVisionClient(model="test-vision").analyze(IMAGE_BYTES, "Extract receipt JSON", "secret-key")

    assert result == '{"ok": true}'
    assert FakeOpenAI.init_calls == ["secret-key"]
    call = responses.calls[0]
    assert call["model"] == "test-vision"
    assert call["input"][0]["content"][0]["text"] == "Extract receipt JSON"
    image_part = call["input"][0]["content"][1]
    assert image_part["type"] == "input_image"
    assert image_part["image_url"].startswith("data:image/jpeg;base64,")
    assert base64.b64decode(image_part["image_url"].split(",", 1)[1]) == IMAGE_BYTES


def test_uses_configured_model_and_environment_api_key(monkeypatch):
    responses = FakeResponses(response=types.SimpleNamespace(output_text="{}"))
    install_fake_openai(monkeypatch, responses)
    monkeypatch.setenv("VISION_LLM_MODEL", "configured-vision")
    monkeypatch.setenv("VISION_LLM_API_KEY", "environment-secret")

    OpenAIVisionClient().analyze(IMAGE_BYTES, "prompt", None)

    assert FakeOpenAI.init_calls == ["environment-secret"]
    assert responses.calls[0]["model"] == "configured-vision"


def test_uses_gpt_5_6_luna_as_default_model(monkeypatch):
    responses = FakeResponses(response=types.SimpleNamespace(output_text="{}"))
    install_fake_openai(monkeypatch, responses)
    monkeypatch.delenv("VISION_LLM_MODEL", raising=False)

    OpenAIVisionClient().analyze(IMAGE_BYTES, "prompt", "secret")

    assert responses.calls[0]["model"] == "gpt-5.6-luna"


def test_returns_png_data_url_for_png_bytes(monkeypatch):
    responses = FakeResponses(response=types.SimpleNamespace(output_text="{}"))
    install_fake_openai(monkeypatch, responses)

    OpenAIVisionClient().analyze(b"\x89PNG\r\n\x1a\nimage", "prompt", "secret")

    assert responses.calls[0]["input"][0]["content"][1]["image_url"].startswith(
        "data:image/png;base64,"
    )


def test_wraps_sdk_errors_without_exposing_api_key(monkeypatch):
    responses = FakeResponses(error=RuntimeError("provider failure secret-key"))
    install_fake_openai(monkeypatch, responses)

    with pytest.raises(OpenAIVisionClientError) as error:
        OpenAIVisionClient().analyze(IMAGE_BYTES, "prompt", "secret-key")

    assert "secret-key" not in str(error.value)


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (socket.gaierror("dns failure"), "network_dns"),
        (ConnectionRefusedError("connection refused"), "network_connection_refused"),
        (TimeoutError("timed out"), "network_timeout"),
        (ssl.SSLError("tls failure"), "network_tls"),
        (ConnectionError("connection failed"), "network_other"),
    ],
)
def test_classifies_network_errors_without_exposing_messages(error, expected):
    code = _classify_error(error)

    assert code == expected
    assert str(error) not in code


def test_network_fallback_preserves_safe_code_without_raw_error(monkeypatch):
    responses = FakeResponses(error=ConnectionRefusedError("refused secret-key"))
    install_fake_openai(monkeypatch, responses)

    with pytest.raises(OpenAIVisionClientError) as error:
        OpenAIVisionClient().analyze(IMAGE_BYTES, "prompt", "secret-key")

    assert error.value.code == "network_connection_refused"
    assert "secret-key" not in str(error.value)
    assert "refused" not in str(error.value)

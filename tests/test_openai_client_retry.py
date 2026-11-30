import sys
import types

from openai_vision_client import OpenAIVisionClient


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

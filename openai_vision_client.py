import base64
import os
import socket
import ssl


class OpenAIVisionClientError(RuntimeError):
    """Safe adapter error that never contains credentials."""

    def __init__(self, message: str, code: str = "unknown"):
        super().__init__(message)
        self.code = code


class OpenAIVisionClient:
    def __init__(self, model: str | None = None):
        self.model = model or os.getenv("VISION_LLM_MODEL", "gpt-5.6-luna")

    def analyze(self, image_bytes: bytes, prompt: str, api_key: str | None = None) -> str:
        provider = os.getenv("VISION_LLM_PROVIDER", "openai").strip().lower()
        if provider == "baze":
            key = api_key or os.getenv("BAZE_API_KEY")
            base_url = os.getenv(
                "BAZE_BASE_URL", "https://factchat-cloud.mindlogic.ai/v1/gateway"
            )
        else:
            key = api_key or os.getenv("VISION_LLM_API_KEY")
            base_url = os.getenv("VISION_LLM_BASE_URL")
        if not key:
            key_variable = "BAZE_API_KEY" if provider == "baze" else "VISION_LLM_API_KEY"
            raise OpenAIVisionClientError(
                f"{key_variable} is not configured",
                code="api_key_missing",
            )

        data_url = _image_data_url(image_bytes)
        try:
            from openai import OpenAI

            client_kwargs = {"api_key": key, "max_retries": 0}
            if base_url:
                client_kwargs["base_url"] = base_url
            client = OpenAI(**client_kwargs)
            if provider == "baze":
                response = client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt},
                                {"type": "image_url", "image_url": {"url": data_url}},
                            ],
                        }
                    ],
                )
                try:
                    content = response.choices[0].message.content
                except (AttributeError, IndexError, TypeError) as error:
                    raise OpenAIVisionClientError(
                        "BAZE response format is invalid", code="provider_response_invalid"
                    ) from error
                if not isinstance(content, str):
                    raise OpenAIVisionClientError(
                        "BAZE response format is invalid", code="provider_response_invalid"
                    )
                return content

            response = client.responses.create(
                model=self.model,
                input=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "input_text", "text": prompt},
                            {"type": "input_image", "image_url": data_url},
                        ],
                    }
                ],
            )
            return response.output_text
        except OpenAIVisionClientError:
            raise
        except Exception as error:
            raise OpenAIVisionClientError(
                "OpenAI Vision request failed", code=_classify_error(error)
            ) from error

    def analyze_text(self, prompt: str, api_key: str | None = None) -> str:
        provider = os.getenv("VISION_LLM_PROVIDER", "openai").strip().lower()
        key = api_key or (os.getenv("BAZE_API_KEY") if provider == "baze" else os.getenv("VISION_LLM_API_KEY"))
        base_url = os.getenv("BAZE_BASE_URL") if provider == "baze" else os.getenv("VISION_LLM_BASE_URL")
        if not key:
            raise OpenAIVisionClientError("LLM key is not configured", code="api_key_missing")
        try:
            from openai import OpenAI
            kwargs = {"api_key": key, "max_retries": 0}
            if base_url:
                kwargs["base_url"] = base_url
            client = OpenAI(**kwargs)
            if provider == "baze":
                response = client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}],
                )
                return response.choices[0].message.content
            response = client.responses.create(model=self.model, input=prompt)
            return response.output_text
        except OpenAIVisionClientError:
            raise
        except Exception as error:
            raise OpenAIVisionClientError("LLM text request failed", code=_classify_error(error)) from error


def _classify_error(error: Exception) -> str:
    error_name = type(error).__name__.lower()
    status_code = getattr(error, "status_code", None)
    if not isinstance(status_code, int):
        status_code = None
    if status_code in {401, 403}:
        return "authentication"
    if status_code in {400, 404, 422}:
        return "invalid_request"
    if "authentication" in error_name or "permission" in error_name:
        return "authentication"
    if "ratelimit" in error_name or status_code == 429:
        return "rate_limit"
    if "badrequest" in error_name or "invalidrequest" in error_name:
        return "invalid_request"
    if isinstance(error, socket.gaierror):
        return "network_dns"
    if isinstance(error, ssl.SSLError):
        return "network_tls"
    if isinstance(error, (TimeoutError,)) or "timeout" in error_name:
        return "network_timeout"
    if isinstance(error, ConnectionRefusedError):
        return "network_connection_refused"
    if isinstance(error, ConnectionError) or "connection" in error_name:
        return "network_other"
    return "unknown"


def _image_data_url(image_bytes: bytes) -> str:
    if image_bytes.startswith(b"\xff\xd8\xff"):
        mime_type = "image/jpeg"
    elif image_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        mime_type = "image/png"
    else:
        raise OpenAIVisionClientError("Unsupported image format")

    encoded = base64.b64encode(image_bytes).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"

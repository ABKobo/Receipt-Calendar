import base64
import os


class OpenAIVisionClientError(RuntimeError):
    """Safe adapter error that never contains credentials."""


class OpenAIVisionClient:
    def __init__(self, model: str | None = None):
        self.model = model or os.getenv("VISION_LLM_MODEL", "gpt-4o-mini")

    def analyze(self, image_bytes: bytes, prompt: str, api_key: str | None = None) -> str:
        key = api_key or os.getenv("VISION_LLM_API_KEY")
        if not key:
            raise OpenAIVisionClientError("VISION_LLM_API_KEY is not configured")

        data_url = _image_data_url(image_bytes)
        try:
            from openai import OpenAI

            client = OpenAI(api_key=key)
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
            raise OpenAIVisionClientError("OpenAI Vision request failed") from error


def _image_data_url(image_bytes: bytes) -> str:
    if image_bytes.startswith(b"\xff\xd8\xff"):
        mime_type = "image/jpeg"
    elif image_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        mime_type = "image/png"
    else:
        raise OpenAIVisionClientError("Unsupported image format")

    encoded = base64.b64encode(image_bytes).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"

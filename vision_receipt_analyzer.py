import json
import os

from manual_fallback import create_manual_fallback_draft
from openai_vision_client import OpenAIVisionClientError
from receipt_normalization import normalize_receipt
from receipt_validation import validate_receipt


MAX_IMAGE_BYTES = 5 * 1024 * 1024
EXTRACTION_PROMPT = (
    "Extract receipt_date, store_name, store_category, items with name, quantity, "
    "unit_price, amount, and total_amount as JSON. "
    "store_category must be one of: grocery, restaurant, cafe, retail, transport, other. "
    "Do not guess unreadable values. Return JSON only."
)


def analyze_receipt_image(image_bytes: bytes, client, api_key: str | None = None) -> dict:
    if not _is_supported_image(image_bytes):
        return create_manual_fallback_draft("invalid_image")

    provider = os.getenv("VISION_LLM_PROVIDER", "openai").strip().lower()
    key = api_key or os.getenv(
        "BAZE_API_KEY" if provider == "baze" else "VISION_LLM_API_KEY"
    )
    if not key:
        return create_manual_fallback_draft("api_key_missing")

    try:
        response = client.analyze(image_bytes, EXTRACTION_PROMPT, key)
    except OpenAIVisionClientError as error:
        reason = "api_key_missing" if error.code == "api_key_missing" else f"llm_{error.code}"
        return create_manual_fallback_draft(reason)
    except Exception:
        return create_manual_fallback_draft("llm_request_failed")

    try:
        extracted = json.loads(response) if isinstance(response, str) else response
    except (TypeError, json.JSONDecodeError):
        return create_manual_fallback_draft("llm_invalid_json")

    if not isinstance(extracted, dict):
        return create_manual_fallback_draft("llm_invalid_json")

    normalized = normalize_receipt(extracted)
    try:
        validate_receipt(normalized)
    except (TypeError, ValueError, AttributeError):
        return create_manual_fallback_draft("validation_failed")

    normalized.update({"source": "llm", "status": "draft"})
    return normalized


def _is_supported_image(image_bytes: object) -> bool:
    if not isinstance(image_bytes, bytes) or len(image_bytes) > MAX_IMAGE_BYTES:
        return False
    return image_bytes.startswith(b"\xff\xd8\xff") or image_bytes.startswith(
        b"\x89PNG\r\n\x1a\n"
    )
